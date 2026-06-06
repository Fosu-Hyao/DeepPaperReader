use std::{
    net::TcpStream,
    path::PathBuf,
    process::{Child, Command, Stdio},
    sync::Mutex,
    thread,
    time::Duration,
};

#[cfg(windows)]
use std::os::windows::process::CommandExt;

use tauri::{Manager, WindowEvent};

const API_HOST: &str = "127.0.0.1";
const API_PORT: u16 = 8765;
#[cfg(windows)]
const CREATE_NO_WINDOW: u32 = 0x08000000;

struct ApiProcess {
    child: Mutex<Option<Child>>,
}

#[tauri::command]
fn pick_pdf_file() -> Option<String> {
    rfd::FileDialog::new()
        .add_filter("PDF", &["pdf"])
        .pick_file()
        .map(|path| path.to_string_lossy().to_string())
}

fn api_dir() -> Result<PathBuf, String> {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("api")
        .canonicalize()
        .map_err(|err| format!("Cannot resolve API dir: {err}"))
}

fn api_is_running() -> bool {
    TcpStream::connect((API_HOST, API_PORT)).is_ok()
}

fn spawn_api() -> Result<Child, String> {
    let mut command = Command::new("uv");
    command
        .current_dir(api_dir()?)
        .args([
            "run",
            "uvicorn",
            "app.main:app",
            "--host",
            API_HOST,
            "--port",
            &API_PORT.to_string(),
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null());

    #[cfg(windows)]
    command.creation_flags(CREATE_NO_WINDOW);

    command.spawn().map_err(|err| format!("Cannot start FastAPI sidecar: {err}"))
}

fn wait_for_api() -> bool {
    for _ in 0..40 {
        if api_is_running() {
            return true;
        }
        thread::sleep(Duration::from_millis(150));
    }
    false
}

fn stop_api(state: &ApiProcess) {
    if let Some(mut child) = state.child.lock().expect("api process mutex poisoned").take() {
        let _ = child.kill();
        let _ = child.wait();
    }
}

fn main() {
    tauri::Builder::default()
        .manage(ApiProcess {
            child: Mutex::new(None),
        })
        .setup(|app| {
            if !api_is_running() {
                let child = spawn_api()?;
                let state = app.state::<ApiProcess>();
                *state.child.lock().expect("api process mutex poisoned") = Some(child);
                if !wait_for_api() {
                    return Err("FastAPI sidecar did not become ready on 127.0.0.1:8765".into());
                }
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![pick_pdf_file])
        .on_window_event(|window, event| {
            if matches!(event, WindowEvent::Destroyed) {
                let state = window.state::<ApiProcess>();
                stop_api(&state);
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running DeepPaperReader");
}
