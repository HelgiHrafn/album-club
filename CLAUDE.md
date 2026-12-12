# Album Club

Weekly album listening challenge as a static web app. Read HANDOVER.md before making changes.

- No build step: plain HTML/CSS/JS in `index.html`. Keep it that way unless asked.
- `config.js` holds public values only. Never commit the Supabase secret key or the Spotify client secret.
- Escape anything from Spotify or the database with `esc()` before putting it in `innerHTML`.
- Smoke test: `python tests/smoke.py` (needs `playwright` and Chromium). Runs in test mode with a fake Spotify.
- Database changes go in `migrations/` and `schema.sql` together; push page changes only after the migration has run.
