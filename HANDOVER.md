# Handover (12 Dec 2026)

## Goal
Helgi listens to about one album a week and logs a rating and review. Paste a Spotify album
link, the app loads the details. Used on PC and phone. Only Helgi edits for now; anyone with
the link can read. A friend or two may get their own logins later.

## State
- App written and committed. Not yet hosted or configured.
- Smoke test covers PC (1100px) and phone (390px) layouts and editing in test mode.
- **Never run against real Supabase or Spotify.** `schema.sql` has not been executed.
- Test mode (empty `config.js`) saves to localStorage. Loading a new album needs a Spotify client ID.

## Files
| File | Purpose |
| --- | --- |
| `index.html` | Whole app: UI, Supabase calls, Spotify PKCE login |
| `config.js` | Supabase URL, publishable key, Spotify client ID (all empty) |
| `schema.sql` | Tables, grants and row-level security |
| `manifest.webmanifest`, `icon-*.png` | Add to Home Screen |
| `tests/smoke.py` | Playwright smoke test |
| `README.md` | Setup steps |

## Decisions
- External static hosting: a claude.ai page can't fetch from Spotify.
- Spotify authorization code with PKCE, so there is no secret or server.
- Album details are saved with each review, so visitors need no Spotify login.
- Supabase email and password, with public sign-ups off.
- Weeks and themes are generated in code: 56 weeks from Mon 7 Dec 2026, theme by month.
- The earlier claude.ai sheet was empty, so nothing was migrated. The app is now the only log.

## Spotify limits (checked 12 Dec 2026)
- Development mode requires the app owner to have Premium (Helgi does) and allows five users.
- https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide

## Next steps
1. Create the GitHub repo and push. On a free plan, GitHub Pages needs the repo to be public.
2. Follow README.md: Pages, Supabase, Spotify app, then fill in `config.js`.
3. Test: sign in, Spotify redirect and return, load, save, edit, delete.
4. Test signed out: reviews visible, no edit controls, and writes rejected by RLS.
5. Install on the phone and repeat the sign-in (home screen apps keep separate storage).

## Known limits
- Short `spotify.link` URLs are not supported.
- Only the first page of an album's tracks is loaded (up to 50).
- A Spotify login redirect discards unsaved form fields.
- No blind rating: members see each other's scores as soon as they are saved.
