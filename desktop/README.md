# Album Club desktop app

A Tauri 2 shell: one window on the live site (https://helgihrafn.github.io/album-club/), plus a few things a
browser tab can't do. The site is the app, so a push to Pages updates the desktop app too. Only changes in this
folder need a new installer.

## What the shell adds (step 1)
- Opens the site in its own window and remembers the window's size and position. A second launch focuses the open window.
- `dist/index.html` is the start page. It checks that the site answers, then goes there; offline it says so and retries.
- Title bar takes the look's page colour (the site's `theme-color`): exact colour on Windows 11, light or dark elsewhere.
- Spotify login runs in the system browser, not inside the window. Spotify redirects to `http://127.0.0.1:43117/spotify`,
  where the app listens once (up to 5 minutes) and hands the code back to the page.
- Share card: a save dialog (Downloads) instead of a download, and a **Copy picture** button.
- New-tab links and any page outside the site open in the system browser.

## Now-playing overlay (step 2)
- **Ctrl+Shift+A** shows or hides a small read-only window in the top-left corner of the main monitor: album cover on the left,
  track, artist and album with "4 / 11" on the right. White boxes in a light look, black in a dark one, in the site's language.
  It is click-through and never takes focus, so it works over borderless or windowed games. Exclusive fullscreen games draw
  over it; switch the game to borderless. If another app already holds the hotkey, the app starts without it.
- It reads the Windows media session (`src-tauri/src/smtc.rs`): Spotify, browsers and most players report there.
  Spotify leaves the track number empty, so when the site is open and Spotify is connected, `js/desktop.js` looks it up in the
  Spotify API (`overlay_track_no`) when the track changes.
- The overlay page is `dist/overlay.html` (bundled, loads nothing from the web). The window is created hidden at start and is
  left out of the saved window state. Closing the main window quits the app.
- Options (site settings page, `#/settings`): show it by itself for 5, 10, 15 or 30 seconds when a new track starts (`overlay_settings`),
  turn the hotkey off (it is unregistered so other apps can use Ctrl+Shift+A), and Show/Hide buttons (`overlay_show`). The shell
  remembers who showed it: shown by a new track it hides itself again, shown by the hotkey or the button it stays until hidden.
  A newer track or any manual action cancels the pending auto-hide. The settings live in the site (localStorage `ovSet`) and are
  sent to the shell at start and on change.
- The window is shown with `ShowWindow` directly, so it is also hidden that way (tao's `hide()` does nothing then). Whenever the
  overlay is shown without a track number the shell sends `np-track` to the site, which looks the track up in Spotify.
- Needs a new installer. The site works with the older one: it calls `overlay_lang` and listens for `np-track` only if they exist, and the settings page shows "Update the desktop app" when `overlay_settings` is missing.
- Not tested at runtime in development (no Rust locally); check on Windows that the game keeps focus when the overlay appears.

## One-time setup
In the Spotify developer dashboard, open the Album Club app, then Settings, Redirect URIs, and add
`http://127.0.0.1:43117/spotify` next to the Pages address. Same client ID; the 5-user limit is unchanged.

## Build and run
Needs Node 22 and Rust (https://rustup.rs). Windows 10/11 already has WebView2.
```
cd desktop
npm install
npm run dev     # debug build; ALBUM_CLUB_URL=http://127.0.0.1:8000/ points it at a local copy (debug builds only)
npm run build   # installer in src-tauri/target/release/bundle/nsis/
```
Or let GitHub build it: Actions, "Desktop app", Run workflow (installer as an artifact), or push a tag such as
`desktop-v0.1.0` (a draft Release with the installer). The installer is not code-signed yet, so Windows shows a
SmartScreen warning the first time (More info, then Run anyway).

## How the site and the shell talk
- The site detects the app by `window.__TAURI__` (`DESKTOP` in `js/i18n.js`); everything desktop-only is in
  `js/desktop.js` or behind `DESKTOP`.
- The site may call these commands, and only from `https://helgihrafn.github.io/*` (or `http://127.0.0.1:8000/*`
  for local testing): `spotify_login`, `save_image`, `set_title_color`, `open_external`, `overlay_track_no`, `overlay_lang`, `overlay_settings`, `overlay_show`,
  and listen to events (`src-tauri/capabilities/site.json`, `src-tauri/build.rs`). Capability URLs are origins on purpose: on Windows Tauri checks the
  request's Origin header, which has no path, so `.../album-club/*` matched nothing and every command was refused
  ("not allowed by ACL"). The window still shows only the site (`allowed()` in `main.rs`). The overlay window has its own capability
  (`capabilities/overlay.json`): the command `overlay_state` and event listening, nothing remote. Adding a command means adding it in all three places and in `src-tauri/src/main.rs`.
- An older installed app may meet a newer site: when a later step adds a command, the site should check for it
  and leave the feature out if it is missing.
- Icons are made from `../icon-512.png` with `npm run icons` (then delete the `android`, `ios`, `Square*` and `StoreLogo` files).
