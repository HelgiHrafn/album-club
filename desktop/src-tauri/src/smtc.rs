// Now playing from the Windows media session (SMTC): Spotify, browsers and most players report to it.
// A background thread polls once a second and hands changes to crate::publish. Any WinRT error means "nothing playing".
use std::time::Duration;

use base64::{engine::general_purpose::STANDARD, Engine};
use tauri::AppHandle;
use windows::Media::Control::{
    GlobalSystemMediaTransportControlsSessionManager as Manager, GlobalSystemMediaTransportControlsSessionMediaProperties as Props,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
};
use windows::Storage::Streams::DataReader;
use windows::Win32::System::Com::{CoInitializeEx, COINIT_MULTITHREADED};

use crate::Np;

const COVER_MAX: u64 = 4 * 1024 * 1024;

pub fn start(app: AppHandle) {
    std::thread::spawn(move || run(app));
}

/// The cover is read once per track (it can arrive a moment late, so a few tries).
#[derive(Default)]
struct Cache {
    key: String,
    cover: Option<String>,
    tries: u8,
}

fn run(app: AppHandle) {
    unsafe {
        let _ = CoInitializeEx(None, COINIT_MULTITHREADED);
    }
    let mgr = loop {
        match Manager::RequestAsync().and_then(|o| o.join()) {
            Ok(m) => break m,
            Err(_) => std::thread::sleep(Duration::from_secs(5)),
        }
    };
    let mut cache = Cache::default();
    loop {
        crate::publish(&app, read(&mgr, &mut cache));
        std::thread::sleep(Duration::from_secs(1));
    }
}

fn read(mgr: &Manager, cache: &mut Cache) -> Option<Np> {
    let ses = mgr.GetCurrentSession().ok()?;
    let props = ses.TryGetMediaPropertiesAsync().ok()?.join().ok()?;
    let track = props.Title().ok()?.to_string();
    if track.is_empty() {
        return None;
    }
    let status = ses.GetPlaybackInfo().ok().and_then(|i| i.PlaybackStatus().ok());
    if status == Some(Status::Closed) || status == Some(Status::Stopped) {
        return None;
    }
    let artist = props.Artist().map(|s| s.to_string()).unwrap_or_default();
    let album = props.AlbumTitle().map(|s| s.to_string()).unwrap_or_default();
    let num = |r: windows::core::Result<i32>| r.map(|v| v.max(0) as u32).unwrap_or(0);
    let key = format!("{track}\u{1}{artist}\u{1}{album}");
    if cache.key != key {
        *cache = Cache { key, cover: None, tries: 0 };
    }
    if cache.cover.is_none() && cache.tries < 5 {
        cache.tries += 1;
        cache.cover = cover(&props);
    }
    Some(Np {
        track,
        artist,
        album,
        n: num(props.TrackNumber()),
        total: num(props.AlbumTrackCount()),
        cover: cache.cover.clone(),
        playing: status == Some(Status::Playing),
    })
}

/// The thumbnail as a data: URL, or None.
fn cover(props: &Props) -> Option<String> {
    let stream = props.Thumbnail().ok()?.OpenReadAsync().ok()?.join().ok()?;
    let size = stream.Size().ok()?;
    if size == 0 || size > COVER_MAX {
        return None;
    }
    let reader = DataReader::CreateDataReader(&stream).ok()?;
    reader.LoadAsync(size as u32).ok()?.join().ok()?;
    let mut buf = vec![0u8; size as usize];
    reader.ReadBytes(&mut buf).ok()?;
    let mime = if buf.starts_with(b"\x89PNG") {
        "image/png"
    } else if buf.starts_with(b"BM") {
        "image/bmp"
    } else {
        "image/jpeg"
    };
    Some(format!("data:{mime};base64,{}", STANDARD.encode(&buf)))
}
