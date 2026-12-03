"""Registry-routed local HTTP MCP transport, invoked by the GameCore hub.
Credentials remain in memory; arguments arrive on stdin, not command lines.

A desktop provider that is not running is started on demand when its registry entry has a `launch` block
({"executable": path under the component root, "ready_seconds": 60}): the app is started detached, the call
waits for its connection file and port, then runs. The app stays open afterwards for the next call. The GameCore
app's App launchers page can turn this off per app, pick another executable or change the wait (launchers.json).
"""
import json,os,socket,subprocess,sys,time,urllib.error,urllib.request,urllib.parse
from pathlib import Path
from mcp_registry import ROOT,resolve_http,_read_http_result,PROTOCOL_VERSION,CLIENT_INFO

def _request(server,operation,arguments):
    url,token,_,problem=resolve_http(server)
    if problem:raise LookupError(problem)
    parsed=urllib.parse.urlparse(url)
    if parsed.scheme!='http' or parsed.hostname not in ['127.0.0.1','localhost','::1']:raise ValueError('Only local HTTP providers are supported')
    headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
    if token:headers['Authorization']='Bearer '+token
    def post(payload,session=None):
        h=dict(headers)
        if session:h['Mcp-Session-Id']=session
        h['MCP-Protocol-Version']=PROTOCOL_VERSION
        req=urllib.request.Request(url,data=json.dumps(payload).encode('utf-8'),headers=h,method='POST')
        with urllib.request.urlopen(req,timeout=25) as response:return response.headers.get('Mcp-Session-Id') or session,_read_http_result(response)
    session,init=post({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':PROTOCOL_VERSION,'capabilities':{},'clientInfo':CLIENT_INFO}})
    if not init or 'result' not in init:raise ValueError('Provider initialization failed')
    post({'jsonrpc':'2.0','method':'notifications/initialized'},session)
    _,response=post({'jsonrpc':'2.0','id':2,'method':'tools/list' if operation=='tools/list' else 'tools/call','params':{} if operation=='tools/list' else {'name':operation,'arguments':arguments}},session)
    if not response or 'result' not in response:raise ValueError('Provider returned no result')
    return {'content':[{'type':'text','text':json.dumps(response['result'])}],'isError':False} if operation=='tools/list' else response['result']

def _not_running(error):
    """True when the app is simply closed: nothing listens on its port, or it never wrote its connection file.
    A turned-off agent API or a bad token is not fixed by starting the app."""
    if isinstance(error,LookupError):return 'not found' in str(error)
    if isinstance(error,urllib.error.HTTPError):return False
    reason=getattr(error,'reason',error)
    return isinstance(reason,(ConnectionRefusedError,ConnectionResetError,socket.timeout,TimeoutError)) or isinstance(error,(ConnectionError,TimeoutError))

def own_settings(provider):
    """This machine's launcher choices for a provider, set in the GameCore app (App launchers): launchers.json in the
    GameCore data folder. {} when none were saved."""
    base=os.environ.get('GAMECORE_DATA_DIR') or (os.path.join(os.environ['APPDATA'],'com.arcore.gamecore') if os.environ.get('APPDATA') else '')
    try:return json.loads(Path(base,'launchers.json').read_text(encoding='utf-8')).get(provider) or {}
    except (OSError,ValueError,AttributeError):return {}

def launch_target(server,registry,own=None):
    """The executable to start for a provider and the folder to start it in, or None. The registry's default must be
    inside the provider's own component folder; an executable chosen in the GameCore app may be anywhere."""
    own=own or {}
    if own.get('enabled') is False:return None
    chosen=own.get('executable')
    if chosen:
        path=Path(chosen)
        return (path,path.parent) if path.is_absolute() and path.is_file() and path.suffix.lower()=='.exe' else None
    launch=server.get('launch') or {}
    exe=launch.get('executable')
    if not exe:return None
    component=next((c for c in registry['components'] if c['id']==server['component']),None)
    if not component:return None
    root=(ROOT/component['root']).resolve()
    path=(root/exe).resolve()
    if Path(exe).is_absolute() or root not in path.parents or not path.is_file():return None
    return path,root

def _running(path):
    if os.name!='nt':return False
    out=subprocess.run(['tasklist','/FI',f'IMAGENAME eq {path.name}','/NH','/FO','CSV'],capture_output=True,text=True,creationflags=0x08000000).stdout
    return f'"{path.name.lower()}"' in out.lower()

def _start(path,root):
    flags=0
    if os.name=='nt':flags=0x00000008|0x00000200  # detached, own process group: outlives the hub's call
    for extra in ((0x01000000,0) if os.name=='nt' else (0,)):  # break away from the caller's job when allowed
        try:
            subprocess.Popen([str(path)],cwd=str(root),
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True,creationflags=flags|extra)
            return
        except OSError:
            if not extra:raise

def _wait_ready(server,seconds):
    deadline=time.time()+seconds
    while time.time()<deadline:
        url,_,_,problem=resolve_http(server)
        if not problem:
            p=urllib.parse.urlparse(url)
            try:
                with socket.create_connection((p.hostname,p.port),timeout=1):return True
            except OSError:pass
        time.sleep(0.5)
    return False

def _registry():return json.loads((ROOT/'shared/ecosystem.json').read_text(encoding='utf-8'))

def call(provider,operation,arguments):
    registry=_registry()
    server=next(s for s in registry['mcp']['servers'] if s['id']==provider)
    if operation!='tools/list' and operation not in server['tools']:raise ValueError('Unregistered provider operation')
    try:return _request(server,operation,arguments)
    except Exception as error:
        own=own_settings(provider)
        target=launch_target(server,registry,own)
        if own.get('enabled') is False and _not_running(error):
            raise ValueError(f"{server.get('label',provider)} is closed and opening it automatically is turned off in GameCore > App launchers. Open it, or turn the launcher back on.") from error
        if not target or not _not_running(error):raise
    path,root=target
    if not _running(path):_start(path,root)
    seconds=int(own.get('ready_seconds') or (server.get('launch') or {}).get('ready_seconds',60))
    if not _wait_ready(server,max(1,min(seconds,300))):
        raise ValueError(f"{server.get('label',provider)} was started but its MCP did not answer within {seconds} s. {server.get('connection','')}")
    return _request(server,operation,arguments)

if __name__=='__main__':
    try:result=call(sys.argv[1],sys.argv[2],json.load(sys.stdin))
    except Exception as error:result={'content':[{'type':'text','text':str(error)}],'isError':True}
    print(json.dumps(result))
