//! App launchers: the desktop apps the hub starts on demand when an MCP call needs them (ModelForge, SoundCore).
//! Defaults come from `launch` in shared/ecosystem.json; this machine's choices are kept in `launchers.json` in the
//! GameCore data folder, which tools/mcp_provider.py reads on every call. An app the hub starts stays open.
use serde_json::{json, Map, Value};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

type Result<T> = std::result::Result<T, String>;

pub fn gamecore_root() -> PathBuf {
    std::env::var_os("GAMECORE_ROOT")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../.."))
}

fn registry(root: &Path) -> Result<Value> {
    serde_json::from_slice(&std::fs::read(root.join("shared/ecosystem.json")).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())
}

fn settings_path(data: &Path) -> PathBuf {
    data.join("launchers.json")
}

pub fn read_settings(data: &Path) -> Map<String, Value> {
    std::fs::read(settings_path(data))
        .ok()
        .and_then(|b| serde_json::from_slice::<Value>(&b).ok())
        .and_then(|v| v.as_object().cloned())
        .unwrap_or_default()
}

/// Desktop providers: registry servers with a `launch` block.
fn providers(root: &Path) -> Result<Vec<(Value, PathBuf)>> {
    let reg = registry(root)?;
    let components = reg["components"].as_array().cloned().unwrap_or_default();
    Ok(reg["mcp"]["servers"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter(|s| s["launch"].is_object())
        .filter_map(|s| {
            let comp = components.iter().find(|c| c["id"] == s["component"])?;
            let dir = root.join(comp["root"].as_str()?);
            Some((s, dir))
        })
        .collect())
}

fn default_exe(server: &Value, dir: &Path) -> PathBuf {
    let p = dir.join(server["launch"]["executable"].as_str().unwrap_or(""));
    p.canonicalize().unwrap_or(p)
}

fn effective(server: &Value, dir: &Path, own: &Value) -> (PathBuf, bool, u64) {
    let exe = own["executable"].as_str().filter(|s| !s.is_empty()).map(PathBuf::from).unwrap_or_else(|| default_exe(server, dir));
    let enabled = own["enabled"].as_bool().unwrap_or(true);
    let ready = own["ready_seconds"].as_u64().or(server["launch"]["ready_seconds"].as_u64()).unwrap_or(60);
    (exe, enabled, ready)
}

pub fn running(exe: &Path) -> bool {
    let Some(name) = exe.file_name().and_then(|n| n.to_str()) else { return false };
    let mut cmd = Command::new("tasklist");
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x08000000);
    }
    cmd.args(["/FI", &format!("IMAGENAME eq {name}"), "/NH", "/FO", "CSV"])
        .output()
        .map(|o| String::from_utf8_lossy(&o.stdout).to_lowercase().contains(&format!("\"{}\"", name.to_lowercase())))
        .unwrap_or(false)
}

pub fn list(data: &Path) -> Result<Vec<Value>> {
    let root = gamecore_root();
    let own = read_settings(data);
    Ok(providers(&root)?
        .into_iter()
        .map(|(s, dir)| {
            let id = s["id"].as_str().unwrap_or_default().to_string();
            let mine = own.get(&id).cloned().unwrap_or(Value::Null);
            let (exe, enabled, ready) = effective(&s, &dir, &mine);
            json!({
                "id": id, "label": s["label"], "connection": s["connection"],
                "default_executable": default_exe(&s, &dir).to_string_lossy(),
                "executable": exe.to_string_lossy(), "custom_executable": mine["executable"].as_str().unwrap_or(""),
                "exists": exe.is_file(), "enabled": enabled, "ready_seconds": ready,
                "default_ready_seconds": s["launch"]["ready_seconds"].as_u64().unwrap_or(60),
                "running": running(&exe),
            })
        })
        .collect())
}

pub fn save(data: &Path, id: &str, enabled: bool, executable: &str, ready_seconds: u64) -> Result<Vec<Value>> {
    if !providers(&gamecore_root())?.iter().any(|(s, _)| s["id"] == id) {
        return Err("Not a desktop provider in the registry".into());
    }
    if !(1..=300).contains(&ready_seconds) {
        return Err("Wait time must be 1 to 300 seconds".into());
    }
    let executable = executable.trim();
    if !executable.is_empty() {
        let p = Path::new(executable);
        if !p.is_absolute() || !p.is_file() || p.extension().and_then(|e| e.to_str()).map(|e| e.to_lowercase()) != Some("exe".into()) {
            return Err("Choose an existing .exe file (full path), or leave it empty to use the built app".into());
        }
    }
    let mut own = read_settings(data);
    own.insert(id.into(), json!({"enabled": enabled, "executable": executable, "ready_seconds": ready_seconds}));
    std::fs::create_dir_all(data).map_err(|e| e.to_string())?;
    let tmp = settings_path(data).with_extension("json.tmp");
    std::fs::write(&tmp, serde_json::to_vec_pretty(&Value::Object(own)).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    std::fs::rename(&tmp, settings_path(data)).map_err(|e| e.to_string())?;
    list(data)
}

/// Starts the app now (detached, so it outlives GameCore) unless it is already running.
pub fn launch(data: &Path, id: &str) -> Result<Vec<Value>> {
    let root = gamecore_root();
    let own = read_settings(data);
    let (s, dir) = providers(&root)?.into_iter().find(|(s, _)| s["id"] == id).ok_or("Not a desktop provider in the registry")?;
    let (exe, _, _) = effective(&s, &dir, own.get(id).unwrap_or(&Value::Null));
    if !exe.is_file() {
        return Err(format!("{} is not built: {} not found", s["label"].as_str().unwrap_or(id), exe.display()));
    }
    if !running(&exe) {
        let mut cmd = Command::new(&exe);
        cmd.current_dir(if own.get(id).and_then(|o| o["executable"].as_str()).filter(|e| !e.is_empty()).is_some() {
            exe.parent().map(Path::to_path_buf).unwrap_or(dir.clone())
        } else {
            dir.clone()
        })
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x00000008 | 0x00000200);
        }
        cmd.spawn().map_err(|e| e.to_string())?;
    }
    list(data)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn registry_desktop_providers_are_listed_with_defaults() {
        let dir = tempfile::tempdir().unwrap();
        let apps = list(dir.path()).unwrap();
        let ids: Vec<_> = apps.iter().map(|a| a["id"].as_str().unwrap()).collect();
        assert!(ids.contains(&"model-forge") && ids.contains(&"sound-core"), "{ids:?}");
        assert!(apps.iter().all(|a| a["enabled"] == true && a["custom_executable"] == ""));
    }

    #[test]
    fn saved_choices_are_read_back_and_checked() {
        let dir = tempfile::tempdir().unwrap();
        assert!(save(dir.path(), "sound-core", true, "", 0).is_err());
        assert!(save(dir.path(), "sound-core", true, "C:/no/such/app.exe", 30).is_err());
        assert!(save(dir.path(), "arcore-cut", true, "", 30).is_err(), "stdio servers start per call");
        let apps = save(dir.path(), "sound-core", false, "", 30).unwrap();
        let sc = apps.iter().find(|a| a["id"] == "sound-core").unwrap();
        assert_eq!((sc["enabled"].as_bool(), sc["ready_seconds"].as_u64()), (Some(false), Some(30)));
        assert_eq!(read_settings(dir.path())["sound-core"]["enabled"], false);
    }
}
