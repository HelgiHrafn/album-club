# Handover (13 Dec 2026)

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
  `looks\hands-white-blue-source.webp` (white gloves holding a flat blue sleeve on flat black, outside the repo). Recreate the layers with
  `python tools/cut-stage.py "<path>\looks\hands-white-blue-source.webp" stage/dark --blue-sleeve --scope ".t-D.dark"`
  (`--blue-sleeve`: sleeve = the blue blob's bounding box; record = geometric disc fitted to its rim light; back = key on the black by luminance or chroma; thumbs = the non-blue subject inside the sleeve box, recoloured away from blue; shade = the blue's lighting). Looks A–C have no dark mode. (`--white` still works for the older white-on-white-sleeve images.)
- Look E "Red latex": Look D's layout and materials, always dark (`body.t-D.dark.red`, page `#0d0d0d`, red accents, glossy red primary button and stars, red-tinted ornaments), red gloves in `stage/red/` (scoped `.t-D.dark.red` geometry, linked after the dark one). Source `looks\hands-red-blue-source.webp`; recreate with
  `python tools/cut-stage.py "<path>\looks\hands-red-blue-source.webp" stage/red --blue-sleeve --scope ".t-D.dark.red"`. In code `latex()` means "Look D's style" (D or E) and `stageDir()` picks `stage/`, `stage/dark/` or `stage/red/`; no sun/moon toggle in E.
- Gloves are a secret mode (migration 009, `settings.gloves uuid[]`): the gloved hands on the stage show for the members the admin switches on (Gloves switch on each profile, the admin's own included; admin only, looks D/E). `club.gloves` lists who has them on, except the admin, who is on unless listed (`hasGloves()`). Everyone else gets `.stage.bare`: record + a plain CSS sleeve + cover, no back/shade/thumbs layers. `gloved()` / `hasGloves()` in core.js; `gloved()` is false outside the Latex lace looks (D light/dark, E), so Black chrome and Liquid glass always show the bare stage; switching look toggles `.bare` on an open stage (`applyLook()`). Test mode is gloved in D/E.
- Album sources: each album has `source` (`spotify`, `musicbrainz`, `manual`; none = Spotify). The editor has a Spotify link / Search (MusicBrainz + Cover Art Archive, no login) / Manual picker. Stored in the existing jsonb `album`, no migration. Empty `cover` shows a placeholder star.
- Phase B (branch `feature/members-invites`, not merged or pushed; needs `migrations/006-members-invites-queue.sql` first): invite links (`?invite=<code>` opens an in-page Join panel; `create_invite` / `redeem_invite` SQL functions), member profiles (`#/members`, `#/u/<handle>`: name, handle, bio, stats, sections; edit own profile), and a personal queue (reviews with `week` null, planned only; schedule into a week or pull from "From my queue" in a week editor). The header member `<select>` is replaced by a Members button. Accounts without an invite can sign up but have no `members` row, so they stay read-only.
- Club settings (needs `migrations/008-club-settings.sql` first): a one-row `settings` table with an `admin` (member with handle `helgi`) who alone can update it. `hide_until_rated` (default off) brings back the spoiler shield: others' ratings/reviews hidden until you rate the album. The admin toggles it with a switch on their own profile; everyone else sees no switch. Without the migration the app treats it as off.
- Phase C (branch `feature/now-playing-stats`, on top of B, not merged or pushed; needs `migrations/007-now-playing.sql` first): Spotify now playing chip in the header (polls `currently-playing` every 30 s while the page is visible), opt-in sharing with the club (`now_playing` table, members-only read; shown on `#/members` and profiles), and a Stats page (`#/stats`: club stats from reviews, plus your own Spotify top artists/tracks and recently played, nothing saved). Spotify login now asks for `user-read-currently-playing user-read-recently-played user-top-read`; old tokens have no scopes and show a Connect Spotify button.
- Club ratings (branch `feature/club-ratings`, no database change): `albumKeys(a)` decides "same album" (`spotify:<id>` for Spotify albums, plus a normalised `name|artist` key that ignores case, accents, punctuation, `(Deluxe…)`, `- Remastered…` and `[…]`; any shared key matches). "Rated" = my listened row with a score. Until I have rated an album, other members' stars, replay, thoughts and fav/least tracks for it are replaced by a lock "Rate it to see" (home weeks and tiles, album viewer, profile lists, stats "Highest rated"); cover, title, artist and Listened/Planned stay. Signed-out visitors and non-members see everything hidden. The album editor has a Club block (count only until I rate; then average and each member's stars/replay/thoughts, refreshed on next open). Stats: "Club agreement" (albums rated by me and others: Agreed most / Split most), and "Top/Lowest albums" and "Biggest disagreements" only cover albums I rated. Aggregates not tied to one album (member average rating, rating distribution per member) stay visible. Hiding is app-side only: every review is still sent to every browser, so this is a spoiler shield among friends, not security.
- Move an album between weeks: the album editor has a Week field (Queue + every week up to this week + 12, or later if a review lives there; Queue only while Planned). It is part of the Spotify-login draft. No database change.
- Least favourite tracks show as a dislike (thumbs-down, dimmed name) in every look, not struck through.
- Header: on PC every control is 40px tall (`--hh`) in a two-row grid that keeps controls fixed when the language changes: row 1 is the title with the right-anchored looks, language, dark toggle (`#mset`); row 2 is Home/Stats/Members(/My profile) as one `.seg.nav` with `aria-current` (fixed-width buttons), then the now playing chip and sign in/out (fixed width); at 720px and below the same controls sit in a menu panel opened by `#menuBtn` (`menuOpen`/`setMenu()`), tests open it via a click wrapper in `page()`.
- Listening progress (branch `feature/listening-progress`, no database change): while the page is open and visible, `lpPoll()` (js/progress.js) reads `/me/player/recently-played` for the member's own planned albums that have a week, once after load and then at most every 3 minutes (sooner only when the planned set changes). Album id: Spotify rows use `album.id`, others the playlists resolver `plAlbumId` (`sp_alb` cache); tracks via `plTracks`. A play counts when its `track.album.id` equals the album id or its track id is among the album's track ids; distinct track ids only. Stored per browser in localStorage `lp` = `{v:1,after,albums:{<spotifyAlbumId>:[trackIds]},tot:{<albumId>:trackCount}}`, so progress accumulates beyond the 50-play window (nothing in the database, other browsers start from zero). Albums no longer planned are dropped on the next poll; a newly planned album triggers one full 50-play fetch. At 80% or more the card shows "Mark as listened?", which opens the editor with Listened selected (not saved). Own rows only, shown on the home hero, week list, profile lists and the editor (the editor also offers "Connect Spotify" when the scope is missing); 401/403 stop the polling for the page, 429 waits via `spUntil`. The currently playing track is not counted.
- Desktop app (branch `feature/desktop-shell`, no database change; see `desktop/README.md`): a Tauri 2 shell in `desktop/` that opens the live site in its own window. The site detects it by `window.__TAURI__` (`DESKTOP` in i18n.js; `html.desktop` class); desktop-only code is in `js/desktop.js`. Step 1: title bar follows the look (observes `meta[name=theme-color]`), Spotify PKCE login in the system browser with the loopback redirect `SP_LOOP` = `http://127.0.0.1:43117/spotify` (must be added as a redirect URI in the Spotify app; `spotifyLogin()` calls `desktopSpotify()` instead of navigating, then `spResume()` reopens the interrupted editor, the same function main.js uses after the web redirect), share card through a save dialog (`shareBlob()` makes the PNG, `shareCard()` saves or shares it) and a Copy picture button, new-tab links open in the system browser. The site may only call the commands listed in `desktop/src-tauri/capabilities/site.json` (and listen to events). Overlay (needs a new installer; the site part is harmless on the old one): Ctrl+Shift+A toggles a transparent, click-through "now playing" window styled like look D: one paper card with a double hairline frame, Pirata One, corner sparkles, latex track-number tag; dark and red for D dark and E (`desktop/dist/overlay.html`, label `overlay`, never takes focus; borderless/windowed games only, not exclusive fullscreen). Source is the Windows media session (`desktop/src-tauri/src/smtc.rs`); Spotify leaves track numbers empty, so `desktop.js` fills them from the Spotify API on the `np-track` event (`overlay_track_no`), and tells the shell the site language (`overlay_lang`). Windows installer from `.github/workflows/desktop.yml` (Run workflow, or a `desktop-v*` tag for a draft Release). Overlay options (settings page, `#/settings`, per device in localStorage `ovSet` = `{auto:<seconds, 0 = off>,hotkey:<bool>}`): show for 5/10/15/30 s when a new track starts (`overlay_settings`), the hotkey can be turned off (it is then unregistered), and Show/Hide buttons (`overlay_show`); the section shows "Update the desktop app" when the installed app lacks the commands. The shell tracks who showed it (none/auto/manual); a newer track or manual action cancels the auto-hide timer. The window is shown with raw `ShowWindow`, so it is hidden the same way (tao's `hide()` alone did nothing). `np-track` is also sent whenever the overlay is shown without a track number; `overlay_track_no` matches titles loosely. Later steps: drag/paste album links, tray, background tracking.
- Look G "Liquid glass" (branch `feature/liquid-glass`, no database change): light frosted panels (`backdrop-filter`, a top-left sheen layer, bright top edge, 28px corners), pill buttons and a white-thumb segmented control, one system-blue accent, Inter only, no sparkles. The page's colour field is the album in view: `glassTint()` (core.js, called from `render()`) puts the open album's cover (album and edit pages) or this week's first cover on `.liquid` in front of a pastel mesh (`LOOKS.G.bg`), and CSS blurs it to colour. No dark mode, no stage of its own (it uses whatever stage the member has). Styles in `css/look-g.css`; `prefers-reduced-transparency` makes the panels opaque. Motion and lens in `js/glass.js` (`glassFx()`, called from `render()` after `glassTint()`): the selected Home/Stats/Members, language and look segment is one `.thumb` that springs to its new place and stretches on the way (from the position kept in `lgPrev` across re-renders); panels rise in when the route changes; presses squish and tiles lift (CSS, `--spring` is a `linear()` spring set by glass.js); all off with reduced motion. Lens: in Chromium only (`html.lens`, from `navigator.userAgentData` brands: Chrome, Edge, the desktop app's WebView2) small glass (header segments, menu button, status pills on covers, round buttons) gets `backdrop-filter: var(--lens) …`, a per-size SVG `feDisplacementMap` made from a canvas map of the rounded rect, so its rim bends what is behind it; Safari and Firefox ignore SVG backdrop filters and keep the frost. A MutationObserver lenses glass that renders later. The background does not drift in G: moving it made every frosted panel redraw each frame. The desktop overlay still draws in Latex lace for it.
- Look mockups: Documents\Album Club\looks\ (looks.html, look-D.html, stage.html; outside the repo).
- Local copy: Documents\Album Club\album-club. Commits use the GitHub no-reply email.
- `.mcp.json` (git-ignored) points at Supabase's MCP server for this project. It loads in a new
  session in this folder after approving and authenticating it.

## Files
| File | Purpose |
| --- | --- |
| `index.html` | Page head, body markup, then the script tags (no inline css or js) |
| `css/base.css` | Base variables (dark glass) and look C |
| `css/look-d.css` | Look D/E (paper, black latex) and the late media queries |
| `css/look-g.css` | Look G (Liquid glass), loaded last |
| `js/glass.js` | Look G motion (sliding tab thumb, page entrance) and the Chromium lens filters; loaded right after core.js |
| `js/i18n.js` | Globals (`C`, `LIVE`, `sb`, `$`, `esc`, `store`) and EN/IS text (`T`, `lang`, `t`) |
| `js/core.js` | Looks, weeks, icons, data and state, same-album and club visibility, routes, header menu, page, themes |
| `js/auth.js` | Sign in, join with an invite |
| `js/members.js` | Members, profile pages and the settings page (`#/settings`, gear in the header: Spotify sharing, invites, club switches, desktop overlay) |
| `js/spotify.js` | Spotify scopes, now playing, sharing with the club |
| `js/playlists.js` | Spotify playlists (Listened, Favourites) |
| `js/progress.js` | Listening progress on planned albums (recently-played poll, progress line, Mark as listened) |
| `js/stats.js` | Stats page |
| `js/spotify-auth.js` | Spotify PKCE login, cover/link helpers, MusicBrainz |
| `js/editor.js` | Dialogs and the album editor |
| `js/share.js` | Share card: a 1080×1080 PNG of an album in the current look (`shareBlob` makes it, `shareCard` shares, downloads or saves it) |
| `js/desktop.js` | Desktop app only (`DESKTOP`): title bar colour, Spotify login through the system browser, save dialog, links to the browser, overlay language and track number |
| `js/main.js` | Start-up (invite link, PKCE return, `load()`) |
| `config.js` | Supabase URL, publishable key, Spotify client ID (all public by design) |
| `schema.sql` | Full schema for a new project |
| `favicon.*`, `apple-touch-icon.png`, `icon-*.png` | Tab and home-screen icons (black record, red label, on white), drawn by `tools/make-icons.py` |
| `migrations/002-…sql` … `007-…sql` | Upgrades in order: 002 stars/tracks/themes, 003 planned status, 004 no track limit, 005 first-listen, 006 profiles/invites/queue, 007 now playing, 008 club settings, 009 gloves, 010 familiarity |
| `manifest.webmanifest`, `icon-*.png` | Add to Home Screen |
| `tests/smoke.py` | Playwright smoke test in test mode with a fake Spotify; `--only=test,signed,join,spotify,header,weeks,desktop` runs just those parts (`desktop`: a fake `window.__TAURI__`) |
| `README.md` | Setup steps |
| `desktop/` | Desktop app (Tauri shell around the live site, plus the now-playing overlay: `dist/overlay.html`, `src-tauri/src/smtc.rs`); its own README |
| `.github/workflows/desktop.yml` | Builds the Windows installer |

**Load order.** The js files are plain classic scripts (no modules, `defer` or `async`) that share one global scope, loaded in the order above; the order matters. A function or constant used by a statement that runs at load (not inside a function) must be declared in the same file or an earlier one. Functions used only inside other functions can live anywhere. New code: put it in the file for its section and keep the sections in this order.

**Cache-buster.** Every local css/js link in `index.html` ends in `?v=30` (one value, the same everywhere). Bump it in all of them when a change touches those files, because GitHub Pages caches about 10 minutes and old and new files could otherwise load together. (`config.js` has no `?v=`: the smoke test routes it by exact name.)

## Decisions
- External static hosting: a claude.ai page can't fetch from Spotify.
- Spotify authorization code with PKCE, so there is no secret or server.
- Album details are saved with each review, so visitors need no Spotify login.
- Supabase email and password, with public sign-ups off.
- Weeks are perpetual: week 1 starts Mon 7 Dec 2026 and the numbering never resets. `weekAt(n)`/`wk(date)`/`thisWeek()` in core.js are date math; `weeksList(extra)` builds the finite list (week 1 to max(this week + 12, latest review week)) for the editor select; members.js offers this week to +12, `nextFreeWeek()` searches +52.
- Album page (`#/a/<id>`, `albumPage()` in editor.js, branch `feature/chrome-layout`): every album click (home, Up next, Earlier, week list, profile) opens a full page instead of the old viewer dialog (removed). Left: the stage (gloves where on) with week · member, title, artist, stars/replay/first-listen tags, progress, link and Edit review (owner only; opens the editor dialog) / Share. Right: a review box (thoughts, favourites/least) and the track list. Underneath: the member's To listen (planned, this week on, plus queue for the owner) and Previous reviews as tiles linking to their pages. Deleting from the page goes home. The club-ratings lock applies as before.
- Album editor page (`editor()` / `edShell()` in editor.js): no longer a dialog. Existing albums edit at `#/a/<id>/edit`, new ones at `#/new/<week date>` or `#/new/q` (queue); `editor()` pushes that hash itself (so callers like spResume and Mark as listened still just call it) and the router rebuilds it on reload. Same two columns as the album page: stage, details, week, status, rating, replay, first listen, picked by on the left; album source, thoughts and tracks on the right; buttons underneath. Close or Save goes to the album's page (new albums: home; queue: your profile); Delete goes home. A re-render keeps an open editor unless the language changed (`#ed` data-key/data-lang). The week list and other small pop-ups are still dialogs.
- Home (`homeWeeks()` in core.js, `#weeks`): the This week hero, then "Up next" (one tile per album for the next 4 weeks, empty dashed tile for a week with none; one sideways-scrolling row through this week + 52, about 4 tiles visible on phones; ‹ › buttons page it on devices with a mouse), then "Earlier" (month chips that scroll to month headings, one compact row per album, past weeks newest first, a slim row for empty weeks). Tiles/rows carry `data-w` and `data-id`; the smoke test opens far weeks with `ow(pg, date)` (`openWeek(wk(date))`).
- No built-in themes: a week has a theme only when a row in `themes`
  gives it one (shared by the club, editable by any member). Empty input removes it.
- Score stays an integer 1–10, shown as half-stars (7 = 3½). Click the current value to clear.
- One `thoughts` box replaces first impression and verdict (migration joins them).
- Any number of favourite and least favourite tracks (limit dropped in migration 004), stored as track names.
- Several albums per person per week: no unique (user_id, week); rows ordered by id.
- Dates are formatted in code, not with Intl: Chrome has no Icelandic date data.
- Language: EN/IS toggle in the header, remembered per browser; default from the browser language.
- Looks are CSS custom properties on `body.t-C/D/G` (E is `t-D dark red`; looks A and B were removed in Dec 2026, default D); the liquid background is an SVG filter built in JS
  (look D has `paper:true` and no liquid; its ornaments are the `.orn` layer).
- Look D's hands are layered images in `stage/` (record, back, cover, shade, thumbs; also `stage/dark/` and `stage/red/`) positioned by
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

## Spotify API notes (playlists, branch `feature/spotify-playlists`)
Endpoints used (Personal tier, after the Feb/Dec 2026 changes):
- Removed, do not use: `POST /users/{id}/playlists` (use `POST /me/playlists`, JSON `{name, public:false, description}`) and `/playlists/{id}/tracks` (use `/playlists/{id}/items`).
- Find playlists: `GET /me/playlists?limit=50` (follow `next`), exact name and `owner.id` = `GET /me` id. Ids are cached in localStorage `sp_pl` per Spotify user (also `managed` album ids); a 404 on a cached id means look it up by name again, create if missing.
- Read `GET /playlists/{id}/items?limit=50` (uri at `item.uri`, older `track.uri` also accepted). Add `POST .../items` `{uris}` (max 100). Remove `DELETE .../items` `{items:[{uri}]}` (max 100; `tracks:[{uri}]` only as a fallback after a 400).
- Album tracks `GET /albums/{id}/tracks?limit=50`. Search `GET /search?type=album&limit=5&q=album:"x" artist:"y"` (limit max is now 10). Resolved ids for MusicBrainz/manual albums are cached in `sp_alb` (key `name|artist`); not-found is not cached.
- Scopes added: `playlist-modify-private playlist-read-private`. Members must reconnect Spotify once (Connect Spotify on the profile page).
- Covers: a playlist the sync creates gets `covers/listened.jpg` (black latex star on white) or `covers/favourites.jpg` (red latex star on black) via `PUT /playlists/{id}/images` (body: base64 JPEG, `Content-Type: image/jpeg`, max 256 KB; scope `ugc-image-upload`). Only on creation, never on a found playlist (the member may have changed it). Tokens without the scope skip it; a failed upload never stops the sync (`plCover()`).
- Recently played `GET /me/player/recently-played?limit=50[&after=<ms>]` (scope `user-read-recently-played`): items `{track:{id,album:{id}},played_at}`, newest first; `after` is a Unix ms cursor (we keep the newest `played_at` seen) so later polls only return newer plays. Used by listening progress (`js/progress.js`).
- Quota is per developer account (all members of the app share it); a 429 (QUOTA_EXCEEDED) stops the sync and says "try again later". Requests run one after another.
Sync rules (`plSync()`, in the profile's "Spotify playlists" section; also quietly after an editor save when the switch `plOn` is on):
- "Album Club — Listened": every track of each own Listened album, in week order, appended. "Album Club — Favourites": own `fav_tracks` of Listened albums, matched to the album's Spotify tracks by name (case-insensitive, trimmed, also without "- Remaster…"/"(feat…)"); unmatched names are only counted.
- Mirror only what the club manages: add missing uris, remove uris of the club's albums (current Listened albums plus those synced earlier) that are no longer wanted (back to Planned, deleted, heart removed). Tracks the member added by hand are never touched. Albums are tracked per browser (`sp_pl`), so a deleted album synced from another browser is not cleaned up.
- Own rows only; one run at a time (a save during a run queues one more run).

## Next steps
1. Install on the phone and sign in there (home screen apps keep separate storage).
2. Phase B: run `migrations/006-members-invites-queue.sql` in the SQL Editor, then merge. In Supabase turn ON "Allow new users to sign up" (Authentication → Sign In / Providers), keep "Confirm email" on, and add the Pages URL to Authentication → URL Configuration (Site URL + Redirect URLs). Strangers can then create accounts, but without an invite they have no `members` row and cannot write anything.
3. Phase C: run `migrations/007-now-playing.sql` in the SQL Editor before merging. Everyone then reconnects Spotify once (sign-in asks for new permissions: use Connect Spotify on the Stats page or your profile). Friends who should use Spotify features must be added in the Spotify app's User Management (max 5 besides the owner).

## Known limits
- Now playing only updates while the member has Album Club open (and visible); rows older than 60 minutes are not shown. Stats and now playing need the Spotify personal tier's user list: members beyond it see nothing, silently.
- Friends beyond Spotify's 5-user limit can't load Spotify links; they use Search or Manual.
- MusicBrainz allows about 1 request/second and often answers 503 (busy); the app spaces calls 1.1 s apart and retries twice. Cover Art Archive covers are often missing (stored empty, placeholder shown).
- Manual albums have no track data unless typed in.
- Short `spotify.link` URLs are not supported.
- Only the first page of an album's tracks is loaded (up to 50).
- Duplicate track names on one album count as one for favourites.
- Not a blind rating: members see each other's scores once they have rated the same album (hidden in the app only, see State).

## Familiarity (migration 010)
`reviews.familiarity` (smallint 0-2, null = not said): 0 first listen, 1 heard before (once or a few times; relistening to form an opinion), 2 know it well. The editor's "Heard it before?" row sets it; the album page shows it as a tag. `fam(r)` in core.js reads it, falling back to the old `first_listen` boolean (true = 0, false = 1) for rows saved before 010. Saves still write `first_listen` (true only at 0) so pages loaded before the deploy keep working; drop that column in a later migration. Stats: "First listens" tile (level 0 share), the "How well we knew them" card (count and average rating per level, `famHTML()`), and a "Knew it well" tile on profiles.
