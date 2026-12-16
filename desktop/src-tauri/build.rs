fn main() {
    // An app manifest makes the commands opt-in: the site may call only what capabilities/site.json allows.
    tauri_build::try_build(tauri_build::Attributes::new().app_manifest(
        tauri_build::AppManifest::new().commands(&["spotify_login", "save_image", "set_title_color", "open_external", "overlay_track_no", "overlay_lang", "overlay_state", "overlay_settings", "overlay_show"]),
    ))
    .expect("tauri build");
}
