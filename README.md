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
3. Authentication > Sign In / Providers: turn OFF "Allow new users to sign up".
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
Add a user in Supabase, then:
`insert into public.members select id, 'Name' from auth.users where email = 'friend@example.com';`
If they should load albums themselves, also add them under your Spotify app's User Management.
Viewing needs no account at all.

## Using it
- Click a week to add an album. Paste a Spotify link, rate with stars (click the left half of a star for ½),
  mark favourite (♥) and least favourite (👎) tracks.
- No Spotify link? Use Search (MusicBrainz) or Manual in the album box to add the album by name or by typing the details.
- "Add another album" adds more than one album to a week. Mark each one Listened or Planned.
- The four round swatches in the header switch the look. The last, Latex lace, shows gloved hands holding the album. In Latex lace a sun/moon button next to the language buttons switches to a dark version with white gloves; it follows your system setting until you press it.
- The pencil at the top of a week adds or edits its theme. Clear the text to remove it.
- EN / IS in the top corner switches language.

## Notes
- Without config the page runs in test mode and saves to this browser only.
- Smoke test: `python tests/smoke.py` (needs `pip install playwright` and `playwright install chromium`).
- Local testing with Spotify: serve on `http://127.0.0.1:8000/` (not `localhost`) and add it as a redirect URI.
- Supabase free projects pause after a period of inactivity; restore from the dashboard if so.
