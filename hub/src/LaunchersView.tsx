import React,{useEffect,useState} from 'react';
import {invoke,isTauri} from '@tauri-apps/api/core';
import {open} from '@tauri-apps/plugin-dialog';
import {Rocket,FolderOpen,Play,RefreshCw,RotateCcw,Save} from 'lucide-react';

export type AppLauncher={id:string;label:string;connection:string;default_executable:string;executable:string;custom_executable:string;exists:boolean;enabled:boolean;ready_seconds:number;default_ready_seconds:number;running:boolean};
type Draft={enabled:boolean;executable:string;ready:string};

const draftOf=(a:AppLauncher):Draft=>({enabled:a.enabled,executable:a.custom_executable,ready:String(a.ready_seconds)});

/** Desktop apps the GameCore hub opens on demand when an MCP call needs them. They stay open afterwards. */
export default function LaunchersView(){
 const [apps,setApps]=useState<AppLauncher[]>([]),[drafts,setDrafts]=useState<Record<string,Draft>>({});
 const [error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState('');
 const native=isTauri();
 function take(list:AppLauncher[]){setApps(list);setDrafts(Object.fromEntries(list.map(a=>[a.id,draftOf(a)])))}
 async function act(id:string,fn:()=>Promise<AppLauncher[]>,done:string){setBusy(id);setError('');setNotice('');try{take(await fn());if(done)setNotice(done)}catch(e){setError(String(e))}finally{setBusy('')}}
 async function refresh(){if(native)await act('*',()=>invoke<AppLauncher[]>('app_launchers'),'')}
 useEffect(()=>{void refresh()},[]);
 const edit=(id:string,patch:Partial<Draft>)=>setDrafts(d=>({...d,[id]:{...d[id],...patch}}));
 const changed=(a:AppLauncher)=>{const d=drafts[a.id];return d&&(d.enabled!==a.enabled||d.executable!==a.custom_executable||d.ready!==String(a.ready_seconds))};
 async function browse(a:AppLauncher){const chosen=await open({multiple:false,title:`Choose the ${a.label} program`,filters:[{name:'Programs',extensions:['exe']}]});if(typeof chosen==='string')edit(a.id,{executable:chosen})}
 function save(a:AppLauncher){const d=drafts[a.id];const ready=Number(d.ready);void act(a.id,()=>invoke<AppLauncher[]>('save_app_launcher',{id:a.id,enabled:d.enabled,executable:d.executable,readySeconds:Number.isFinite(ready)?Math.round(ready):0}),`${a.label} launcher saved. Agents use it on their next call.`)}
 function launch(a:AppLauncher){void act(a.id,async()=>{const list=await invoke<AppLauncher[]>('launch_app',{id:a.id});await new Promise(r=>setTimeout(r,1500));return invoke<AppLauncher[]>('app_launchers').catch(()=>list)},`${a.label} is opening. It stays open until you close it.`)}
 return <section className="launchers">
  <div className="section-heading"><div><h1>App launchers</h1><p>When an agent calls one of these apps through GameCore and it is closed, GameCore opens it, waits for it, then makes the call. The app stays open afterwards. ArcoreCut, Animate and Sonic Alchemist need nothing here: they start for each call on their own.</p></div><button disabled={!native||busy!==''} onClick={refresh}><RefreshCw size={14}/> Refresh</button></div>
  {!native&&<p className="message">Open the desktop app to change launchers.</p>}
  {error&&<div role="alert" className="message error">{error}</div>}
  {notice&&<div role="status" className="message success">{notice}</div>}
  <div className="launcher-list">{apps.map(a=>{const d=drafts[a.id]||draftOf(a);return <article className="panel launcher" key={a.id} aria-busy={busy===a.id}>
   <div className="section-heading"><div className="section-title"><Rocket size={18}/><h2>{a.label}</h2></div><div className="inline">
    <span className={'pill '+(a.running?'green':'')}>{a.running?'Running':'Closed'}</span>
    {!a.exists&&<span className="pill warm">Program not found</span>}
    <button disabled={!native||busy!==''||a.running||!a.exists} onClick={()=>launch(a)}><Play size={14}/> Open now</button>
   </div></div>
   <p className="muted">{a.connection}</p>
   <label className="launcher-toggle"><input type="checkbox" checked={d.enabled} onChange={e=>edit(a.id,{enabled:e.target.checked})}/> Open automatically when an agent needs it</label>
   <label className="field"><span>Program</span><div className="launcher-path"><input value={d.executable} placeholder={a.default_executable} onChange={e=>edit(a.id,{executable:e.target.value})} aria-label={`${a.label} program`}/><button type="button" onClick={()=>browse(a)}><FolderOpen size={14}/> Browse</button>{d.executable&&<button type="button" title="Use the app built in its project folder" onClick={()=>edit(a.id,{executable:''})}><RotateCcw size={14}/> Built app</button>}</div></label>
   <p className="muted">{d.executable?'Uses the program chosen above.':'Empty: uses the app built in its project folder (shown greyed above).'}</p>
   <label className="field launcher-wait"><span>Wait for it to start (seconds)</span><input type="number" min={1} max={300} value={d.ready} onChange={e=>edit(a.id,{ready:e.target.value})}/></label>
   <div className="inline"><button className="primary" disabled={!native||busy!==''||!changed(a)} onClick={()=>save(a)}><Save size={14}/> Save</button>{changed(a)&&<button onClick={()=>edit(a.id,draftOf(a))}>Discard changes</button>}</div>
  </article>})}</div>
  {native&&!apps.length&&!error&&busy===''&&<p>No desktop apps in the registry have a launcher.</p>}
 </section>;
}
