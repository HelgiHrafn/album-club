# Album Club

Weekly album listening challenge as a static web app. Read HANDOVER.md before making changes.

- No build step: plain HTML/CSS/JS. `index.html` holds the markup; styles are in `css/`, code in `js/` as ordered classic scripts sharing globals (see HANDOVER Files). Keep it that way unless asked.
- A function called at top level must be declared in the same or an earlier script; keep the `?v=` on the css/js links and bump it on deploys.
- `config.js` holds public values only. Never commit the Supabase secret key or the Spotify client secret.
- Escape anything from Spotify or the database with `esc()` before putting it in `innerHTML`.
- Smoke test: `python tests/smoke.py` (needs `playwright` and Chromium). Runs in test mode with a fake Spotify.
- Database changes go in `migrations/` and `schema.sql` together; push page changes only after the migration has run.
- The desktop app (`desktop/`, Tauri) loads this same site. Desktop-only code goes in `js/desktop.js` or behind `DESKTOP`; the website must work unchanged without it. Run `--only=desktop` in the smoke test after touching `spotifyLogin`, `spResume`, `shareBlob`/`shareCard` or the editor footer.
