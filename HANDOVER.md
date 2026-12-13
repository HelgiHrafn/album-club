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
- Look D "Latex lace" (Hatari-inspired): paper background with star grid and line ornaments, Pirata One
  titles, square hairline cards, black latex primary button, four-point stars. In its album view
  (viewer and editor) gloved hands hold the sleeve with the record half out; a blank sleeve shows
  before a link is loaded. No database change.
- Look D dark mode: white gloves in `stage/dark/` (scoped `.t-D.dark` geometry), follows the system setting
  (`prefers-color-scheme`); the sun/moon toggle in the header overrides it, stored as `lookDMode` (`dark`/`light`,
  removed when it matches the system again). The source is
  `looks\hands-white-black-source.webp` (white gloves on flat black, outside the repo). Recreate the layers with
  `python tools/cut-stage.py "<path>\looks\hands-white-black-source.webp" stage/dark --white --scope ".t-D.dark"`
  (`--white`: record = geometric disc fitted to its rim light, back/thumbs = luminance key on the black). Looks A–C have no dark mode.
- Album sources: each album has `source` (`spotify`, `musicbrainz`, `manual`; none = Spotify). The editor has a Spotify link / Search (MusicBrainz + Cover Art Archive, no login) / Manual picker. Stored in the existing jsonb `album`, no migration. Empty `cover` shows a placeholder star.
- Least favourite tracks show as a dislike (thumbs-down, dimmed name) in every look, not struck through.
- Look mockups: Documents\Album Club\looks\ (looks.html, look-D.html, stage.html; outside the repo).
- Local copy: Documents\Album Club\album-club. Commits use the GitHub no-reply email.
- `.mcp.json` (git-ignored) points at Supabase's MCP server for this project. It loads in a new
  session in this folder after approving and authenticating it.

## Files
| File | Purpose |
| --- | --- |
| `index.html` | Whole app: UI, Supabase calls, Spotify PKCE login, EN/IS text |
| `config.js` | Supabase URL, publishable key, Spotify client ID (all public by design) |
| `schema.sql` | Full schema for a new project |
| `migrations/002-…sql` … `005-…sql` | Upgrades in order: 002 stars/tracks/themes, 003 planned status, 004 no track limit, 005 first-listen |
| `manifest.webmanifest`, `icon-*.png` | Add to Home Screen |
| `tests/smoke.py` | Playwright smoke test in test mode with a fake Spotify |
| `README.md` | Setup steps |

## Decisions
- External static hosting: a claude.ai page can't fetch from Spotify.
- Spotify authorization code with PKCE, so there is no secret or server.
- Album details are saved with each review, so visitors need no Spotify login.
- Supabase email and password, with public sign-ups off.
- 56 weeks from Mon 7 Dec 2026. No built-in themes: a week has a theme only when a row in `themes`
  gives it one (shared by the club, editable by any member). Empty input removes it.
- Score stays an integer 1–10, shown as half-stars (7 = 3½). Click the current value to clear.
- One `thoughts` box replaces first impression and verdict (migration joins them).
- Any number of favourite and least favourite tracks (limit dropped in migration 004), stored as track names.
- Several albums per person per week: no unique (user_id, week); rows ordered by id.
- Dates are formatted in code, not with Intl: Chrome has no Icelandic date data.
- Language: EN/IS toggle in the header, remembered per browser; default from the browser language.
- Looks are CSS custom properties on `body.t-A/B/C/D`; the liquid background is an SVG filter built in JS
  (look D has `paper:true` and no liquid; its ornaments are the `.orn` layer).
- Look D's hands are layered images in `stage/` (record, back, cover, shade, thumbs) positioned by
  `stage/geometry.css`. To use a new hands image, rerun `python tools/cut-stage.py <image> stage`:
  it finds the sleeve, label and hole and rewrites the layers and geometry.
  Page colour goes on `<html>`: a `<body>` background would paint over the fixed liquid layer.
- Status: 'planned' hides rating/thoughts/track picks in the editor (values are kept). New albums in a
  future week default to planned.
- Sign-in is a non-modal panel: password managers inject their save prompt into a modal dialog, which then closed.

## Spotify limits (checked 12 Dec 2026)
- "Development Mode" is now the Personal tier: owner needs Premium, up to 5 other users, one client ID per developer.
- Refresh tokens expire 6 months after authorization; the app then sends you through Spotify login again.
- https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide

## Next steps
1. Install on the phone and sign in there (home screen apps keep separate storage).

## Known limits
- MusicBrainz allows about 1 request/second and often answers 503 (busy); the app spaces calls 1.1 s apart and retries twice. Cover Art Archive covers are often missing (stored empty, placeholder shown).
- Manual albums have no track data unless typed in.
- Short `spotify.link` URLs are not supported.
- Only the first page of an album's tracks is loaded (up to 50).
- Duplicate track names on one album count as one for favourites.
- No blind rating: members see each other's scores as soon as they are saved.
