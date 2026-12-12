# Handover (12 Dec 2026, evening)

## Goal
Helgi listens to about one album a week and logs a rating and review. Paste a Spotify album
link, the app loads the details. Used on PC and phone. Only Helgi edits for now; anyone with
the link can read. A friend or two may get their own logins later.

## State
- Live at https://helgihrafn.github.io/album-club/ (repo HelgiHrafn/album-club, public, Pages from `main`).
- Supabase project `oyzlasnckjcvzarqadtj` and Spotify app are set up; `config.js` is filled in.
- Checked as a signed-out visitor: reads work; inserts, updates, deletes and sign-ups are refused.
- Helgi signed in and saved a first album with the v1 page.
- v2 is live (migration 002 ran): stars, favourite tracks, several albums a week, editable themes, Icelandic.
- v3: three looks (A Lilac melt default, B Holo ice, C Black chrome; swatches in the header, saved per
  browser), Planned/Listened status, albums side by side, sign-in as an in-page panel (1Password could
  not save the login from the old modal), no year heading. Needs `migrations/003-planned.sql` first.
- Look mockups: Documents\Album Club\looks\looks.html (outside the repo).
- Local copy: Documents\Album Club\album-club. Commits use the GitHub no-reply email.
- `.mcp.json` (git-ignored) points at Supabase's MCP server for this project. It loads in a new
  session in this folder after approving and authenticating it.

## Files
| File | Purpose |
| --- | --- |
| `index.html` | Whole app: UI, Supabase calls, Spotify PKCE login, EN/IS text |
| `config.js` | Supabase URL, publishable key, Spotify client ID (all public by design) |
| `schema.sql` | Full schema for a new project |
| `migrations/002-…sql` | Upgrade from the first schema |
| `manifest.webmanifest`, `icon-*.png` | Add to Home Screen |
| `tests/smoke.py` | Playwright smoke test in test mode with a fake Spotify |
| `README.md` | Setup steps |

## Decisions
- External static hosting: a claude.ai page can't fetch from Spotify.
- Spotify authorization code with PKCE, so there is no secret or server.
- Album details are saved with each review, so visitors need no Spotify login.
- Supabase email and password, with public sign-ups off.
- 56 weeks from Mon 7 Dec 2026. Default theme by month (in code, both languages); a row in
  `themes` overrides one week, shared by the club, editable by any member. Empty input = default.
- Score stays an integer 1–10, shown as half-stars (7 = 3½). Click the current value to clear.
- One `thoughts` box replaces first impression and verdict (migration joins them).
- Up to 3 favourite and 3 least favourite tracks, stored as track names (text arrays).
- Several albums per person per week: no unique (user_id, week); rows ordered by id.
- Dates are formatted in code, not with Intl: Chrome has no Icelandic date data.
- Language: EN/IS toggle in the header, remembered per browser; default from the browser language.
- Looks are CSS custom properties on `body.t-A/B/C`; the liquid background is an SVG filter built in JS.
  Page colour goes on `<html>`: a `<body>` background would paint over the fixed liquid layer.
- Status: 'planned' hides rating/thoughts/track picks in the editor (values are kept). New albums in a
  future week default to planned.
- Sign-in is a non-modal panel: password managers inject their save prompt into a modal dialog, which then closed.

## Spotify limits (checked 12 Dec 2026)
- "Development Mode" is now the Personal tier: owner needs Premium, up to 5 other users, one client ID per developer.
- Refresh tokens expire 6 months after authorization; the app then sends you through Spotify login again.
- https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide

## Next steps
1. Run migration 003, push v3, then test live: 1Password save on sign-in, planned album, looks.
2. Install on the phone and sign in there (home screen apps keep separate storage).

## Known limits
- Short `spotify.link` URLs are not supported.
- Only the first page of an album's tracks is loaded (up to 50).
- Duplicate track names on one album count as one for favourites.
- No blind rating: members see each other's scores as soon as they are saved.
