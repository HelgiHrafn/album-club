// Album Club desktop: one window on the live Album Club site, plus the few things a browser tab can't do.
// The site detects the app by window.__TAURI__ (js/i18n.js DESKTOP) and calls the commands below from js/desktop.js.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::io::{ErrorKind, Read, Write};
use std::net::TcpListener;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use serde::Serialize;
use serde_json::json;
use tauri::ipc::{InvokeBody, Request};
use tauri::{
    AppHandle, Emitter, LogicalSize, Manager, PhysicalPosition, State, Theme, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder,
    WindowEvent,
};
use tauri_plugin_dialog::DialogExt;
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut, ShortcutState};
use tauri_plugin_opener::OpenerExt;

#[cfg(windows)]
mod smtc;

const SITE: &str = "https://helgihrafn.github.io/album-club/";
/// Spotify sends the login back to http://127.0.0.1:43117/spotify (SP_LOOP in js/spotify-auth.js).
const SPOTIFY_PORT: u16 = 43117;
const SPOTIFY_WAIT: Duration = Duration::from_secs(300);
/// Each login gets a number; an older one still waiting gives up when a newer one starts.
static LOGIN: AtomicU64 = AtomicU64::new(0);

/// The site the window opens. Debug builds can point at a local copy: ALBUM_CLUB_URL=http://127.0.0.1:8000/
fn site() -> Url {
    #[cfg(debug_assertions)]
    if let Some(u) = std::env::var("ALBUM_CLUB_URL").ok().and_then(|u| Url::parse(&u).ok()) {
        return u;
    }
    Url::parse(SITE).unwrap()
}

/// Pages the window itself may show: the app's start page and the site. Anything else opens in the browser.
fn allowed(u: &Url, site: &Url) -> bool {
    u.scheme() == "tauri"
        || u.host_str() == Some("tauri.localhost")
        || u.as_str() == "about:blank"
        || (u.origin() == site.origin() && u.path().starts_with(site.path()))
}

fn focus(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.unminimize();
        let _ = w.show();
        let _ = w.set_focus();
    }
}

/// Opens Spotify's login in the system browser and waits for its redirect to the loopback address.
/// Returns the redirect's query string (code and state, or error); the page checks state and exchanges the code.
#[tauri::command]
async fn spotify_login(app: AppHandle, url: String) -> Result<String, String> {
    let u = Url::parse(&url).map_err(|e| e.to_string())?;
    if u.scheme() != "https" || u.host_str() != Some("accounts.spotify.com") || u.path() != "/authorize" {
        return Err("not a Spotify login".into());
    }
    let me = LOGIN.fetch_add(1, Ordering::SeqCst) + 1;
    // An older login may still hold the port: it notices `me` within 200 ms and lets go.
    let mut listener = None;
    for _ in 0..10 {
        match TcpListener::bind(("127.0.0.1", SPOTIFY_PORT)) {
            Ok(l) => {
                listener = Some(l);
                break;
            }
            Err(_) => tokio_sleep(Duration::from_millis(150)).await,
        }
    }
    let listener = listener.ok_or_else(|| format!("port {SPOTIFY_PORT} is busy"))?;
    app.opener().open_url(url, None::<&str>).map_err(|e| e.to_string())?;
    let res = tauri::async_runtime::spawn_blocking(move || wait_for_redirect(listener, me))
        .await
        .map_err(|e| e.to_string())?;
    if res.is_ok() {
        focus(&app);
    }
    res
}

async fn tokio_sleep(d: Duration) {
    let _ = tauri::async_runtime::spawn_blocking(move || std::thread::sleep(d)).await;
}

const DONE_PAGE: &str = "<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Album Club</title>\
<body style=\"font:18px/1.5 system-ui,sans-serif;background:#f3f2ef;color:#000;display:grid;place-items:center;height:90vh;margin:0;text-align:center\">\
<div><p style=\"font-size:28px;margin:0 0 8px\">Album Club</p><p>Spotify is connected. You can close this tab and go back to the app.</p>\
<p style=\"color:#5e6266\">Spotify er tengt. Þú getur lokað þessum flipa og farið aftur í forritið.</p></div></body></html>";

fn wait_for_redirect(listener: TcpListener, me: u64) -> Result<String, String> {
    listener.set_nonblocking(true).map_err(|e| e.to_string())?;
    let deadline = Instant::now() + SPOTIFY_WAIT;
    loop {
        if LOGIN.load(Ordering::SeqCst) != me {
            return Err("replaced".into());
        }
        match listener.accept() {
            Ok((mut s, _)) => {
                let _ = s.set_nonblocking(false);
                let _ = s.set_read_timeout(Some(Duration::from_secs(5)));
                let mut buf = [0u8; 8192];
                let n = s.read(&mut buf).unwrap_or(0);
                let req = String::from_utf8_lossy(&buf[..n]);
                // "GET /spotify?code=…&state=… HTTP/1.1"
                let target = req.lines().next().and_then(|l| l.split_whitespace().nth(1)).unwrap_or("");
                let query = match target.strip_prefix("/spotify") {
                    Some(q) if q.is_empty() || q.starts_with('?') => Some(q.trim_start_matches('?').to_string()),
                    _ => None,
                };
                match query {
                    Some(q) => {
                        let _ = write!(
                            s,
                            "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                            DONE_PAGE.len(),
                            DONE_PAGE
                        );
                        return Ok(q);
                    }
                    // the browser also asks for /favicon.ico and the like
                    None => {
                        let _ = s.write_all(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                    }
                }
            }
            Err(e) if e.kind() == ErrorKind::WouldBlock => {
                if Instant::now() > deadline {
                    return Err("timeout".into());
                }
                std::thread::sleep(Duration::from_millis(200));
            }
            Err(e) => return Err(e.to_string()),
        }
    }
}

/// Share card: the PNG comes as the raw request body, its file name in the x-name header.
/// Shows a save dialog in Downloads; false if the person cancels.
#[tauri::command]
async fn save_image(app: AppHandle, request: Request<'_>) -> Result<bool, String> {
    let InvokeBody::Raw(data) = request.body() else {
        return Err("expected the picture's bytes".into());
    };
    if !data.starts_with(b"\x89PNG") {
        return Err("not a PNG".into());
    }
    let name: String = request
        .headers()
        .get("x-name")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("album-club.png")
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '.')
        .take(80)
        .collect();
    let name = if name.ends_with(".png") { name } else { "album-club.png".to_string() };
    let mut dialog = app.dialog().file().set_file_name(&name).add_filter("PNG", &["png"]);
    if let Ok(dir) = app.path().download_dir() {
        dialog = dialog.set_directory(dir);
    }
    let Some(path) = dialog.blocking_save_file() else {
        return Ok(false);
    };
    let path = path.into_path().map_err(|e| e.to_string())?;
    std::fs::write(path, data).map_err(|e| e.to_string())?;
    Ok(true)
}

fn hex(c: &str) -> Option<(u8, u8, u8)> {
    let c = c.trim().strip_prefix('#')?;
    if c.len() != 6 {
        return None;
    }
    let p = |i: usize| u8::from_str_radix(&c[i..i + 2], 16).ok();
    Some((p(0)?, p(2)?, p(4)?))
}

/// The title bar takes the look's page colour (the site's theme-color): light or dark everywhere,
/// and the exact colour on Windows 11.
#[tauri::command]
fn set_title_color(window: WebviewWindow, color: String) -> Result<(), String> {
    let (r, g, b) = hex(&color).ok_or("not a #rrggbb colour")?;
    let dark = 0.2126 * r as f32 + 0.7152 * g as f32 + 0.0722 * b as f32 <= 128.0;
    let _ = window.set_theme(Some(if dark { Theme::Dark } else { Theme::Light }));
    let _ = window.set_background_color(Some(tauri::window::Color(r, g, b, 255)));
    let app = window.app_handle();
    // look E (Red latex) is the only look with this page colour: the overlay takes its red accents
    let red = color.trim().eq_ignore_ascii_case("#0d0d0d");
    {
        let st = app.state::<Overlay>(); // kept in a variable: the lock borrows from it
        let mut s = st.s.lock().unwrap_or_else(|e| e.into_inner());
        s.dark = dark;
        s.red = red;
    }
    let _ = app.emit_to("overlay", "overlay-theme", json!({ "dark": dark, "red": red }));
    #[cfg(windows)]
    caption(&window, r, g, b, dark);
    Ok(())
}

#[cfg(windows)]
fn caption(window: &WebviewWindow, r: u8, g: u8, b: u8, dark: bool) {
    use windows_sys::Win32::Graphics::Dwm::{DwmSetWindowAttribute, DWMWA_CAPTION_COLOR, DWMWA_TEXT_COLOR};
    let Ok(hwnd) = window.hwnd() else { return };
    let bg: u32 = r as u32 | (g as u32) << 8 | (b as u32) << 16; // COLORREF is 0x00BBGGRR
    let fg: u32 = if dark { 0x00F2F2F2 } else { 0x00000000 };
    // Windows 10 ignores these two attributes; set_theme above still gives it a light or dark bar.
    unsafe {
        DwmSetWindowAttribute(hwnd.0 as _, DWMWA_CAPTION_COLOR as _, &bg as *const u32 as _, 4);
        DwmSetWindowAttribute(hwnd.0 as _, DWMWA_TEXT_COLOR as _, &fg as *const u32 as _, 4);
    }
}

// ---- Now-playing overlay: a transparent, click-through window over the game, toggled with Ctrl+Shift+A ----
const OVERLAY_W: f64 = 440.0;
const OVERLAY_H: f64 = 160.0;
const OVERLAY_MARGIN: f64 = 24.0;

/// What is playing. n and total are 0 when the source doesn't say (Spotify usually doesn't).
#[derive(Clone, PartialEq, Serialize)]
struct Np {
    track: String,
    artist: String,
    album: String,
    n: u32,
    total: u32,
    cover: Option<String>,
    playing: bool,
}

/// Who brought the overlay up: nobody (hidden), a new track (it hides itself again), or the person (stays until hidden).
#[derive(Clone, Copy, PartialEq)]
enum Who {
    None,
    Auto,
    Manual,
}

struct Shared {
    auto: u64,   // seconds to show it when a new track starts; 0 = off
    hotkey: bool, // Ctrl+Shift+A is registered
    by: Who,
    raw: Option<Np>,                    // as the media session reports it
    extra: Option<(String, u32, u32)>,  // track number from Spotify's API (track, n, total)
    dark: bool,
    red: bool,
    lang: String,
}

struct Overlay {
    s: Mutex<Shared>,
}

/// Every show or hide bumps this; a timer that finds it changed (a newer track, or the person) does nothing.
static OV_GEN: AtomicU64 = AtomicU64::new(0);

/// The raw reading plus the Spotify track number, if it is for the same track.
fn view(s: &Shared) -> Option<Np> {
    let mut np = s.raw.clone()?;
    if let Some((t, n, total)) = &s.extra {
        if *t == np.track && (np.n == 0 || np.total == 0) {
            np.n = *n;
            np.total = *total;
        }
    }
    Some(np)
}

/// Titles from the media session and Spotify's API can differ a little: same ignoring case, or one starts with the other.
fn same_title(a: &str, b: &str) -> bool {
    let (a, b) = (a.trim().to_lowercase(), b.trim().to_lowercase());
    !a.is_empty() && !b.is_empty() && (a.starts_with(&b) || b.starts_with(&a))
}

/// Called with each reading of the media session; does something only when it changed.
#[cfg_attr(not(windows), allow(dead_code))]
fn publish(app: &AppHandle, cur: Option<Np>) {
    let st = app.state::<Overlay>();
    let (shown, new_track, auto) = {
        let mut s = st.s.lock().unwrap_or_else(|e| e.into_inner());
        if s.raw == cur {
            return;
        }
        let new_track = match (&s.raw, &cur) {
            (Some(a), Some(b)) => a.track != b.track || a.artist != b.artist || a.album != b.album,
            (_, Some(_)) => true,
            _ => false,
        };
        if new_track {
            s.extra = None;
        }
        s.raw = cur.clone();
        let auto = if new_track && cur.as_ref().is_some_and(|c| c.playing) && s.auto > 0 && s.by != Who::Manual { Some(s.auto) } else { None };
        (view(&s), new_track, auto)
    };
    let _ = app.emit_to("overlay", "np", &shown);
    if let Some(secs) = auto {
        set_overlay(app, Who::Auto);
        let g = OV_GEN.load(Ordering::SeqCst);
        let app = app.clone();
        std::thread::spawn(move || {
            std::thread::sleep(Duration::from_secs(secs));
            if OV_GEN.load(Ordering::SeqCst) != g {
                return;
            }
            let st = app.state::<Overlay>();
            let by = st.s.lock().unwrap_or_else(|e| e.into_inner()).by;
            if by == Who::Auto {
                set_overlay(&app, Who::None);
            }
        });
    }
    // no track number from the source: the site may fill it in from Spotify's API (overlay_track_no)
    if let Some(c) = cur {
        if new_track && (c.n == 0 || c.total == 0) {
            let _ = app.emit_to("main", "np-track", json!({ "track": c.track, "artist": c.artist }));
        }
    }
}

/// Everything the overlay page needs when it loads.
#[tauri::command]
fn overlay_state(state: State<Overlay>) -> serde_json::Value {
    let s = state.s.lock().unwrap_or_else(|e| e.into_inner());
    json!({ "np": view(&s), "dark": s.dark, "red": s.red, "lang": s.lang })
}

/// The site found the track number through Spotify; used only if the same track is still playing.
#[tauri::command]
fn overlay_track_no(app: AppHandle, state: State<Overlay>, track: String, n: u32, total: u32) {
    let shown = {
        let mut s = state.s.lock().unwrap_or_else(|e| e.into_inner());
        let Some(raw) = s.raw.as_ref().map(|r| r.track.clone()).filter(|r| same_title(r, &track)) else {
            return;
        };
        s.extra = Some((raw, n, total));
        view(&s)
    };
    let _ = app.emit_to("overlay", "np", &shown);
}

/// The site's language, so the overlay says "Ekkert í spilun" or "Nothing playing".
#[tauri::command]
fn overlay_lang(app: AppHandle, state: State<Overlay>, lang: String) {
    if lang != "is" && lang != "en" {
        return;
    }
    state.s.lock().unwrap_or_else(|e| e.into_inner()).lang = lang.clone();
    let _ = app.emit_to("overlay", "overlay-lang", json!({ "lang": lang }));
}

/// The overlay options from the site: seconds to show it when a new track starts (0 = off, at most 60) and whether Ctrl+Shift+A works.
#[tauri::command]
fn overlay_settings(app: AppHandle, state: State<Overlay>, auto: i64, hotkey: bool) {
    let was = {
        let mut s = state.s.lock().unwrap_or_else(|e| e.into_inner());
        let was = s.hotkey;
        s.auto = auto.clamp(0, 60) as u64;
        s.hotkey = hotkey;
        was
    };
    if was != hotkey {
        set_hotkey(&app, hotkey);
    }
}

/// The site's Show / Hide overlay buttons: shown this way it stays until hidden.
#[tauri::command]
fn overlay_show(app: AppHandle, show: bool) {
    set_overlay(&app, if show { Who::Manual } else { Who::None });
}

/// Top-left corner of the primary monitor.
fn place_overlay(w: &WebviewWindow) {
    let Ok(Some(m)) = w.primary_monitor() else { return };
    let sf = m.scale_factor();
    let p = m.position();
    let _ = w.set_size(LogicalSize::new(OVERLAY_W, OVERLAY_H));
    let x = p.x + (OVERLAY_MARGIN * sf).round() as i32;
    let y = p.y + (OVERLAY_MARGIN * sf).round() as i32;
    let _ = w.set_position(PhysicalPosition::new(x, y));
}

/// Never takes focus from the game; clicks go through to it.
#[cfg(windows)]
fn overlay_styles(w: &WebviewWindow) {
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        GetWindowLongPtrW, SetWindowLongPtrW, GWL_EXSTYLE, WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TRANSPARENT,
    };
    let Ok(hwnd) = w.hwnd() else { return };
    unsafe {
        let h = hwnd.0 as _;
        let ex = GetWindowLongPtrW(h, GWL_EXSTYLE);
        SetWindowLongPtrW(h, GWL_EXSTYLE, ex | (WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT | WS_EX_LAYERED) as isize);
    }
}

fn show_overlay(w: &WebviewWindow) {
    place_overlay(w);
    #[cfg(windows)]
    {
        use windows_sys::Win32::UI::WindowsAndMessaging::{
            SetWindowPos, ShowWindow, HWND_TOPMOST, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOSIZE, SW_SHOWNOACTIVATE,
        };
        if let Ok(hwnd) = w.hwnd() {
            unsafe {
                let h = hwnd.0 as _;
                ShowWindow(h, SW_SHOWNOACTIVATE);
                SetWindowPos(h, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
            }
            return;
        }
    }
    let _ = w.show();
}

/// show_overlay uses ShowWindow directly, so tao doesn't know the window is visible and its own hide() would do nothing.
fn hide_overlay(w: &WebviewWindow) {
    #[cfg(windows)]
    {
        use windows_sys::Win32::UI::WindowsAndMessaging::{ShowWindow, SW_HIDE};
        if let Ok(hwnd) = w.hwnd() {
            unsafe {
                ShowWindow(hwnd.0 as _, SW_HIDE);
            }
            return;
        }
    }
    let _ = w.hide();
}

/// Shows (Auto or Manual) or hides (None) the overlay and cancels any running auto-hide timer.
fn set_overlay(app: &AppHandle, who: Who) {
    {
        let st = app.state::<Overlay>();
        st.s.lock().unwrap_or_else(|e| e.into_inner()).by = who;
    }
    OV_GEN.fetch_add(1, Ordering::SeqCst);
    let Some(w) = app.get_webview_window("overlay") else { return };
    if who == Who::None {
        hide_overlay(&w);
    } else {
        show_overlay(&w);
        // no track number yet (the site may have missed the change): ask it to look the track up in Spotify
        let missing = {
            let st = app.state::<Overlay>();
            let s = st.s.lock().unwrap_or_else(|e| e.into_inner());
            view(&s).filter(|n| n.n == 0 || n.total == 0)
        };
        if let Some(n) = missing {
            let _ = app.emit_to("main", "np-track", json!({ "track": n.track, "artist": n.artist }));
        }
    }
}

/// The hotkey: shown (either way) -> hide; hidden -> show until the hotkey or Hide.
fn toggle_overlay(app: &AppHandle) {
    let by = {
        let st = app.state::<Overlay>();
        let by = st.s.lock().unwrap_or_else(|e| e.into_inner()).by;
        by
    };
    set_overlay(app, if by == Who::None { Who::Manual } else { Who::None });
}

fn hotkey() -> Shortcut {
    Shortcut::new(Some(Modifiers::CONTROL | Modifiers::SHIFT), Code::KeyA)
}

/// Off gives Ctrl+Shift+A back to other apps.
fn set_hotkey(app: &AppHandle, on: bool) {
    let g = app.global_shortcut();
    let r = if on { g.register(hotkey()) } else { g.unregister(hotkey()) };
    if let Err(e) = r {
        eprintln!("overlay hotkey Ctrl+Shift+A: {e}");
    }
}

/// New-tab links from the site open in the system browser.
#[tauri::command]
fn open_external(app: AppHandle, url: String) -> Result<(), String> {
    let u = Url::parse(&url).map_err(|e| e.to_string())?;
    if u.scheme() != "https" && u.scheme() != "http" {
        return Err("only web links".into());
    }
    app.opener().open_url(u.as_str(), None::<&str>).map_err(|e| e.to_string())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| focus(app)))
        .plugin(tauri_plugin_window_state::Builder::default().with_denylist(&["overlay"]).build())
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _, ev| {
                    if ev.state() == ShortcutState::Pressed {
                        toggle_overlay(app);
                    }
                })
                .build(),
        )
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![spotify_login, save_image, set_title_color, open_external, overlay_state, overlay_track_no, overlay_lang, overlay_settings, overlay_show])
        .manage(Overlay {
            s: Mutex::new(Shared { auto: 0, hotkey: true, by: Who::None, raw: None, extra: None, dark: false, red: false, lang: "en".into() }),
        })
        .on_window_event(|w, ev| {
            // the hidden overlay must not keep the app alive
            if w.label() == "main" && matches!(ev, WindowEvent::Destroyed) {
                w.app_handle().exit(0);
            }
        })
        .setup(|app| {
            let site = site();
            let nav_site = site.clone();
            let handle = app.handle().clone();
            // dist/index.html checks the site is reachable, then goes there (or offers Retry)
            WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title("Album Club")
                .inner_size(1200.0, 820.0)
                .min_inner_size(380.0, 520.0)
                .background_color(tauri::window::Color(0xf3, 0xf2, 0xef, 255))
                .initialization_script(&format!("window.__ALBUM_CLUB_SITE__={};", serde_json::to_string(site.as_str())?))
                .on_navigation(move |u| {
                    if allowed(u, &nav_site) {
                        return true;
                    }
                    if u.scheme() == "https" || u.scheme() == "http" {
                        let _ = handle.opener().open_url(u.as_str(), None::<&str>);
                    }
                    false
                })
                .build()?;

            // the overlay: a bundled page, hidden until Ctrl+Shift+A
            let ov = WebviewWindowBuilder::new(app, "overlay", WebviewUrl::App("overlay.html".into()))
                .title("Album Club overlay")
                .inner_size(OVERLAY_W, OVERLAY_H)
                .transparent(true)
                .decorations(false)
                .always_on_top(true)
                .skip_taskbar(true)
                .resizable(false)
                .shadow(false)
                .focused(false)
                .visible(false)
                .build()?;
            let _ = ov.set_ignore_cursor_events(true);
            #[cfg(windows)]
            overlay_styles(&ov);
            // if another app already holds the hotkey, carry on without it
            if let Err(e) = app.global_shortcut().register(hotkey()) {
                eprintln!("overlay hotkey Ctrl+Shift+A not available: {e}");
            }
            #[cfg(windows)]
            smtc::start(app.handle().clone());
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Album Club");
}
