# Album Club

A one-page album challenge log. Anyone with the link can read; only signed-in members can write.

## Setup (about 20 minutes)

### 1. Host it
Put all these files in a GitHub repo and turn on Pages (Settings > Pages > Deploy from a branch).
Note the address, e.g. `https://you.github.io/album-club/` (keep the trailing slash).

### 2. Supabase (stores reviews)
1. Create a project at supabase.com.
2. SQL Editor: run `schema.sql`. (A project set up before the v2 page instead runs
   `migrations/002-stars-tracks-themes.sql` once.)
3. Authentication > Sign In / Providers: for invites turn ON "Allow new users to sign up" (see Adding a friend); sign-ups without an invite can't write.
4. Authentication > Users > Add user: your email and a password (auto-confirm).
5. Run the `insert into public.members` line at the bottom of `schema.sql` with your email.
6. Copy the project URL and publishable key into `config.js`.

### 3. Spotify
1. developer.spotify.com/dashboard > Create app, pick "Web API".
2. Redirect URI: your Pages address, exactly, with the trailing slash.
3. Copy the Client ID into `config.js`. You don't need the client secret.

Commit `config.js`, open the site, sign in, and paste an album link.
On your phone use "Add to Home Screen".

## Adding a friend
Run `migrations/006-members-invites-queue.sql` (new projects get it through `schema.sql`), then in Supabase turn ON
Authentication > Sign In / Providers > "Allow new users to sign up" (keep "Confirm email" on) and add your Pages address under
Authentication > URL Configuration (Site URL and Redirect URLs).
Then open your profile (Members, then your name), press "Invite a friend" and send them the link. They choose a name and
handle, set a password, confirm their email and are members. Links work once and expire after 14 days; revoke an unused one from the same list.
Accounts made without an invite can read but not write.
Fallback by hand: add a user in Supabase, then
`insert into public.members (user_id, name, handle) select id, 'Name', 'handle' from auth.users where email = 'friend@example.com';`
Spotify's development mode allows 5 other users, so friends beyond that use Search or Manual in the album box. Viewing needs no account.

## Stats and now playing
Run `migrations/007-now-playing.sql` (new projects get it through `schema.sql`). Spotify login now asks for three extra permissions, so everyone reconnects once (Connect Spotify on the Stats page or your profile). The header shows what you are playing; you can opt in to share it with other members (shown on Members and profiles while Album Club is open). **Stats** shows club charts from the reviews, plus your own Spotify top artists, top tracks and recent plays (nothing is saved). Friends who use these need to be in the Spotify app's User Management.

## Using it
- Click a week to add an album. Paste a Spotify link, rate with stars (click the left half of a star for ½),
  mark favourite (♥) and least favourite (👎) tracks.
- No Spotify link? Use Search (MusicBrainz) or Manual in the album box to add the album by name or by typing the details.
- "Add another album" adds more than one album to a week. Mark each one Listened or Planned.
- The round swatches in the header switch the look: Black chrome, Latex lace (the default), Red latex and Liquid glass. Liquid glass is clear frosted glass over the colours of the album you're looking at (this week's on Home). Latex lace shows the album sleeve with the record half out. In Latex lace a sun/moon button left of the swatches switches to a dark version; it follows your system setting until you press it. Red latex is the same layout in always-dark with red accents (no sun/moon button).
- The pencil at the top of a week adds or edits its theme. Clear the text to remove it.
- Members lists everyone; a profile shows stats, this week, planned albums and reviews. On your own profile you can edit it, invite friends, and keep a queue of albums with no week yet (Schedule puts one in a week; a week's editor also offers "From my queue"; **Surprise me** puts a random queued album in your next empty week, with Undo).
- Club ratings: other members' stars, replay answers, thoughts and favourite tracks for an album stay hidden until you have rated the same album yourself. Then the album editor shows a Club section with the average and everyone's take, and the Stats page lists where the club agrees and splits.
- On your profile, "Spotify playlists" keeps two private playlists in your Spotify account (Listened and Favourites) up to date; connect Spotify once to allow it, switch it on, or press Sync now.
- Planned albums show "Played 9 of 12 tracks" from your recent Spotify plays while Album Club is open (needs Spotify connected, counted per browser); at 80% it offers "Mark as listened?".
- To move an album to another week (or to your queue, if it is Planned), open it and change the Week field; it moves when you save.
- **Share** (in an album you saved) makes a square picture of it with your stars and a line from your thoughts, in your look: the share sheet on phones, a download on PC.
- EN / IS in the header switches language. On phones the header shows a menu button (three lines) that opens Home, Stats, Members, the look, language, dark mode and sign in; Escape, tapping outside or choosing a page closes it.

## Desktop app
A Windows app that opens this site in its own window, with Spotify login in your browser and a save dialog for share pictures. See `desktop/README.md`; add `http://127.0.0.1:43117/spotify` as a redirect URI in the Spotify app first.

## Notes
- Without config the page runs in test mode and saves to this browser only.
- Smoke test: `python tests/smoke.py` (needs `pip install playwright` and `playwright install chromium`).
- Local testing with Spotify: serve on `http://127.0.0.1:8000/` (not `localhost`) and add it as a redirect URI.
- Supabase free projects pause after a period of inactivity; restore from the dashboard if so.
