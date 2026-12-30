"""Smoke test with a fake Spotify. Run: python tests/smoke.py [screenshot-dir] [--only test,signed,join,spotify,playlists,header,club,progress,weeks,desktop]
1. Test mode (no Supabase) at PC and phone sizes: editing, stars, tracks, planned, several albums, themes, Icelandic, looks.
2. Signed-in path against a fake Supabase client: in-page sign-in, add, save, member pages, profile edit, invites, queue.
3. Joining with an invite link.
4. Spotify now playing, sharing with the club, members' now playing and the stats page (fake Spotify, fake Supabase).
5. Spotify playlists (Listened and Favourites) against an in-memory fake of the playlist, album and search endpoints.
6. Club ratings (--only=club): with the admin setting on, others' scores stay hidden until you rate the album (off: open; only the admin sees the switch); club average; agreement on the stats page.
7. Listening progress (--only=progress): recent plays counted against planned albums (fake recently-played with the `after` cursor), the progress line, Mark as listened, per-browser storage.
8. Desktop app (--only=desktop): the site inside the Tauri shell with a fake window.__TAURI__: title bar colour, Spotify login through the
   system browser and the loopback redirect, share card save dialog and Copy picture."""
import time, re, base64, asyncio, pathlib, tempfile, json, sys, http.server, threading, functools
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright, expect

ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
ARGS = [a for a in sys.argv[1:] if not a.startswith("--only")]
ONLY = set(next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--only=")), "").split(",")) - {""}
run = lambda k: not ONLY or k in ONLY  # --only=header runs just the header tests
OUT = ARGS[0] if ARGS else tempfile.mkdtemp()
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
H.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

SVG = "data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' width='9' height='9'%3E%3Crect width='9' height='9' fill='{}'/%3E%3C/svg%3E"
# Old-format test-mode row, to check it is carried over to the new fields.
OLD = {"2026-12-07": {"week": "2026-12-07", "score": 8, "first_impression": "Sounds big", "verdict": "Sample verdict", "best_track": "One",
       "album": {"name": "Sample Album", "artist": "Sample Artist", "year": "1999", "cover": SVG.format("teal"), "tracks": ["One", "Two", "Three"]}}}
FAKE = {"id": "1234567890abcdefghijkl", "name": "Fake Second Album", "artists": [{"name": "Fake Band"}], "release_date": "2001-05-01",
        "images": [{"url": SVG.format("purple")}], "external_urls": {"spotify": "https://open.spotify.com/album/1234567890abcdefghijkl"},
        "tracks": {"items": [{"name": f"Song {i}"} for i in range(1, 9)]}}
LINK = "https://open.spotify.com/album/1234567890abcdefghijkl"
TOKEN = "localStorage.setItem('sp_tok',JSON.stringify({access:'x',refresh:'y',exp:Date.now()+3.6e6}));"

TOKEN_SC = "localStorage.setItem('sp_tok',JSON.stringify({access:'x',refresh:'y',scope:'user-read-currently-playing user-read-recently-played user-top-read',exp:Date.now()+3.6e6}));"
def trk(i, name, artist):
    return {"name": name, "artists": [{"name": artist}], "external_urls": {"spotify": f"https://open.spotify.com/track/{i}"},
            "album": {"name": "Album " + name, "images": [{"url": "https://i.scdn.co/image/big"}, {"url": "https://i.scdn.co/image/mid"}, {"url": "https://i.scdn.co/image/small"}]}}
def playing(i, name, artist, is_playing=True, typ="track"):
    return {"is_playing": is_playing, "currently_playing_type": typ, "item": trk(i, name, artist)}
TOP_ARTISTS = {"items": [{"name": f"Top Artist {i}", "external_urls": {"spotify": f"https://open.spotify.com/artist/a{i}"},
                          **({"images": [{"url": "https://i.scdn.co/image/artist"}]} if i % 2 else {})} for i in range(1, 6)]}
TOP_TRACKS = {"items": [trk(f"t{i}", f"Top Track {i}", f"Top Artist {i}") for i in range(1, 6)]}
RECENT = {"items": [{"track": trk(f"r{i}", f"Recent Track {i}", "Recent Artist"), "played_at": "2026-12-10T11:%02d:00Z" % (50 - i)} for i in range(1, 4)]}

FAKE_SB = """window.supabase={createClient(){
 const db={members:[{user_id:'u1',name:'Helgi',handle:'helgi',bio:null}],reviews:[],themes:[],invites:[],now_playing:[],settings:[]};let session=null,nid=1;window.__calls=[];window.__db=db;window.__npw=0;
 const from=tbl=>{let op='select',val=null;const f=[];const api={
  select(){return api},order(){return api},eq(k,v){f.push([k,v]);return api},
  insert(p){op='insert';val=p;return api},update(p){op='update';val=p;return api},delete(){op='delete';return api},upsert(p){op='upsert';val=p;return api},
  then(ok,bad){const m=r=>f.every(([k,v])=>r[k]===v);let out={data:null,error:null};
   if(op!=='select'&&!session) out.error={message:'permission denied'};
   else if(op==='select') out.data=tbl==='now_playing'&&!session?[]:JSON.parse(JSON.stringify(db[tbl]));
   else if(op==='insert') db[tbl].push({...val,id:nid++});
   else if(op==='update') db[tbl].filter(m).forEach(r=>Object.assign(r,val));
   else if(op==='delete') db[tbl]=db[tbl].filter(r=>!m(r));
   else if(op==='upsert'){const k=tbl==='now_playing'?'user_id':'week';if(tbl==='now_playing') window.__npw++;const i=db[tbl].findIndex(r=>r[k]===val[k]);i>=0?Object.assign(db[tbl][i],val):db[tbl].push(val)}
   return Promise.resolve(out).then(ok,bad)}};return api};
 const rpc=async(fn,a)=>{window.__calls.push(fn);
  if(!session) return{data:null,error:{message:'permission denied'}};
  if(fn==='create_invite'){const code='code'+(nid++)+'x';db.invites.push({code,created_by:session.user.id,created_at:new Date().toISOString(),expires_at:new Date(Date.now()+12096e5).toISOString(),used_by:null});return{data:code,error:null}}
  if(fn==='redeem_invite'){if(db.members.some(m=>m.user_id===session.user.id)) return{data:null,error:null};
   if(a.p_code!=='abc') return{data:null,error:{message:'This invite is used or has expired'}};
   if(db.members.some(m=>m.handle===a.p_handle)) return{data:null,error:{message:'duplicate key value violates unique constraint "members_handle_key"'}};
   db.members.push({user_id:session.user.id,name:a.p_name,handle:a.p_handle,bio:null});return{data:null,error:null}}};
 return{from,rpc,auth:{getSession:async()=>({data:{session}}),
  signInWithPassword:async({email,password})=>password==='pw'?(session={user:{id:'u1',email}},{error:null}):{error:{message:'Invalid login credentials'}},
  signUp:async({email,password})=>{window.__calls.push('signUp');if(email==='confirm@example.com') return{data:{user:{id:'u3'},session:null},error:null};
   session={user:{id:'u2',email}};return{data:{user:session.user,session},error:null}},
  signOut:async()=>{session=null}}}}};"""

TOKEN_PL = TOKEN_SC.replace("user-top-read'", "user-top-read playlist-modify-private playlist-read-private'")
CORS = {"access-control-allow-origin": "*", "access-control-allow-methods": "GET,POST,PUT,DELETE,OPTIONS", "access-control-allow-headers": "authorization,content-type"}

class FakeSp:
    """In-memory Spotify: /me, /me/playlists, /playlists/{id}/items, /albums/{id}/tracks and /search (Personal tier shapes)."""
    def __init__(s):
        s.plays = None; s.rp_q = []; s.rp_status = 200; s.albums = {}; s.search = {}; s.pls = {}; s.log = []; s.limit = False; s.legacy_delete = False; s.n = 0; s.search_q = []
    def uri(s, aid, i): return f"spotify:track:{aid}-{i}"
    def uris(s, aid): return [s.uri(aid, i) for i in range(len(s.albums[aid]))]
    def by_name(s, name, owner="spuser"): return next((p for p in s.pls.values() if p["name"] == name and p["owner"] == owner), None)
    def count(s, method, tail): return sum(1 for m, p, _ in s.log if m == method and p.endswith(tail))
    def page(s, arr, qs, base):
        lim = min(int(qs.get("limit", ["20"])[0]), 50); off = int(qs.get("offset", ["0"])[0])
        nxt = None if off + lim >= len(arr) else f"https://api.spotify.com/v1{base}?limit={lim}&offset={off + lim}"
        return arr[off:off + lim], nxt
    def handle(s, method, path, body):
        u = urlparse(path); qs = parse_qs(u.query); p = u.path; s.log.append((method, p, body))
        if s.limit: return 429, None, {"retry-after": "30"}
        if p == "/me/player/recently-played":   # s.plays = [(played_at ms, track id, album id)]; `after` = ms cursor
            s.rp_q.append(qs)
            if s.rp_status != 200: return s.rp_status, None, {}
            after = int(qs["after"][0]) if "after" in qs else 0; lim = int(qs.get("limit", ["20"])[0]); assert 1 <= lim <= 50, lim
            its = sorted((x for x in s.plays if x[0] > after), reverse=True)[:lim]
            return 200, {"items": [{"track": {"id": tid, "name": tid, "album": {"id": aid}}, "played_at": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ms // 1000)) + f".{ms % 1000:03d}Z"} for ms, tid, aid in its]}, {}
        if p == "/me": return 200, {"id": "spuser"}, {}
        if p == "/me/playlists":
            if method == "POST":
                assert body["public"] is False and body["name"], body
                s.n += 1; pid = f"PL{s.n}"; s.pls[pid] = {"id": pid, "name": body["name"], "owner": "spuser", "items": []}
                return 201, {"id": pid, "name": body["name"]}, {}
            items, nxt = s.page([{"id": x["id"], "name": x["name"], "owner": {"id": x["owner"]}} for x in s.pls.values()], qs, p)
            return 200, {"items": items, "next": nxt}, {}
        m = re.match(r"/playlists/([^/]+)/images$", p)
        if m and method == "PUT":   # body: base64 JPEG (max 256 KB)
            if m.group(1) not in s.pls: return 404, None, {}
            s.pls[m.group(1)]["cover"] = body; return 202, None, {}
        m = re.match(r"/playlists/([^/]+)/items$", p)
        if m:
            pl = s.pls.get(m.group(1))
            if not pl: return 404, None, {}
            if method == "GET":
                items, nxt = s.page([{"item": {"uri": x, "type": "track"}} for x in pl["items"]], qs, p)
                return 200, {"items": items, "next": nxt}, {}
            if method == "POST":
                if len(body["uris"]) > 100: return 400, None, {}
                pl["items"] += body["uris"]; return 201, {"snapshot_id": "x"}, {}
            if method == "DELETE":
                if s.legacy_delete and "items" in body: return 400, None, {}
                lst = body.get("items") or body.get("tracks")
                if not lst or len(lst) > 100: return 400, None, {}
                gone = {x["uri"] for x in lst}; pl["items"] = [x for x in pl["items"] if x not in gone]; return 200, {"snapshot_id": "y"}, {}
        m = re.match(r"/albums/([^/]+)/tracks$", p)
        if m:
            if m.group(1) not in s.albums: return 404, None, {}
            names = s.albums[m.group(1)]; lim = min(int(qs.get("limit", ["20"])[0]), 50); off = int(qs.get("offset", ["0"])[0])
            nxt = None if off + lim >= len(names) else f"https://api.spotify.com/v1{p}?limit={lim}&offset={off + lim}"
            return 200, {"items": [{"name": n, "uri": s.uri(m.group(1), i)} for i, n in enumerate(names) if off <= i < off + lim], "next": nxt}, {}
        if p == "/search":
            lim = int(qs["limit"][0]); assert 1 <= lim <= 10, lim
            q = qs["q"][0]; s.search_q.append(q); nm = re.match(r'album:"(.*?)" artist:"', q).group(1).lower()
            return 200, {"albums": {"items": s.search.get(nm, [])[:lim]}}, {}
        return 404, None, {}

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
GROUPS = {"release-groups": [
    {"id": "aaaaaaaa-0000-0000-0000-000000000001", "title": "Fake Popstar", "primary-type": "Album", "first-release-date": "2024-05-03",
     "artist-credit": [{"name": "Fake", "joinphrase": " & "}, {"name": "Friend", "joinphrase": ""}]},
    {"id": "bbbbbbbb-0000-0000-0000-000000000002", "title": "Covers Missing", "primary-type": "EP", "first-release-date": "2020",
     "artist-credit": [{"name": "Nobody", "joinphrase": ""}]}]}
def _rel(status, date, n):
    return {"status": status, "date": date, "media": [{"tracks": [{"title": f"{status} {date} {i}"} for i in range(n)]}]}
RELEASE = {"releases": [_rel("Bootleg", "2000", 9), _rel("Official", "2025-01-01", 3),
    {"status": "Official", "date": "2024-05-03", "media": [{"tracks": [{"title": "Disc1 A"}, {"title": "Disc1 B"}]}, {"tracks": [{"title": "Disc2 A"}]}]}]}

async def ow(pg, date):
    """Open a week's dialog like a click on its tile would (the home page only lists nearby weeks)."""
    await pg.wait_for_timeout(100)   # let a pending hashchange (which closes the dialog) fire first
    await pg.evaluate("d => { setMenu(false); openWeek(wk(d)) }", date)


async def page(b, width, config, sb_js=""):
    pg = await b.new_page(viewport={"width": width, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
    await pg.clock.install(time="2026-12-10T12:00:00"); await pg.clock.resume()   # starts at this date, then runs normally (timers need it)
    await pg.route("**/config.js", lambda r: r.fulfill(body=config, content_type="text/javascript"))
    await pg.route("**/*supabase*", lambda r: r.fulfill(body=sb_js, content_type="text/javascript"))
    pg.cp = []; pg.sp_urls = []; pg.cp_calls = 0; pg.top_status = 200
    def spotify(r):
        u = r.request.url; pg.sp_urls.append(u)
        if "/me/player/currently-playing" in u:
            pg.cp_calls += 1
            x = pg.cp[min(pg.cp_calls, len(pg.cp)) - 1] if pg.cp else 204
            return r.fulfill(status=x, body="") if isinstance(x, int) else r.fulfill(json=x)
        if "/me/player/recently-played" in u and pg.fk.plays is not None:
            if r.request.method == "OPTIONS": return r.fulfill(status=204, headers=CORS, body="")
            st, js, hd = pg.fk.handle("GET", u.split("/v1", 1)[1], None)
            return r.fulfill(status=st, json=js, headers={**CORS, **hd}) if js is not None else r.fulfill(status=st, body="", headers={**CORS, **hd})
        if "/me/top/" in u or "/me/player/recently-played" in u:
            if pg.top_status != 200: return r.fulfill(status=pg.top_status, body="")
            return r.fulfill(json=TOP_ARTISTS if "/top/artists" in u else TOP_TRACKS if "/top/tracks" in u else RECENT)
        path = u.split("/v1", 1)[1] if "/v1" in u else ""
        if r.request.method == "OPTIONS": return r.fulfill(status=204, headers=CORS, body="")
        if re.match(r"/(me$|me/playlists|playlists/|search|albums/[^/?]+/tracks)", path):
            st, js, hd = pg.fk.handle(r.request.method, path, (r.request.post_data if "/images" in path else r.request.post_data_json) if r.request.post_data else None)
            return r.fulfill(status=st, json=js, headers={**CORS, **hd}) if js is not None else r.fulfill(status=st, body="", headers={**CORS, **hd})
        return r.fulfill(json=FAKE)
    pg.fk = FakeSp()
    await pg.route("https://api.spotify.com/**", spotify)
    await pg.route("https://accounts.spotify.com/**", lambda r: r.fulfill(body="<html>spotify login</html>", content_type="text/html"))
    calls = {"rg": 0}
    def rg(r):
        calls["rg"] += 1
        return r.fulfill(status=503, body="busy") if calls["rg"] == 1 else r.fulfill(json=GROUPS, headers={"access-control-allow-origin": "*"})
    await pg.route("https://musicbrainz.org/ws/2/release-group*", rg)
    await pg.route("https://musicbrainz.org/ws/2/release?*", lambda r: r.fulfill(json=RELEASE, headers={"access-control-allow-origin": "*"}))
    await pg.route("https://i.scdn.co/**", lambda r: r.fulfill(body=PNG, content_type="image/png"))
    await pg.route("https://coverartarchive.org/**", lambda r: r.fulfill(body=PNG, content_type="image/png") if "aaaaaaaa" in r.request.url else r.fulfill(status=404, body=""))
    pg.mb_calls = calls
    # phones: header controls live in the menu panel, so open it for them and close it before touching the page
    _click = pg.click; HDR = (".looks", ".lang", "#tmode", "#gear", "#homeBtn", "#statsBtn", "#membersBtn", "#myBtn", "#auth")
    async def click(sel, *a, **k):
        if sel != "#menuBtn" and await pg.locator("#menuBtn").is_visible():
            op = await pg.locator("#menuBtn").get_attribute("aria-expanded") == "true"
            hdr = sel.startswith(HDR)
            if hdr != op: await _click("#menuBtn")
        return await _click(sel, *a, **k)
    pg.click = click
    return pg, errs

async def test_mode(b, name, width):
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}")
    await pg.add_init_script("if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);%slocalStorage.setItem('lang','en');localStorage.setItem('look','C')}" % (json.dumps(json.dumps(OLD)), TOKEN))
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1500)
    await expect(pg.locator("#yearh")).to_have_count(0)
    await pg.screenshot(path=f"{OUT}/{name}-1-home.png")

    # Existing review: old fields carried over, then rate, pick tracks, save
    await pg.click("#open")
    await expect(pg.locator("[name=thoughts]")).to_have_value("Sounds big\n\nSample verdict")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "listened")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_count(0)
    await pg.click("#first [data-v='0']")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_attribute("data-v", "0")
    await pg.click("#first [data-v='0']")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_count(0)
    await pg.click("#first [data-v='0']")
    await pg.locator("#rater .stars").focus()
    await pg.keyboard.press("ArrowLeft")
    await expect(pg.locator("#rater .stars")).to_have_attribute("aria-valuetext", "3½")
    await pg.click(".tg.fav[data-i='1']"); await pg.click(".tg.least[data-i='2']"); await pg.click("#replay [data-v=Yes]")
    await pg.screenshot(path=f"{OUT}/{name}-2-editor.png")
    await pg.fill("[name=thoughts]", "\n".join(f"line {i}" for i in range(30)))  # long review folds
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero .stars")).to_have_attribute("style", "--v:70%")
    await expect(pg.locator("#hero .alb .quote, #hero .alb .fold")).to_have_count(0)   # compact card: no thoughts on the home page
    await pg.evaluate("location.hash='#/u/you'"); await expect(pg.locator("#hero .fold.long").first).to_be_visible()   # long review folds on the profile
    await pg.click("#hero .fold.long .more"); await expect(pg.locator("#hero .fold.open")).to_have_count(1)
    await expect(pg.locator("#hero .fold.open .more")).to_have_text("Show less")
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click("#hero .cov"); await expect(pg.locator("#hero .apage")).to_be_visible(); await pg.click("#aedit")   # the cover opens the album page; its owner edits from there
    await expect(pg.locator("#ed #first [aria-pressed=true]")).to_have_attribute("data-v", "0")
    await expect(pg.locator("#ed #first button")).to_have_text(["First listen", "Heard before", "Know it well"])
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)

    # Second album in the same week, marked planned
    await pg.click("#open"); await pg.click("#another")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "planned")  # new albums start planned
    await expect(pg.locator("#lsec")).to_be_hidden()
    await expect(pg.locator("#ed [name=thoughts]")).to_be_visible(); await expect(pg.locator(".tg.fav")).not_to_have_count(0)  # notes and tracks while listening
    await expect(pg.locator("#phint")).to_contain_text("write notes and mark tracks")
    await pg.click("#status [data-s=listened]")
    await pg.click("#first [data-v='2']")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_attribute("data-v", "2")
    for i in ("0", "3", "5"): await pg.click(f".tg.fav[data-i='{i}']")
    await pg.click(".tg.fav[data-i='6']")
    await expect(pg.locator(".tg.fav.on")).to_have_count(4)   # no limit on picks
    await pg.click("#status [data-s=planned]")
    await expect(pg.locator("#lsec")).to_be_hidden()
    await pg.fill("[name=picked_by]", "Anna"); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero .alb")).to_have_count(2)
    await expect(pg.locator("#hero .alb.planned .pill")).to_have_text("Planned")
    fams = await pg.evaluate("JSON.parse(localStorage.getItem('demo')).map(r=>[r.familiarity,r.first_listen])")
    assert [0, None] in fams and [2, None] in fams, fams   # familiarity saved; first_listen no longer written (dropped in 011)
    await pg.screenshot(path=f"{OUT}/{name}-3-two.png")

    # The editor is a page, not a dialog: Close leaves it, and so does the browser's Back
    await ow(pg, "2027-03-15")
    await expect(pg.locator("#ed")).to_have_count(1); await expect(pg.locator("dialog[open]")).to_have_count(0)
    assert "/edit" in pg.url or "#/new/" in pg.url, pg.url
    await pg.click("#ed .x"); await expect(pg.locator("#ed")).to_have_count(0)
    await ow(pg, "2027-03-15"); await expect(pg.locator("#ed")).to_have_count(1)
    await pg.go_back(); await expect(pg.locator("#ed")).to_have_count(0)

    # Week view, theme edit from the dialog header
    await ow(pg, "2026-12-07")
    await expect(pg.locator(".arow")).to_have_count(2)
    await pg.click("#dth .pen"); await pg.fill("#dth input", "Chrome core"); await pg.press("#dth input", "Enter")
    await expect(pg.locator("#hth .tt")).to_have_text("Chrome core")
    await pg.click("#dlg .x")

    # Album sources: MusicBrainz search (first call 503 -> retried), then manual entry
    await ow(pg, "2027-03-22")
    await expect(pg.locator("#srcseg [aria-pressed=true]")).to_have_attribute("data-p", "spotify")
    await pg.click("#srcseg [data-p=search]")
    await pg.fill("#sq", "Fake Popstar"); await pg.press("#sq", "Enter")
    await expect(pg.locator("#sres .arow")).to_have_count(2, timeout=15000)
    assert pg.mb_calls["rg"] == 2, pg.mb_calls
    await expect(pg.locator("#sres .arow").first).to_contain_text("Fake & Friend · 2024 · Album")
    await expect(pg.locator("#sres .arow").nth(1)).to_contain_text("EP")
    await pg.wait_for_timeout(800)
    assert await pg.evaluate("[...document.querySelectorAll('#sres img')].every(i=>i.complete&&i.naturalWidth>0)"), "thumbs"
    await pg.screenshot(path=f"{OUT}/{name}-5-search.png")
    await pg.locator("#sres .arow").first.click()
    await expect(pg.locator("#card h3")).to_have_text("Fake Popstar", timeout=15000)
    await expect(pg.locator("#card .sub")).to_contain_text("Fake & Friend")
    await expect(pg.locator("#card a")).to_have_attribute("href", "https://musicbrainz.org/release-group/aaaaaaaa-0000-0000-0000-000000000001")
    await expect(pg.locator("#card a")).to_contain_text("Open in MusicBrainz")
    await expect(pg.locator("ol.tracks li .tn")).to_have_text(["Disc1 A", "Disc1 B", "Disc2 A"])   # official, earliest, both discs
    await expect(pg.locator("ol.tracks li.disc")).to_have_text(["Disc 1", "Disc 2"])
    await expect(pg.locator("#srcbox")).to_be_hidden(); await expect(pg.locator("#srctog")).to_be_visible()   # picker folded once chosen
    # trim: drop disc 2, then one track, restore, drop disc 2 again
    await pg.click("#trim"); await pg.locator("#trk").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-5b-trim.png")
    await pg.click("[data-disc='2']")
    await expect(pg.locator("ol.tracks li .tn")).to_have_text(["Disc1 A", "Disc1 B"]); await expect(pg.locator("ol.tracks li.disc")).to_have_count(0)
    await pg.click(".tx[data-i='0']"); await expect(pg.locator("ol.tracks li .tn")).to_have_text(["Disc1 B"])
    await expect(pg.locator(".tx")).to_have_count(0)   # the last track can't be removed
    await pg.click("#untrim"); await expect(pg.locator("ol.tracks li .tn")).to_have_count(3)
    await pg.click("[data-disc='2']"); await pg.click("#trim")
    await pg.click("#status [data-s=listened]"); await pg.click(".tg.fav[data-i='1']")
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    assert await pg.evaluate("JSON.parse(localStorage.demo).find(r=>r.week==='2027-03-22').album.trimmed"), "trimmed saved"
    await ow(pg, "2027-03-22")
    await expect(pg.locator("ol.tracks li .tn")).to_have_text(["Disc1 A", "Disc1 B"])
    await expect(pg.locator("#ed .ecard a")).to_have_attribute("href", "https://musicbrainz.org/release-group/aaaaaaaa-0000-0000-0000-000000000001")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # second pick has no cover art: stored cover is empty, placeholder shown
    await ow(pg, "2027-03-29")
    await pg.click("#srcseg [data-p=search]"); await pg.fill("#sq", "Covers"); await pg.click("#sgo")
    await expect(pg.locator("#sres .arow")).to_have_count(2, timeout=15000)
    await pg.locator("#sres .arow").nth(1).click()
    await expect(pg.locator("#card h3")).to_have_text("Covers Missing", timeout=15000)
    assert await pg.evaluate("document.querySelector('#card .stage img.cover').src.startsWith('data:image/svg')")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # manual
    await ow(pg, "2027-04-05")
    assert await pg.evaluate("localStorage.getItem('albumSource')") == '"search"'   # last used pane is remembered
    await expect(pg.locator("#srcseg [aria-pressed=true]")).to_have_attribute("data-p", "search")
    await pg.click("#srcseg [data-p=manual]")
    await pg.click("#m-use"); await expect(pg.locator("#ed #smsg")).to_have_text("Title and artist are required.")
    await pg.fill("#m-name", "Home Tape"); await pg.fill("#m-artist", "Local Band")
    await pg.fill("#m-url", "javascript:alert(1)"); await pg.click("#m-use")
    await expect(pg.locator("#ed #smsg")).to_contain_text("must start with http")
    await expect(pg.locator("#card h3")).to_have_count(0)
    await pg.fill("#m-url", "https://www.bandcamp.com/localband"); await pg.fill("#m-cover", "data:image/png;base64,AAAA"); await pg.click("#m-use")
    await expect(pg.locator("#ed #smsg")).to_contain_text("cover link")
    await pg.fill("#m-cover", ""); await pg.fill("#m-year", "2023"); await pg.fill("#m-tracks", " First \n\n Second\n")
    await pg.click("#m-use")
    await expect(pg.locator("#card h3")).to_have_text("Home Tape")
    await expect(pg.locator("#card a")).to_have_text("Open on bandcamp.com ↗")
    await expect(pg.locator("ol.tracks li .tn")).to_have_text(["First", "Second"])
    await pg.screenshot(path=f"{OUT}/{name}-6-manual.png")
    await pg.click("#status [data-s=listened]"); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await ow(pg, "2027-04-05")      # now saved: opens on the manual pane, prefilled
    await expect(pg.locator("#srcseg [aria-pressed=true]")).to_have_attribute("data-p", "manual")
    await expect(pg.locator("#m-name")).to_have_value("Home Tape")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # manual album without tracks or link
    await ow(pg, "2027-04-12"); await pg.click("#srcseg [data-p=manual]")
    await pg.fill("#m-name", "Bare"); await pg.fill("#m-artist", "Nobody"); await pg.click("#m-use")
    await expect(pg.locator("#card h3")).to_have_text("Bare"); await expect(pg.locator("#card a")).to_have_count(0)
    await expect(pg.locator("ol.tracks")).to_have_count(0)
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await ow(pg, "2027-04-05")      # the viewer is shown to non-editors only; here the editor: close, check tile cover
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.locator(".utile[data-w='2027-04-05']").first.scroll_into_view_if_needed()   # week 18, further along the Up next row
    await pg.wait_for_timeout(300)
    assert await pg.evaluate("[...document.querySelectorAll('.utile[data-w=\"2027-04-05\"] img')].every(i=>i.complete&&i.naturalWidth>0)"), "placeholder tile"

    # Members, profile and personal queue in test mode
    await pg.click("#membersBtn"); await expect(pg.locator(".mem")).to_have_count(1)
    await expect(pg.locator(".mem")).to_contain_text("@you")
    await pg.click(".mem")
    await expect(pg.locator(".phead h2")).to_have_text("You")
    await expect(pg.locator("#pinv")).to_have_count(0)                       # invites need a Supabase project
    await expect(pg.locator("#shsw, #hidesw, #glsw, .irow")).to_have_count(0)  # moved to the settings page
    await pg.click("#pset"); await expect(pg.locator("#hero h2")).to_have_text("Settings"); await expect(pg.locator("#hero .sub")).to_have_text("Nothing to set here yet.")
    await expect(pg.locator("#gear")).to_have_attribute("aria-pressed", "true"); await pg.screenshot(path=f"{OUT}/{name}-settings-test.png")
    await pg.evaluate("location.hash='#/'"); await expect(pg.locator("#gear")).to_have_attribute("aria-pressed", "false")
    await pg.click("#gear"); await expect(pg.locator("#gear")).to_have_attribute("aria-pressed", "true")
    await expect(pg.locator("#hero h2")).to_have_text("Settings")   # the header gear navigates there
    await pg.evaluate("location.hash='#/u/you'"); await expect(pg.locator(".phead h2")).to_have_text("You")
    await pg.click("#addq")
    await expect(pg.locator("#ed .kick")).to_have_text("Queue")
    await expect(pg.locator("#ed #wk")).to_have_value(""); await expect(pg.locator("#ed #dth")).to_have_count(0)
    await pg.click("#srcseg [data-p=spotify]")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-7-profile.png")
    # Surprise me: a random queued album goes to the next empty week; Undo puts it back
    await pg.click("#surp")
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(0)
    await expect(pg.locator(".surp [role=status]")).to_contain_text("Fake Second Album is now in Week")
    await expect(pg.locator("[data-sec=secPlanned] .pi", has_text="Fake Second Album")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-7b-surprise.png")
    await pg.click("#surpUndo")
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(1)
    await expect(pg.locator(".surp [role=status]")).to_have_count(0)
    await pg.select_option(".qc select", "2026-12-14"); await pg.click("[data-act=sched]")
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(0)
    await expect(pg.locator("[data-sec=secPlanned] .pi", has_text="Week 2 ·")).to_have_count(1)
    await pg.click("#homeBtn")
    await expect(pg.locator(".utile[data-w='2026-12-14']")).to_have_count(1)
    await pg.evaluate("location.hash='#/u/nobody'"); await expect(pg.locator("#hero h2")).to_have_text("No such member")
    await pg.click("#homeBtn")

    # Looks and Icelandic
    for k in "CD":
        await pg.click(f".looks [data-look={k}]"); await pg.wait_for_timeout(2500)
        await expect(pg.locator("body")).to_have_class(f"t-{k}")
        await pg.screenshot(path=f"{OUT}/{name}-look-{k}.png")
    # Look G (Liquid glass): the colour field is the album in view, else a pastel mesh; no dark toggle
    await pg.click(".looks [data-look=G]"); await expect(pg.locator("body")).to_have_class("t-G"); await expect(pg.locator("#tmode")).to_have_count(0)
    bg = "document.querySelector('.liquid').style.backgroundImage"
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.evaluate("() => { const r = weekRows(thisWeek())[0] || reviews[0]; r.album.cover = 'https://i.scdn.co/image/big'; render() }")
    assert "i.scdn.co/image/big" in await pg.evaluate(bg), await pg.evaluate(bg)
    assert (await pg.evaluate("getComputedStyle(document.querySelector('.hero')).backdropFilter")).startswith("blur")
    if name == "pc":   # one thumb under the selected tab; lens filters on small glass (Chromium)
        await expect(pg.locator("#bar .seg.nav > .thumb")).to_have_count(1)
        assert await pg.evaluate("document.documentElement.classList.contains('lens') && document.querySelectorAll('[data-lens]').length > 0 && !!document.querySelector('svg filter[id^=lg] feDisplacementMap')")
    await pg.screenshot(path=f"{OUT}/{name}-look-G.png")
    await pg.click(".looks [data-look=C]"); assert "i.scdn.co" not in await pg.evaluate(bg)
    await pg.click(".looks [data-look=G]"); assert "i.scdn.co/image/big" in await pg.evaluate(bg)   # back to G: tinted again
    await pg.click(".looks [data-look=D]"); await expect(pg.locator("body")).to_have_class("t-D")
    # Look D dark mode: follows the system setting until the toggle overrides it
    tog = pg.locator("#tmode"); key = "localStorage.getItem('lookDMode')"
    await expect(tog).to_have_attribute("aria-pressed", "false")
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(500)
    await expect(pg.locator("body")).to_have_class("t-D dark")
    assert await pg.evaluate("document.querySelector('meta[name=theme-color]').content") == "#101010"
    await expect(tog).to_have_attribute("aria-pressed", "true")
    await pg.screenshot(path=f"{OUT}/{name}-look-D-dark.png")
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(200); await pg.click("#hero .cov >> nth=0"); await pg.click("#aedit"); await pg.wait_for_timeout(1500)
    srcs = await pg.evaluate("[...document.querySelectorAll('#card .stage img.lay')].map(i=>i.getAttribute('src'))")
    assert srcs and all(x.startswith("stage/dark/") for x in srcs), srcs
    assert await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)"), "dark stage images did not load"
    await pg.screenshot(path=f"{OUT}/{name}-look-D-dark-album.png")
    if name == "pc":  # share card: a 1080x1080 PNG download on PC
        async with pg.expect_download() as dl: await pg.click("#ed #share")
        f = await dl.value; path = f"{OUT}/{name}-share-card-D-dark.png"; await f.save_as(path)
        assert f.suggested_filename.startswith("album-club-") and f.suggested_filename.endswith(".png"), f.suggested_filename
        size = await pg.evaluate("p=>new Promise(ok=>{const i=new Image();i.onload=()=>ok([i.naturalWidth,i.naturalHeight]);i.src=p})", "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode())
        assert size == [1080, 1080], size
        await expect(pg.locator("#ed .msg:not(#smsg)")).to_have_text("Picture saved to your downloads.")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click("#tmode"); await expect(tog).to_have_attribute("aria-pressed", "false")
    await expect(pg.locator("body")).to_have_class("t-D")
    assert await pg.evaluate(key) == "light"
    await pg.reload(); await pg.wait_for_timeout(1000)
    await expect(pg.locator("body")).to_have_class("t-D")
    await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(300)
    await expect(pg.locator("body")).to_have_class("t-D")
    await pg.click("#tmode"); await expect(pg.locator("body")).to_have_class("t-D dark")
    assert await pg.evaluate(key) == "dark"
    await pg.click("#tmode"); await expect(pg.locator("body")).to_have_class("t-D")
    assert await pg.evaluate(key) is None   # back to following the system
    # Look E (Red latex): Look D's layout, always dark, red gloves from stage/red/, no sun/moon toggle
    await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(600)
    await expect(pg.locator("body")).to_have_class("t-D dark red"); await expect(pg.locator("#tmode")).to_have_count(0)
    assert await pg.evaluate("document.querySelector('meta[name=theme-color]').content") == "#0d0d0d"
    await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(300)   # the system setting does not matter
    await expect(pg.locator("body")).to_have_class("t-D dark red")
    await pg.screenshot(path=f"{OUT}/{name}-look-E.png")
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(200); await pg.click("#hero .cov >> nth=0"); await pg.click("#aedit"); await pg.wait_for_timeout(1500)
    srcs = await pg.evaluate("[...document.querySelectorAll('#card .stage img.lay')].map(i=>i.getAttribute('src'))")
    assert srcs and all(x.startswith("stage/red/") for x in srcs), srcs
    assert await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)"), "red stage images did not load"
    await pg.screenshot(path=f"{OUT}/{name}-look-E-album.png")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click(".looks [data-look=D]"); await expect(pg.locator("body")).to_have_class("t-D"); await expect(pg.locator("#tmode")).to_have_count(1)
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(300)
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(200); await pg.click("#hero .cov >> nth=0"); await pg.click("#aedit"); await pg.wait_for_timeout(1500)
    srcs = await pg.evaluate("[...document.querySelectorAll('#card .stage img.lay')].map(i=>i.getAttribute('src'))")
    assert srcs and all(x.startswith("stage/dark/") for x in srcs), srcs   # D dark still has the white gloves
    await pg.click("#ed .x"); await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(300)
    await pg.click(".looks [data-look=C]")
    await expect(pg.locator("body")).to_have_class("t-C"); await expect(pg.locator("#tmode")).to_have_count(0)
    await pg.click(".looks [data-look=D]"); await expect(pg.locator("body")).to_have_class("t-D")
    # Look D: gloved hands hold the album in the album view; a blank sleeve before a link
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(200); await pg.click("#hero .cov >> nth=0"); await pg.click("#aedit"); await pg.wait_for_timeout(1500)
    await expect(pg.locator("#card .stage:not(.blank)")).to_have_count(1)
    loaded = await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)")
    assert loaded, "stage images did not load"
    deco = await pg.evaluate("getComputedStyle(document.querySelector('ol.tracks li.l .tn')).textDecorationLine")
    assert "line-through" not in deco, deco   # a least favourite is a dislike, not a deletion
    await pg.screenshot(path=f"{OUT}/{name}-look-D-album.png")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await ow(pg, "2027-03-15")
    await expect(pg.locator("#card .stage.blank")).to_have_count(1)
    await pg.click("#srcseg [data-p=spotify]")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card .stage:not(.blank) .cover")).to_have_count(1)
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await ow(pg, "2027-04-05"); await pg.wait_for_timeout(1200)   # manual album, placeholder cover in the stage
    await expect(pg.locator("#card .stage:not(.blank)")).to_have_count(1)
    assert await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)"), "stage placeholder"
    await pg.screenshot(path=f"{OUT}/{name}-look-D-manual.png")
    await pg.click("#ed .x"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click(".looks [data-look=C]")
    await pg.click(".lang [data-l=is]")
    await expect(pg.locator("header h1")).to_have_text("Plötuklúbburinn")
    kick = await pg.inner_text("#hero .kick"); tile = await pg.evaluate("range(wk('2027-03-15'),false)")
    wl = await pg.inner_text(".ugrid .uwk")
    assert "VIKA" in kick.upper() and tile == "15.–21. mar." and wl == "Vika 2", (kick, tile, wl)
    await pg.screenshot(path=f"{OUT}/{name}-4-is.png")

    # Delete the second album
    await ow(pg, "2026-12-07"); await pg.click(".arow >> nth=1"); await pg.click("#aedit"); await pg.click("#del"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero .alb")).to_have_count(1)

    # Move an album between weeks from its album view (English again)
    await pg.click(".lang [data-l=en]"); await pg.click(".looks [data-look=C]")
    await ow(pg, "2026-12-07")
    await expect(pg.locator("#wk")).to_have_value("2026-12-07"); await expect(pg.locator("#wk option")).to_have_count(1 + await pg.evaluate("weeksList().length"))
    await expect(pg.locator("#wk option").nth(0)).to_have_text("Queue"); await expect(pg.locator("#wk option").nth(1)).to_contain_text("Week 1 ·")
    await expect(pg.locator("#whint")).to_have_text("")
    await expect(pg.locator("#wk option").nth(0)).to_be_disabled()      # listened: no Queue
    await pg.select_option("#wk", "2026-12-21")
    await expect(pg.locator("#whint")).to_have_text("Moves to Week 3 when you save")
    await pg.screenshot(path=f"{OUT}/{name}-8-move.png")
    await pg.select_option("#wk", "2026-12-07"); await expect(pg.locator("#whint")).to_have_text("")
    await pg.select_option("#wk", "2026-12-21"); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator(".utile[data-w='2026-12-21'][aria-label*='Sample Album']")).to_have_count(1)
    await expect(pg.locator("#hero .alb", has_text="Sample Album")).to_have_count(0)
    await ow(pg, "2026-12-21")
    await expect(pg.locator("#card h3")).to_have_text("Sample Album")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "listened")
    await pg.click("#status [data-s=planned]")
    await expect(pg.locator("#wk option").nth(0)).to_be_enabled()
    await pg.select_option("#wk", "")
    await expect(pg.locator("#whint")).to_have_text("Moves to your queue when you save")
    await pg.click("#status [data-s=listened]")                           # Queue is not allowed while listened: back to the week it was opened in
    await expect(pg.locator("#wk")).to_have_value("2026-12-21"); await expect(pg.locator("#whint")).to_have_text("")
    await pg.click("#status [data-s=planned]"); await pg.select_option("#wk", ""); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator(".utile[data-w='2026-12-21'][aria-label*='Sample Album']")).to_have_count(0)
    await pg.evaluate("location.hash='#/u/you'")
    await expect(pg.locator("[data-sec=secQueue] .pi", has_text="Sample Album")).to_have_count(1)
    await pg.click("[data-sec=secQueue] [data-act=edit]")                 # queued album: choose a week, it is scheduled there
    await expect(pg.locator("#wk")).to_have_value("")
    await pg.select_option("#wk", "2027-01-04"); await expect(pg.locator("#whint")).to_have_text("Moves to Week 5 when you save")
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-sec=secQueue] .pi", has_text="Sample Album")).to_have_count(0)
    await pg.click("#homeBtn")
    await expect(pg.locator(".utile[data-w='2027-01-04'][aria-label*='Sample Album']")).to_have_count(1)
    await ow(pg, "2027-01-04"); await pg.click("#status [data-s=listened]")          # put it back for the later checks
    await pg.select_option("#wk", "2026-12-07"); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await ow(pg, "2026-12-07"); await pg.click("#ed .x")
    await pg.click(".looks [data-look=C]")

    # Profile pages in Look D, light and dark
    await pg.evaluate("location.hash='#/u/you'"); await pg.click(".looks [data-look=D]"); await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(600)
    await expect(pg.locator("[data-sec=secReviews] .pi").first).to_be_visible()
    await pg.screenshot(path=f"{OUT}/{name}-profile-D.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "profile overflow"
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-profile-D-dark.png", full_page=True)
    await pg.evaluate("location.hash='#/members'"); await pg.wait_for_timeout(300)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "members overflow"
    await pg.screenshot(path=f"{OUT}/{name}-members-D-dark.png")
    await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-profile-E.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "profile E overflow"
    await pg.evaluate("location.hash='#/'"); await pg.click(".looks [data-look=C]"); await pg.emulate_media(color_scheme="light")
    width_used = await pg.evaluate("document.documentElement.scrollWidth")
    print(name, "errors:", errs, "| width:", width_used, "| hero:", kick, "| tile:", tile)
    assert not errs and width_used <= width
    await pg.close()

async def signed_in(b, name, width):
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'https://x.supabase.co',SUPABASE_KEY:'k',SPOTIFY_CLIENT_ID:'test'}", FAKE_SB)
    await pg.add_init_script(TOKEN + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#open")).to_be_hidden()                     # visitor, empty week: no edit button
    await expect(pg.locator("#hero .who, header select")).to_have_count(0)
    await pg.click("#auth")
    await expect(pg.locator("#login")).to_be_visible()
    await expect(pg.locator("dialog[open]")).to_have_count(0)            # not a modal
    await pg.fill("#li-email", "h@example.com"); await pg.fill("#li-pw", "wrong"); await pg.click("#login button.primary")
    await expect(pg.locator("#login .msg")).to_have_text("Invalid login credentials")
    await pg.fill("#li-pw", "pw"); await pg.click("#login button.primary")
    await expect(pg.locator("#login")).to_be_hidden()
    await expect(pg.locator("#auth")).to_have_text("Sign out")
    await pg.click("#open"); await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero h2")).to_have_text("Fake Second Album")
    # mark it listened with a rating, so the profile has stats
    await pg.click("#open"); await pg.click("#status [data-s=listened]"); await pg.click("#first [data-v='0']")
    await pg.locator("#rater .stars").focus(); await pg.keyboard.press("End"); await pg.keyboard.press("ArrowLeft"); await pg.keyboard.press("ArrowLeft")
    await pg.fill("[name=thoughts]", "Better than expected."); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)

    # Members and profile pages
    await pg.click("#membersBtn")
    await expect(pg.locator(".mem")).to_have_count(1)
    await expect(pg.locator(".mem")).to_contain_text("@helgi")
    await pg.click(".mem")
    await expect(pg.locator(".phead h2")).to_have_text("Helgi")
    st = await pg.locator(".stat b").all_inner_texts()
    assert st[0] == "1" and "4.0" in st[1] and st[2].startswith("100%") and st[3].startswith("0%") and st[4] == "Fake Band", st
    await expect(pg.locator("[data-sec=secWeek] .pi")).to_have_count(1)
    await expect(pg.locator("[data-sec=secReviews] .pi")).to_have_count(1)
    await expect(pg.locator("[data-sec=secReviews] .quote")).to_have_text("Better than expected.")
    await pg.evaluate("location.hash='#/u/nobody'"); await expect(pg.locator("#hero h2")).to_have_text("No such member")
    await pg.evaluate("location.hash='#/u/helgi'")

    # Edit own profile
    await pg.click("#pedit"); await pg.fill("#pform [name=handle]", "Bad Handle!"); await pg.click("#pform .primary")
    await expect(pg.locator("#pform .msg")).to_contain_text("Handle:")
    await pg.fill("#pform [name=handle]", "helgi"); await pg.fill("#pform [name=bio]", "Listens to one album a week.")
    await pg.click("#pform .primary")
    await expect(pg.locator(".bio")).to_have_text("Listens to one album a week.")
    await expect(pg.locator("#pform")).to_have_count(1); await expect(pg.locator("#pform")).to_be_hidden()

    # Invite (now on the settings page): creates a link, revoke removes it
    await expect(pg.locator("#pinv, .irow")).to_have_count(0)
    await pg.click("#pset"); await expect(pg.locator("#hero h2")).to_have_text("Settings"); await expect(pg.locator("#gear")).to_have_attribute("aria-pressed", "true")
    await pg.screenshot(path=f"{OUT}/{name}-settings-live.png")
    await pg.click("#pinv")
    await expect(pg.locator(".irow input")).to_have_count(1)
    link = await pg.locator(".irow input").input_value()
    assert "?invite=code" in link, link
    await pg.click("[data-copy]"); await expect(pg.locator("[data-copy]")).to_have_text("Copied")
    await pg.click("#pinv"); await expect(pg.locator(".irow")).to_have_count(2)
    await pg.click("[data-revoke] >> nth=0"); await expect(pg.locator(".irow")).to_have_count(1)
    await pg.evaluate("history.back()"); await expect(pg.locator(".phead h2")).to_be_visible()

    # Queue: add, schedule, and pull one into a week from the week editor
    await pg.click("#addq")
    await expect(pg.locator("#ed .kick")).to_have_text("Queue")
    await expect(pg.locator("#ed #wk")).to_have_value(""); await expect(pg.locator("#ed #dth")).to_have_count(0)
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-signed-profile.png", full_page=True)
    await pg.select_option(".qc select", "2026-12-21"); await pg.click("[data-act=sched]")
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(0)
    await pg.click("#homeBtn")
    await expect(pg.locator(".utile[data-w='2026-12-21']")).to_have_count(1)
    await pg.evaluate("location.hash='#/u/helgi'"); await pg.click("#addq"); await pg.fill("#link", LINK); await pg.click("#fetch"); await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(1)
    await pg.click("#homeBtn"); await ow(pg, "2026-12-28")
    await expect(pg.locator("#fq .arow")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-queue-pick.png")
    await pg.click("#fq .arow")
    await expect(pg.locator(".utile[data-w='2026-12-28']")).to_have_count(1)
    await ow(pg, "2026-12-28"); await expect(pg.locator("#fq")).to_have_count(0); await pg.click("#ed .x")
    await pg.evaluate("location.hash='#/u/helgi'"); await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(0)
    # Move the week-1 album to week 5: the row's week changes
    await pg.evaluate("location.hash='#/'"); await ow(pg, "2026-12-07")
    await pg.select_option("#wk", "2027-01-04"); await expect(pg.locator("#whint")).to_have_text("Moves to Week 5 when you save")
    await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    weeks = await pg.evaluate("window.__db.reviews.map(r=>r.week)")
    assert "2027-01-04" in weeks and "2026-12-07" not in weeks, weeks
    await expect(pg.locator(".utile[data-w='2027-01-04']")).to_have_count(1)
    await ow(pg, "2027-01-04"); await pg.click("#status [data-s=planned]"); await pg.select_option("#wk", ""); await pg.click("#save"); await pg.wait_for_timeout(300); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    assert None in await pg.evaluate("window.__db.reviews.map(r=>r.week)")
    await pg.evaluate("location.hash='#/u/helgi'"); await expect(pg.locator("[data-sec=secQueue] .pi")).to_have_count(1)
    await pg.click(".looks [data-look=D]"); await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-signed-profile-D.png", full_page=True)
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-signed-profile-D-dark.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "signed-in profile overflow"
    print(name, "signed-in errors:", errs)
    assert not errs
    await pg.close()

async def joining(b, name, width):
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'https://x.supabase.co',SUPABASE_KEY:'k',SPOTIFY_CLIENT_ID:'test'}", FAKE_SB)
    await pg.add_init_script(TOKEN + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/?invite=abc"); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#login")).to_be_visible(); await expect(pg.locator("#login h2")).to_have_text("Join Album Club")
    await expect(pg.locator("dialog[open]")).to_have_count(0)
    assert "invite" not in await pg.evaluate("location.search") and await pg.evaluate("localStorage.getItem('invite')") == "abc"
    await pg.fill("#jn-name", "Anna Lee")
    await expect(pg.locator("#jn-handle")).to_have_value("annalee")       # prefilled from the name
    await pg.fill("#jn-handle", "Bad Handle!")
    await expect(pg.locator("#login .msg")).to_contain_text("Handle:")
    await pg.fill("#jn-email", "anna@example.com"); await pg.fill("#jn-pw", "longenough1"); await pg.click("#login .primary")
    await expect(pg.locator("#login .msg")).to_contain_text("Handle:")
    assert "signUp" not in await pg.evaluate("window.__calls"), "invalid handle reached the server"
    await pg.screenshot(path=f"{OUT}/{name}-join.png")
    await pg.fill("#jn-handle", "anna"); await pg.fill("#jn-pw", "short"); await pg.click("#login .primary")
    await expect(pg.locator("#login .msg")).to_contain_text("at least 8")
    await pg.fill("#jn-email", "confirm@example.com"); await pg.fill("#jn-pw", "longenough1"); await pg.click("#login .primary")
    await expect(pg.locator("#login .msg")).to_contain_text("Check your email")
    assert await pg.evaluate("localStorage.getItem('invite')") == "abc"   # kept for after the confirmation
    await pg.fill("#jn-email", "anna@example.com"); await pg.fill("#jn-handle", "helgi"); await pg.click("#login .primary")
    await expect(pg.locator("#login .msg")).to_have_text("That handle is taken")
    await pg.fill("#jn-handle", "anna"); await pg.click("#login .primary")
    await expect(pg.locator("#login")).to_be_hidden()
    await expect(pg.locator("#auth")).to_have_text("Sign out")
    await expect(pg.locator("#open")).to_be_visible()                     # a member now: can add albums
    assert await pg.evaluate("localStorage.getItem('invite')") is None
    await pg.click("#membersBtn"); await expect(pg.locator(".mem")).to_have_count(2)
    await pg.screenshot(path=f"{OUT}/{name}-members.png")
    await pg.locator(".mem", has_text="@anna").click()
    await expect(pg.locator(".phead h2")).to_have_text("Anna Lee"); await expect(pg.locator("#pedit")).to_be_visible()
    await expect(pg.locator("#note")).to_be_empty()
    print(name, "join errors:", errs)
    assert not errs
    await pg.close()

    # A signed-in account without an invite is not a member
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'https://x.supabase.co',SUPABASE_KEY:'k',SPOTIFY_CLIENT_ID:'test'}", FAKE_SB.replace("session=null,nid=1","session={user:{id:'u9',email:'x@y.z'}},nid=1"))
    await pg.add_init_script("localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1000)
    await expect(pg.locator("#note")).to_contain_text("ask a member for an invite link")
    await expect(pg.locator("#open")).to_be_hidden()
    assert not errs, errs
    await pg.close()

def seeded(extra_members="", np_rows="[]", session="{user:{id:'u1',email:'h@example.com'}}"):
    cov = lambda c: SVG.format(c).replace("'", "\\'")
    def rv(i, uid, wk, name, artist, score, first, src="spotify", aid=None, status="listened"):
        a = {"name": name, "artist": artist, "year": "2020", "cover": SVG.format("teal"), "source": src, "tracks": []}
        if aid: a["id"] = aid
        return {"id": i, "user_id": uid, "week": wk, "status": status, "score": score, "first_listen": first, "album": a, "thoughts": "", "fav_tracks": [], "least_tracks": []}
    rows = [rv(1, "u1", "2026-12-07", "Alpha", "Artist X", 9, True, aid="A1"), rv(2, "u2", "2026-12-07", "Alpha", "Artist X", 3, False, aid="A1"),
            rv(3, "u1", "2026-12-14", "Beta", "Artist Y", 7, None, aid="B1"), rv(4, "u2", "2026-12-14", "beta", "artist y", 7, None, "manual"),
            rv(5, "u1", "2026-12-21", "Gamma", "Artist X", 5, True, aid="G1"), rv(6, "u1", "2026-12-28", "Delta", "Artist Z", 2, False, aid="D1"),
            rv(7, "u2", "2027-01-04", "Epsilon", "Artist Q", 10, True, aid="E1"), rv(8, "u1", "2027-01-11", "Zeta", "Artist W", 6, True, aid="Z1"),
            rv(9, "u2", "2027-01-11", "Eta", "Artist V", 4, False, aid="H1"), rv(10, "u1", "2027-01-18", "Planned One", "Artist P", None, None, aid="P1", status="planned")]
    sb = FAKE_SB.replace("session=null,nid=1", f"session={session},nid=1")
    sb = sb.replace("reviews:[],", "reviews:" + json.dumps(rows) + ",").replace("settings:[]", "settings:[{id:true,admin:'u1',hide_until_rated:true}]")   # the spoiler shield is off by default now: these tests expect it on
    sb = sb.replace("{user_id:'u1',name:'Helgi',handle:'helgi',bio:null}", "{user_id:'u1',name:'Helgi',handle:'helgi',bio:null},{user_id:'u2',name:'Anna',handle:'anna',bio:null}" + extra_members)
    return sb.replace("now_playing:[]", "now_playing:" + np_rows)
NP_ROWS = ("[{user_id:'u2',track:'Anna Song',artist:'Anna Band',album:'X',cover:null,url:'https://open.spotify.com/track/anna',is_playing:true,updated_at:new Date(Date.now()-60000).toISOString()},"
           "{user_id:'u3',track:'Old Song',artist:'Old Band',album:null,cover:null,url:null,is_playing:true,updated_at:new Date(Date.now()-90*60000).toISOString()},"
           "{user_id:'u4',track:'Mid Song',artist:'Mid Band',album:null,cover:null,url:null,is_playing:false,updated_at:new Date(Date.now()-20*60000).toISOString()}]")
MORE = ",{user_id:'u3',name:'Old Timer',handle:'oldtimer',bio:null},{user_id:'u4',name:'Cleo',handle:'cleo',bio:null}"
SBCFG = "window.CONFIG={SUPABASE_URL:'https://x.supabase.co',SUPABASE_KEY:'k',SPOTIFY_CLIENT_ID:'test'}"
async def visible(pg):
    await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); await pg.wait_for_timeout(500)

async def spotify_feature(b, name, width):
    # 1. Opt-in "Not now": nothing is written, but the chip still shows (one 204 first, then a playing track)
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    pg.cp = [204, playing("t1", "Track One", "Artist A")]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#np")).to_have_count(0)                      # 204: nothing playing, chip hidden
    await expect(pg.locator("#npask")).to_be_visible()
    await expect(pg.locator("#npask")).to_contain_text("Share what you're playing with the club")
    await visible(pg)
    await expect(pg.locator("#np")).to_have_attribute("href", "https://open.spotify.com/track/t1")
    await expect(pg.locator("#np .nt")).to_have_text("Track One — Artist A")
    await expect(pg.locator("#np img")).to_have_count(1); await expect(pg.locator("#np .eq.on")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-np-chip.png")
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "chip overflow"
    await pg.click("#npask [data-a=n]")
    await expect(pg.locator("#npask")).to_be_hidden()
    assert await pg.evaluate("localStorage.getItem('shareNP')") == "false"
    await visible(pg)
    assert await pg.evaluate("window.__db.now_playing.some(r=>r.user_id==='u1')") is False and await pg.evaluate("window.__npw") == 0, "Not now wrote a row"
    await expect(pg.locator("#np")).to_be_visible()
    # long names truncate, no horizontal overflow
    pg.cp = [playing("t2", "A very long track title " * 6, "An equally long artist name " * 5)]
    await visible(pg)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "long chip overflow"
    await pg.screenshot(path=f"{OUT}/{name}-np-chip-long.png")
    # others' now playing on the members page and on profiles
    await pg.click("#membersBtn")
    await expect(pg.locator("[data-npu=u2]")).to_have_text("Listening to Anna Song — Anna Band")
    await expect(pg.locator("[data-npu=u4]")).to_have_text("Last played Mid Song — Mid Band · 20 min ago")
    await expect(pg.locator("[data-npu=u3]")).to_have_text("")            # older than 60 min: nothing
    await expect(pg.locator("[data-npu=u1]")).to_have_text("")
    await pg.screenshot(path=f"{OUT}/{name}-members-np.png")
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "members overflow"
    await pg.locator(".mem", has_text="@anna").click()
    await expect(pg.locator(".phead [data-npu=u2] a")).to_have_attribute("href", "https://open.spotify.com/track/anna")
    await pg.screenshot(path=f"{OUT}/{name}-profile-np.png")
    # a row that changes while the page is open shows up on the next refresh
    await pg.evaluate("window.__db.now_playing.find(r=>r.user_id==='u2').track='Anna Song 2'")
    await pg.clock.run_for(61000); await pg.wait_for_timeout(600)
    await expect(pg.locator("[data-npu=u2]")).to_contain_text("Anna Song 2")
    assert not errs, errs
    await pg.close()

    # 2. Share: writes on start, no write for the same track, one is_playing:false when it stops, switch off deletes
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    pg.cp = [204, playing("t1", "Track One", "Artist A"), playing("t1", "Track One", "Artist A"), 204, 204, playing("t3", "Track Three", "Artist C", False)]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    await visible(pg)
    await pg.click("#npask [data-a=y]"); await pg.wait_for_timeout(400)
    assert await pg.evaluate("localStorage.getItem('shareNP')") == "true"
    row = await pg.evaluate("window.__db.now_playing.find(r=>r.user_id==='u1')")
    assert row and row["track"] == "Track One" and row["artist"] == "Artist A" and row["is_playing"] is True and row["url"] == "https://open.spotify.com/track/t1" and row["cover"] == "https://i.scdn.co/image/mid", row
    assert await pg.evaluate("window.__npw") == 1
    await visible(pg); assert await pg.evaluate("window.__npw") == 1, "same track, no new write"
    await visible(pg)                                                       # 204: stopped
    assert await pg.evaluate("window.__npw") == 2 and not await pg.evaluate("window.__db.now_playing.find(r=>r.user_id==='u1').is_playing")
    await expect(pg.locator("#np")).to_have_count(0)
    await visible(pg); assert await pg.evaluate("window.__npw") == 2, "stopped is written once"
    await visible(pg)                                                       # paused track (item present, is_playing false): chip stays, dimmed
    await expect(pg.locator("#np.off")).to_have_count(1); await expect(pg.locator("#np .eq.on")).to_have_count(0)
    assert await pg.evaluate("window.__npw") == 3
    await pg.evaluate("location.hash='#/u/helgi'"); await expect(pg.locator("#shsw, #spconn")).to_have_count(0)   # not on the profile any more
    await pg.evaluate("location.hash='#/settings'")
    await expect(pg.locator("#shsw")).to_have_attribute("aria-checked", "true")
    await pg.screenshot(path=f"{OUT}/{name}-profile-share.png")
    await pg.click("#shsw")
    await expect(pg.locator("#shsw")).to_have_attribute("aria-checked", "false")
    await pg.wait_for_timeout(300)
    assert await pg.evaluate("window.__db.now_playing.some(r=>r.user_id==='u1')") is False and await pg.evaluate("localStorage.getItem('shareNP')") == "false"
    assert not errs, errs
    await pg.close()

    # 3. Signed out: nobody's now playing, no chip, no Spotify call
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS, session="null"))
    pg.cp = [playing("t1", "Track One", "Artist A")]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/#/members"); await pg.wait_for_timeout(1200)
    await expect(pg.locator(".mem")).to_have_count(4)
    await expect(pg.locator(".npl:not(:empty)")).to_have_count(0)
    await expect(pg.locator("#np, #npask:visible")).to_have_count(0); assert pg.cp_calls == 0
    await pg.evaluate("location.hash='#/u/anna'"); await expect(pg.locator(".phead h2")).to_have_text("Anna")
    await expect(pg.locator(".phead .npl:not(:empty)")).to_have_count(0)
    assert not errs, errs
    await pg.close()

    # 4. Old token without the new scopes: Connect button, no polling, album loading unchanged
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    await pg.add_init_script(TOKEN + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/#/stats"); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#spc")).to_be_visible(); assert pg.cp_calls == 0 and not any("/me/top" in u for u in pg.sp_urls)
    await expect(pg.locator("#np, #npask:visible")).to_have_count(0)
    await pg.evaluate("location.hash='#/settings'"); await expect(pg.locator("#spconn")).to_be_visible(); await expect(pg.locator("#shsw")).to_have_count(0)
    await pg.evaluate("location.hash='#/stats'")
    await pg.screenshot(path=f"{OUT}/{name}-stats-connect.png", full_page=True)
    asked = []
    pg.on("request", lambda r: asked.append(r.url) if "accounts.spotify.com/authorize" in r.url else None)
    await pg.click("#spc"); await pg.wait_for_timeout(800)
    assert asked and "scope=user-read-currently-playing+user-read-recently-played+user-top-read" in asked[0], asked
    assert "code_challenge=" in asked[0] and "state=" in asked[0]
    assert not errs, errs
    await pg.close()

    # 5. 403 (not on the app's user list): chip never shows, polling stops, one quiet note on the stats page
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    pg.cp = [403]; pg.top_status = 403
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    await visible(pg); await visible(pg)
    assert pg.cp_calls == 1, pg.cp_calls
    await expect(pg.locator("#np, #npask:visible")).to_have_count(0)
    await pg.evaluate("location.hash='#/stats'"); await expect(pg.locator("#spquiet")).to_contain_text("isn't available")
    assert not errs, errs
    await pg.close()

    # 6. Stats page
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    pg.cp = [204]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1000)
    await pg.click("#statsBtn")
    await expect(pg.locator("#hero h2").first).to_have_text("Stats")
    tot = await pg.locator("#totals .stat b").all_inner_texts()
    assert tot[0] == "9" and tot[1] == "4" and tot[2].strip() == "2.9" and tot[3].startswith("57%") and "(4 of 7)" in tot[3], tot   # 9 listened, avg 53/9=5.89 -> 2.9 stars
    assert await pg.locator("#fam .hn").all_inner_texts() == ["4", "3", "0"]   # old first_listen rows read as levels 0 and 1
    cols = await pg.locator(".chart .n").all_inner_texts()
    assert cols == ["", "1", "1", "1", "1", "1", "2", "", "1", "1"], cols
    await expect(pg.locator(".chart .col")).to_have_count(10)
    await pg.select_option("#distSel", "u2")
    assert (await pg.locator(".chart .n").all_inner_texts()).count("1") >= 3
    await pg.select_option("#distSel", "")
    await expect(pg.locator(".hrow").first).to_contain_text("Artist X")
    await expect(pg.locator(".hrow .hn").first).to_have_text("3")                    # Alpha x2 + Gamma
    await expect(pg.locator(".hrow:not([data-f])")).to_have_count(5)
    await expect(pg.locator(".mrow")).to_have_count(4)
    await expect(pg.locator(".mrow", has_text="Anna")).to_contain_text("Rate it to see")   # Epsilon is Anna's best but Helgi has not rated it
    await expect(pg.locator("#disagree .drow")).to_have_count(1)
    await expect(pg.locator("#disagree .drow")).to_contain_text("Alpha"); await expect(pg.locator("#disagree .drow")).to_contain_text("spread 3.0")
    await expect(pg.locator("#disagree .drow")).to_contain_text("Helgi 4½"); await expect(pg.locator("#disagree .drow")).to_contain_text("Anna 1½")
    cards = [c.lower() for c in await pg.locator(".scard").all_inner_texts()]
    assert any("top albums" in c and "beta" in c and "epsilon" not in c for c in cards) and not any("lowest rated" in c for c in cards), "ranking cards"   # only the 5 albums Helgi rated count: no separate lowest list
    # Spotify section (nothing is saved): top artists/tracks, recently played, range switch
    await expect(pg.locator("#splists .scard")).to_have_count(3)
    await expect(pg.locator("#splists .scard").first.locator(".srow")).to_have_count(5)
    await expect(pg.locator("#splists .scard").first.locator(".mono")).to_have_count(2)      # artists without an image get a letter
    await expect(pg.locator("#splists .scard").nth(2)).to_contain_text("Recent Track 1")
    assert any("time_range=medium_term&limit=10" in u for u in pg.sp_urls)
    await pg.click("[data-r=short_term]"); await expect(pg.locator("[data-r=short_term]")).to_have_attribute("aria-pressed", "true")
    await expect(pg.locator("#splists .scard")).to_have_count(3)
    assert any("time_range=short_term&limit=10" in u for u in pg.sp_urls)
    await pg.screenshot(path=f"{OUT}/{name}-stats.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "stats overflow"
    await pg.click(".lang [data-l=is]"); await expect(pg.locator("#hero h2").first).to_have_text("Tölfræði")
    await pg.click(".lang [data-l=en]")
    for k in "CD":
        await pg.click(f".looks [data-look={k}]"); await pg.wait_for_timeout(700)
        assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "stats overflow " + k
        if k != "D": await pg.screenshot(path=f"{OUT}/{name}-stats-{k}.png", full_page=True)
    await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-stats-D.png", full_page=True)
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(600)
    await pg.screenshot(path=f"{OUT}/{name}-stats-D-dark.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "stats dark overflow"
    await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(700)
    await pg.screenshot(path=f"{OUT}/{name}-stats-E.png", full_page=True)
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "stats E overflow"
    assert not errs, errs
    await pg.close()
    # fresh club: empty state
    pg, errs = await page(b, width, SBCFG, FAKE_SB)
    await pg.add_init_script("localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/#/stats"); await pg.wait_for_timeout(1000)
    await expect(pg.locator("#nostats")).to_be_visible(); await expect(pg.locator("#spsec")).to_have_count(0)
    assert not errs, errs
    await pg.close()
    print(name, "spotify feature ok")

def drow(i, wk, name, artist, src="spotify", aid=None, status="listened", fav=()):
    a = {"name": name, "artist": artist, "year": "2020", "cover": SVG.format("teal"), "source": src, "tracks": []}
    if aid: a["id"] = aid
    return {"id": i, "week": wk, "status": status, "score": 7, "first_listen": None, "album": a, "thoughts": "", "fav_tracks": list(fav), "least_tracks": []}
PL_ROWS = [drow(1, "2026-12-14", "Beta", "Beta Band", "musicbrainz", fav=["Bee Two", "Missing Song"]),
           drow(2, "2026-12-07", "Alpha", "Artist X", aid="ALPHA", fav=["ONE ", "Two"]),
           drow(3, "2026-12-21", "Gamma", "Nobody", "manual"),
           drow(4, "2026-12-28", "Omega", "Artist O", aid="OMEGA"),
           drow(5, "2027-01-04", "Delta", "Artist D", aid="DELTA", status="planned", fav=["Dee"])]
LISTENED = "Album Club — Listened"; FAVS = "Album Club — Favourites"

def pl_world(fk):
    fk.albums["ALPHA"] = ["One", "Two - Remastered 2011", "Three (feat. Guest)"]
    fk.albums["BETA"] = ["Bee One", "Bee Two"]
    fk.albums["OMEGA"] = [f"Om {i}" for i in range(120)]
    fk.albums["DELTA"] = ["Dee", "Dum"]
    fk.albums["1234567890abcdefghijkl"] = [f"Song {i}" for i in range(1, 9)]
    fk.search["beta"] = [{"id": "BETAX", "name": "Beta", "artists": [{"name": "Other Person"}]},
                         {"id": "BETA", "name": "Beta (Deluxe Edition)", "artists": [{"name": "The Beta Band"}]}]
    fk.search["gamma"] = [{"id": "GX", "name": "Gamma Ray", "artists": [{"name": "Nobody"}]}]
    fk.pls["DECOY"] = {"id": "DECOY", "name": LISTENED, "owner": "someone", "items": ["spotify:track:keep"]}

async def playlists(b, name, width):
    cfg = "window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}"
    seed = "if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);localStorage.setItem('lang','en');localStorage.setItem('look','C')}" % json.dumps(json.dumps(PL_ROWS))
    URL = "http://127.0.0.1:8765/#/u/you"
    sec = lambda pg: pg.locator("#plsec")
    # 1. Token without the playlist scopes: explanation and a connect button, no switch
    pg, errs = await page(b, width, cfg)
    await pg.add_init_script(seed + TOKEN_SC)
    await pg.goto(URL); await pg.wait_for_timeout(1000)
    await expect(sec(pg).locator("h3")).to_have_text("Spotify playlists")
    await expect(pg.locator("#plconn")).to_have_text("Connect Spotify")
    await expect(pg.locator("#plsw")).to_have_count(0); await expect(pg.locator("#plnow")).to_have_count(0)
    await sec(pg).scroll_into_view_if_needed()
    await sec(pg).screenshot(path=f"{OUT}/{name}-pl-1-noscope.png")
    await pg.click("#plconn"); await pg.wait_for_url("**accounts.spotify.com/authorize**")
    assert "playlist-modify-private" in pg.url and "playlist-read-private" in pg.url, pg.url
    assert not errs, errs; await pg.close()

    # 2. With scopes: first sync
    pg, errs = await page(b, width, cfg); fk = pg.fk; pl_world(fk)
    await pg.add_init_script(seed + TOKEN_PL)
    await pg.goto(URL); await pg.wait_for_timeout(1000)
    await expect(pg.locator("#plsw")).to_have_attribute("aria-checked", "false")
    await expect(pg.locator("#pllinks a")).to_have_count(0)
    await sec(pg).screenshot(path=f"{OUT}/{name}-pl-2-scoped.png")
    await pg.click("#plnow")
    await expect(pg.locator("#plmsg")).to_have_text("Playlists updated: 128 added, 0 removed. 1 album not found on Spotify. 1 favourite track not found on the album.", timeout=15000)
    lis, fav = fk.by_name(LISTENED), fk.by_name(FAVS)
    exp = fk.uris("ALPHA") + fk.uris("BETA") + fk.uris("OMEGA")   # week order; Gamma not found; Delta planned
    assert lis["items"] == exp, (len(lis["items"]), lis["items"][:5])
    assert fav["items"] == [fk.uri("ALPHA", 0), fk.uri("ALPHA", 1), fk.uri("BETA", 1)], fav["items"]   # case/trim and "- Remastered" tolerant, Alpha before Beta
    assert fk.pls["DECOY"]["items"] == ["spotify:track:keep"], "touched someone else's playlist"
    assert [x["public"] for m, p, x in fk.log if m == "POST" and p == "/me/playlists"] == [False, False]
    assert not any(p.endswith("/images") for m, p, x in fk.log), "cover without ugc-image-upload"
    assert any(m == "POST" and p.endswith("/items") and len(x["uris"]) == 100 for m, p, x in fk.log), "100 per request"
    assert any('album:"Beta" artist:"Beta Band"' == q for q in fk.search_q) and any(q.startswith('album:"Gamma"') for q in fk.search_q), fk.search_q
    assert json.loads(await pg.evaluate("localStorage.getItem('sp_alb')")) == {"Beta|Beta Band": "BETA"}
    await expect(pg.locator("#pllinks a")).to_have_count(2)
    await expect(pg.locator("#pllinks a").first).to_have_attribute("href", f"https://open.spotify.com/playlist/{lis['id']}")
    await expect(pg.locator("#pllinks a").nth(1)).to_have_attribute("href", f"https://open.spotify.com/playlist/{fav['id']}")
    await sec(pg).scroll_into_view_if_needed()
    await sec(pg).screenshot(path=f"{OUT}/{name}-pl-3-synced.png")
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "overflow"

    # 3. Second sync: nothing changes, no writes
    mark = len(fk.log)
    await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_contain_text("Playlists are up to date.", timeout=15000)
    assert not [1 for m, p, _ in fk.log[mark:] if m in ("POST", "DELETE")], "second sync wrote"
    assert len(set(lis["items"])) == len(lis["items"]), "duplicates"
    # a hand-added track and a deleted playlist: the cached id gives 404, so it is found or created again by name
    lis["items"].append("spotify:track:HAND")
    # 4. Remove a heart: only Favourites loses that track
    await pg.evaluate("""(()=>{const d=JSON.parse(localStorage.demo);d.find(r=>r.id===1).fav_tracks=['Missing Song'];localStorage.demo=JSON.stringify(d)})()""")
    await pg.evaluate("load()"); await pg.click("#plnow")
    await expect(pg.locator("#plmsg")).to_contain_text("0 added, 1 removed", timeout=15000)
    assert fav["items"] == [fk.uri("ALPHA", 0), fk.uri("ALPHA", 1)] and "spotify:track:HAND" in lis["items"] and len(lis["items"]) == 126
    # 5. Alpha back to Planned: its tracks leave both playlists, the hand-added one stays (legacy DELETE body fallback)
    fk.legacy_delete = True
    await pg.evaluate("""(()=>{const d=JSON.parse(localStorage.demo);d.find(r=>r.id===2).status='planned';localStorage.demo=JSON.stringify(d)})()""")
    await pg.evaluate("load()"); await pg.click("#plnow")
    await expect(pg.locator("#plmsg")).to_contain_text("0 added, 5 removed", timeout=15000)
    assert lis["items"] == fk.uris("BETA") + fk.uris("OMEGA") + ["spotify:track:HAND"] and fav["items"] == [], (lis["items"][:4], fav["items"])
    fk.legacy_delete = False
    # 6. Back to Listened: re-added (appended), still no duplicates; then the Listened playlist vanishes on Spotify: found/created again
    await pg.evaluate("""(()=>{const d=JSON.parse(localStorage.demo);d.find(r=>r.id===2).status='listened';localStorage.demo=JSON.stringify(d)})()""")
    await pg.evaluate("load()"); await pg.click("#plnow")
    await expect(pg.locator("#plmsg")).to_contain_text("5 added, 0 removed", timeout=15000)
    assert len(set(lis["items"])) == len(lis["items"]) == 126 and lis["items"][-3:] == fk.uris("ALPHA")
    del fk.pls[lis["id"]]
    await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_have_text(re.compile(r"125 added, 0 removed"), timeout=15000)
    lis2 = fk.by_name(LISTENED); assert lis2["id"] != lis["id"] and sorted(lis2["items"]) == sorted(fk.uris("ALPHA") + fk.uris("BETA") + fk.uris("OMEGA")), len(lis2["items"])
    # 7. Switch on, then a save in the editor syncs by itself
    await pg.click("#plsw"); await expect(pg.locator("#plsw")).to_have_attribute("aria-checked", "true")
    assert await pg.evaluate("localStorage.getItem('plOn')") == "true"
    await pg.wait_for_timeout(500)
    await pg.goto("http://127.0.0.1:8765/#/"); await pg.reload(); await pg.wait_for_timeout(1000)
    mark = len(fk.log)
    await ow(pg, "2027-03-15")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await pg.click("#status [data-s=listened]"); await pg.click("#save")
    for _ in range(40):
        if fk.uris("1234567890abcdefghijkl")[0] in fk.by_name(LISTENED)["items"]: break
        await pg.wait_for_timeout(250)
    assert fk.by_name(LISTENED)["items"][-8:] == fk.uris("1234567890abcdefghijkl"), "no auto sync after save"
    # 8. Switched off: a save does not touch Spotify
    await pg.evaluate("localStorage.setItem('plOn','false')"); mark = len(fk.log)
    await ow(pg, "2027-03-22"); await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await pg.click("#status [data-s=listened]"); await pg.click("#save"); await pg.wait_for_timeout(1200)
    assert len(fk.log) == mark, "synced while switched off"
    # 9. 429: reported, nothing else happens
    await pg.goto(URL); await pg.wait_for_timeout(800)
    fk.limit = True; mark = len(fk.log)
    await pg.click("#plnow")
    await expect(pg.locator("#plmsg")).to_have_text("Spotify is limiting requests. Try again later.", timeout=15000)
    assert len(fk.log) - mark == 1, fk.log[mark:]
    await expect(pg.locator("#plnow")).to_be_enabled()
    assert not errs, errs; await pg.close()

    # 10. Icelandic, and the other looks: screenshots of the section after a sync
    for look, mode in (("C", None), ("D", "light"), ("D", "dark"), ("E", None)):
        pg, errs = await page(b, width, cfg); fk = pg.fk; pl_world(fk)
        await pg.add_init_script(seed + TOKEN_PL + f"localStorage.setItem('look','{look}');" + (f"localStorage.setItem('lookDMode','{mode}');" if mode else ""))
        await pg.goto(URL); await pg.wait_for_timeout(900)
        await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_contain_text("added", timeout=15000)
        await sec(pg).scroll_into_view_if_needed()
        await pg.screenshot(path=f"{OUT}/{name}-pl-look{look}{mode or ''}.png")
        if look == "C":
            await pg.evaluate("localStorage.setItem('lang','is')"); await pg.reload(); await pg.wait_for_timeout(900)
            await expect(sec(pg).locator("h3")).to_have_text("Spilunarlistar á Spotify")
            await expect(pg.locator("#plsw")).to_contain_text("Halda listunum uppfærðum"); await expect(pg.locator("#plnow")).to_have_text("Samstilla núna")
            await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_contain_text("Spilunarlistarnir eru uppfærðir.", timeout=15000)
            await sec(pg).scroll_into_view_if_needed(); await sec(pg).screenshot(path=f"{OUT}/{name}-pl-is.png")
        assert await pg.evaluate("document.documentElement.scrollWidth") <= width, f"overflow {look}"
        assert not errs, errs; await pg.close()

    # 10. With ugc-image-upload: new playlists get the club covers (Listened black on white, Favourites red on black); found ones are left alone
    pg, errs = await page(b, width, cfg); fk = pg.fk; pl_world(fk)
    await pg.add_init_script(seed + TOKEN_PL.replace("playlist-read-private'", "playlist-read-private ugc-image-upload'"))
    await pg.goto(URL); await pg.wait_for_timeout(900)
    await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_contain_text("added", timeout=15000)
    cov = lambda f: base64.b64encode(open(f"{ROOT}/covers/{f}", "rb").read()).decode()
    assert fk.by_name(LISTENED).get("cover") == cov("listened.jpg") and fk.by_name(FAVS).get("cover") == cov("favourites.jpg"), "covers"
    assert len(cov("favourites.jpg")) < 256 * 1024 and len(cov("listened.jpg")) < 256 * 1024, "over Spotify's 256 KB"
    mark = len(fk.log); del fk.pls[fk.by_name(FAVS)["id"]]   # Favourites deleted on Spotify: made again, with its cover
    await pg.click("#plnow"); await expect(pg.locator("#plmsg")).to_contain_text(": 3 added, 0 removed", timeout=15000)
    assert [p for m, p, x in fk.log[mark:] if p.endswith("/images")] == [f"/playlists/{fk.by_name(FAVS)['id']}/images"], fk.log[mark:]
    assert fk.by_name(FAVS).get("cover") == cov("favourites.jpg")
    assert not errs, errs; await pg.close()

async def header_tests(b):
    # PC: equal heights, one row, aria-current
    pg, errs = await page(b, 1100, SBCFG, seeded(MORE, NP_ROWS)); pg.cp = [playing(1, "Track One", "Artist A")]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1500)
    await expect(pg.locator("#menuBtn")).to_be_hidden()
    async def heights(tag):
        hs = await pg.evaluate("[...document.querySelectorAll('#bar .hc:not(#menuBtn)')].filter(e=>e.offsetParent).map(e=>[e.className.slice(0,20),Math.round(e.getBoundingClientRect().height*10)/10])")
        assert len(hs) >= 4 and all(abs(h - 40) <= 1 for _, h in hs), (tag, hs)
        return hs
    for k in "CDE":
        await pg.click(f".looks [data-look={k}]"); await pg.wait_for_timeout(500)
        print("header heights", k, await heights(k))
        if k == "D":
            await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(500); await pg.screenshot(path=f"{OUT}/hdr-pc-D.png", clip={"x":0,"y":0,"width":1100,"height":150})
            await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(500); await pg.screenshot(path=f"{OUT}/hdr-pc-D-dark.png", clip={"x":0,"y":0,"width":1100,"height":150})
        else: await pg.screenshot(path=f"{OUT}/hdr-pc-{k}.png", clip={"x":0,"y":0,"width":1100,"height":150})
    # steady header: switching language moves/resizes no control
    JS = "[...document.querySelectorAll('#bar button, #bar a, #bar .np, header h1')].filter(e=>e.offsetParent).map(e=>{const r=e.getBoundingClientRect();return [e.id||e.dataset.look||(e.dataset.l?'l-'+e.dataset.l:e.tagName+e.className),r.left,r.top,r.width]})"
    for k in "CDE":
        await pg.click(f".looks [data-look={k}]"); await pg.click(".lang [data-l=en]"); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/steady-1100-{k}-en.png", clip={"x":0,"y":0,"width":1100,"height":150})
        en = await pg.evaluate(JS); await pg.click(".lang [data-l=is]"); await pg.wait_for_timeout(400)
        await pg.screenshot(path=f"{OUT}/steady-1100-{k}-is.png", clip={"x":0,"y":0,"width":1100,"height":150})
        isl = await pg.evaluate(JS)
        en = {n: v for n, *v in en if not n.startswith("H1")}; isl = {n: v for n, *v in isl if not n.startswith("H1")}
        assert en.keys() == isl.keys() and len(en) >= 8, (k, en.keys(), isl.keys())
        for n in en:
            assert abs(en[n][0] - isl[n][0]) <= 1 and abs(en[n][2] - isl[n][2]) <= 1 and abs(en[n][1] - isl[n][1]) <= 1, (k, n, en[n], isl[n])
        print("steady header", k, {n: [round(x) for x in v] for n, v in isl.items()})
    await pg.click(".lang [data-l=en]")
    await pg.click(".looks [data-look=C]")
    cur = lambda: pg.locator("#bar [aria-current=page]")
    await expect(cur()).to_have_id("homeBtn")
    await pg.click("#statsBtn"); await expect(cur()).to_have_id("statsBtn")
    await pg.click("#membersBtn"); await expect(cur()).to_have_id("membersBtn")
    await pg.click("header h1 .home"); await expect(cur()).to_have_id("homeBtn"); assert pg.url.endswith("#/"), pg.url   # the title goes home
    await pg.evaluate("scrollTo(0,400)"); await pg.click("header h1 .home"); await pg.wait_for_timeout(900)
    assert await pg.evaluate("scrollY") == 0 and pg.url.endswith("#/")   # on home it scrolls back up
    await pg.click("#membersBtn"); await expect(cur()).to_have_id("membersBtn")
    await pg.evaluate("location.hash='#/u/helgi'"); await pg.wait_for_timeout(300)
    await expect(cur()).to_have_count(1)
    assert await cur().get_attribute("id") in ("myBtn", "membersBtn")
    assert not errs, errs
    await pg.close()
    # 800px: no horizontal overflow, nav and auth on one line, both languages and looks
    pg, errs = await page(b, 800, SBCFG, seeded(MORE, NP_ROWS)); pg.cp = [playing(1, "A Rather Long Track Title Indeed", "Some Artist With A Long Name")]
    await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1500)
    for k in "CD":
        await pg.click(f".looks [data-look={k}]")
        for l in ("en", "is"):
            await pg.click(f".lang [data-l={l}]"); await pg.wait_for_timeout(400)
            ov = await pg.evaluate("document.documentElement.scrollWidth-innerWidth")
            tops = await pg.evaluate("[...document.querySelectorAll('.seg.nav button,.seg.auth button')].map(e=>Math.round(e.getBoundingClientRect().top))")
            assert ov <= 0 and len(set(tops)) == 1, (k, l, ov, tops)
            if k == "D": await pg.screenshot(path=f"{OUT}/steady-800-D-{l}.png", clip={"x":0,"y":0,"width":800,"height":150})
    assert not errs, errs
    await pg.close()
    # phone: compact menu
    for w in (360, 390):
        pg, errs = await page(b, w, SBCFG, seeded(MORE, NP_ROWS)); pg.cp = [playing(1, "A Rather Long Track Title Indeed", "Some Artist With A Long Name")]
        await pg.add_init_script(TOKEN_SC + "localStorage.setItem('lang','en')")
        await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1500)
        btn = pg.locator("#menuBtn"); menu = pg.locator("#menu")
        await expect(btn).to_be_visible(); await expect(btn).to_have_attribute("aria-expanded", "false")
        bb = await btn.bounding_box(); assert round(bb["width"]) == 44 and round(bb["height"]) == 44, bb
        await expect(menu).to_be_hidden(); await expect(pg.locator("#statsBtn")).to_be_hidden(); await expect(pg.locator(".looks")).to_be_hidden()
        await expect(pg.locator("#np")).to_be_visible()
        assert await pg.evaluate("document.documentElement.scrollWidth") <= w, "closed overflow"
        await pg.screenshot(path=f"{OUT}/hdr-phone-{w}-closed.png", clip={"x":0,"y":0,"width":w,"height":200})
        await btn.click(); await expect(menu).to_be_visible(); await expect(btn).to_have_attribute("aria-expanded", "true")
        for sel in ("#homeBtn", "#statsBtn", "#membersBtn", ".looks", ".lang", "#auth"): await expect(pg.locator(sel)).to_be_visible()
        for sel in ("#homeBtn", "#statsBtn", "#membersBtn"):
            assert (await pg.locator(sel).bounding_box())["height"] >= 44
        assert await pg.evaluate("document.documentElement.scrollWidth") <= w, "open overflow"
        if w == 390:
            await pg.wait_for_timeout(300); await pg.screenshot(path=f"{OUT}/hdr-phone-open-A.png", clip={"x":0,"y":0,"width":w,"height":720})
            await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(500); await expect(menu).to_be_visible()
            await pg.screenshot(path=f"{OUT}/hdr-phone-open-E.png", clip={"x":0,"y":0,"width":w,"height":720})
            await pg.click(".looks [data-look=D]"); await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(500); await expect(menu).to_be_visible()
            await expect(pg.locator("#tmode")).to_be_visible()
            await pg.screenshot(path=f"{OUT}/hdr-phone-open-D-dark.png", clip={"x":0,"y":0,"width":w,"height":720})
            await pg.click(".looks [data-look=C]"); await pg.emulate_media(color_scheme="light"); await expect(menu).to_be_visible()
        await pg.locator(".looks [data-look=C]").click(); await expect(pg.locator("body")).to_have_class("t-C"); await expect(menu).to_be_visible()   # look change keeps it open
        await pg.keyboard.press("Escape"); await expect(menu).to_be_hidden(); await expect(btn).to_be_focused()
        await btn.click(); await pg.locator("#statsBtn").click()
        await expect(pg.locator("#hero h2").first).to_have_text("Stats"); await expect(menu).to_be_hidden()
        await btn.click(); await expect(menu).to_be_visible(); await btn.click(); await expect(menu).to_be_hidden()    # toggle
        await btn.click(); await pg.mouse.click(w // 2, 800); await expect(menu).to_be_hidden()                       # outside tap
        await btn.click(); await pg.evaluate("location.hash='#/members'"); await expect(menu).to_be_hidden()          # route change
        assert await pg.evaluate("document.documentElement.scrollWidth") <= w, "page overflow"
        assert not errs, errs
        await pg.close()

def club_world(session="{user:{id:'u1',email:'h@example.com'}}", only=None, hide=True):
    """Four members (Helgi = me, Anna, Bjorn, Cleo) sharing albums: Spotify id match (Alpha), name|artist match with different casing / (Deluxe) (Alpha by Cleo, Gamma, Beta)."""
    cv = SVG.format("teal")
    def rv(i, uid, wk, name, artist, score, src="spotify", aid=None, thoughts="", replay=None, status="listened"):
        a = {"name": name, "artist": artist, "year": "2020", "cover": cv, "source": src, "tracks": []}
        if aid: a["id"] = aid
        return {"id": i, "user_id": uid, "week": wk, "status": status, "score": score, "first_listen": None, "album": a, "thoughts": thoughts, "replay": replay, "fav_tracks": [], "least_tracks": []}
    rows = [rv(1, "u1", "2026-12-07", "Alpha", "Artist X", 9, aid="A1", thoughts="Helgi on Alpha"),
            rv(2, "u2", "2026-12-07", "Alpha", "Artist X", 3, aid="A1", thoughts="Anna on Alpha", replay="No"),
            rv(3, "u3", "2026-12-07", "Alpha", "Artist X", 7, aid="A1", thoughts="Bjorn on Alpha", replay="Maybe"),
            rv(4, "u4", "2026-12-07", "ALPHA (Deluxe Edition)", "artist x", 5, "musicbrainz", "mb1", thoughts="Cleo on Alpha"),
            rv(5, "u1", "2026-12-14", "Beta", "Artist Y", None, aid="B1"),
            rv(6, "u2", "2026-12-14", "Beta", "Artist Y", 8, aid="B1", thoughts="Anna on Beta"),
            rv(7, "u3", "2026-12-14", "beta", "artist y", 6, "manual", thoughts="Bjorn on Beta"),
            rv(8, "u1", "2026-12-21", "Gamma", "Artist X", 5, aid="G1"), rv(9, "u2", "2026-12-21", "GAMMA - Remastered 2011", "Artist X", 5, "manual"),
            rv(10, "u1", "2026-12-28", "Delta", "Artist Z", 2, aid="D1"), rv(11, "u3", "2026-12-28", "Delta", "Artist Z", 10, aid="D1"),
            rv(12, "u1", "2027-01-04", "Eta", "Artist V", 6, aid="H1"), rv(13, "u2", "2027-01-04", "Eta", "Artist V", 7, aid="H1"),
            rv(14, "u2", "2027-01-11", "Epsilon", "Artist Q", 10, aid="E1", thoughts="Anna on Epsilon"), rv(15, "u3", "2027-01-11", "Epsilon", "Artist Q", 4, aid="E1")]
    if only: rows = [r for r in rows if r["user_id"] in only]
    sb = FAKE_SB.replace("session=null,nid=1", f"session={session},nid=1").replace("settings:[]", f"settings:[{{id:true,admin:'u1',hide_until_rated:{str(hide).lower()}}}]").replace("reviews:[],", "reviews:" + json.dumps(rows) + ",")
    return sb.replace("{user_id:'u1',name:'Helgi',handle:'helgi',bio:null}", "{user_id:'u1',name:'Helgi',handle:'helgi',bio:null},{user_id:'u2',name:'Anna',handle:'anna',bio:null},{user_id:'u3',name:'Bjorn',handle:'bjorn',bio:null},{user_id:'u4',name:'Cleo',handle:'cleo',bio:null}")

async def club_ratings(b, name, width):
    async def start(sb, lang="en", hash_="", look="C"):
        pg, errs = await page(b, width, SBCFG, sb)
        await pg.add_init_script(f"localStorage.setItem('lang','{lang}');localStorage.setItem('look','{look}')")
        await pg.goto("http://127.0.0.1:8765/" + hash_); await pg.wait_for_timeout(1000)
        return pg, errs
    async def tile(pg, wk):
        await ow(pg, wk); await expect(pg.locator("#ed")).to_be_visible(); await pg.wait_for_timeout(300)
    # 1. I have not rated Beta: only a count, no scores or text
    pg, errs = await start(club_world())
    await tile(pg, "2026-12-14")
    await expect(pg.locator("#club")).to_contain_text("2 members have rated this. Rate it to see.")
    club = await pg.locator("#club").inner_text(); dlg = await pg.locator("#ed").inner_text()
    assert "Anna on Beta" not in dlg and "Bjorn on Beta" not in dlg and "4.0" not in club and "8" not in club.replace("2 members", ""), dlg
    await expect(pg.locator("#club .stars")).to_have_count(0); await expect(pg.locator("#club .crow")).to_have_count(0)
    await pg.screenshot(path=f"{OUT}/{name}-club-unrated.png")
    # 2. rate it (End = 5 stars): on the next open the club is revealed, average of 10, 8, 6 = 4.0
    await pg.focus("#rater .stars"); await pg.keyboard.press("End"); await pg.click("#save"); await pg.wait_for_timeout(500)
    await tile(pg, "2026-12-14")
    await expect(pg.locator("#club .cavg b")).to_have_text("4.0"); await expect(pg.locator("#club .cavg")).to_contain_text("3 members")
    await expect(pg.locator("#club .crow")).to_have_count(2); await expect(pg.locator("#club")).to_contain_text("Anna on Beta")
    assert not errs, errs
    await pg.close()
    # 3. Alpha (rated): all three others, matched by Spotify id and by name|artist (case, "(Deluxe Edition)"), average (9+3+7+5)/4 = 3.0
    pg, errs = await start(club_world())
    await tile(pg, "2026-12-07")
    await expect(pg.locator("#club .crow")).to_have_count(3)
    await expect(pg.locator("#club .cavg b")).to_have_text("3.0"); await expect(pg.locator("#club .cavg")).to_contain_text("4 members")
    txt = await pg.locator("#club").inner_text()
    for s_ in ("Anna", "Bjorn", "Cleo", "Anna on Alpha", "Bjorn on Alpha", "Cleo on Alpha", "Replay? No", "Replay? Maybe"): assert s_ in txt, (s_, txt)
    await expect(pg.locator("#club .crow .stars")).to_have_count(3)
    await expect(pg.locator("#club a[href='#/u/anna']")).to_have_count(1)
    await pg.screenshot(path=f"{OUT}/{name}-club-rated-A.png")
    assert not errs, errs
    await pg.close()
    # looks D (light, dark) and E with the dialog open
    for look, scheme in (("D", "light"), ("D", "dark"), ("E", "dark")):
        pg, errs = await start(club_world(), look=look)
        await pg.emulate_media(color_scheme=scheme); await pg.wait_for_timeout(700)
        await tile(pg, "2026-12-07"); await expect(pg.locator("#club .crow")).to_have_count(3)
        assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "club overflow " + look
        await pg.locator("#club .crow").nth(2).scroll_into_view_if_needed(); await pg.wait_for_timeout(200)
        await pg.screenshot(path=f"{OUT}/{name}-club-rated-{look}-{scheme}.png"); assert not errs, errs; await pg.close()
    # 4. Another member's page: Alpha (I rated it) is visible, Beta (unrated) and Epsilon are hidden
    pg, errs = await start(club_world(), hash_="#/u/anna")
    R = "[data-sec=secReviews] .pi"; alpha = pg.locator(R, has_text="Alpha"); beta = pg.locator(R, has_text="Beta"); eps = pg.locator(R, has_text="Epsilon")
    await expect(alpha.locator(".stars")).to_have_count(1); await expect(alpha).to_contain_text("Anna on Alpha")
    for it in (beta, eps):
        await expect(it.locator(".stars")).to_have_count(0); await expect(it.locator(".lock")).to_have_count(1); await expect(it).to_contain_text("Rate it to see")
    body = await pg.locator("#hero").inner_text(); assert "Anna on Beta" not in body and "Anna on Epsilon" not in body, body
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "profile overflow"
    await pg.screenshot(path=f"{OUT}/{name}-club-profile.png", full_page=True)
    await pg.click("#vw"); await pg.wait_for_timeout(300)                                   # Anna's weeks: tiles and week 2026-12-14's card
    await expect(pg.locator(".utile[data-w='2026-12-14']")).to_have_count(1); await expect(pg.locator("#weeks .stars, #weeks .lock")).to_have_count(0)   # Up next never shows ratings
    await pg.clock.set_system_time("2027-01-13T12:00:00"); await pg.evaluate("render()"); await pg.wait_for_timeout(200)      # week 6: Earlier lists weeks 5..1
    await expect(pg.locator(".prow[data-w='2026-12-14'] .lock")).to_have_count(1); await expect(pg.locator(".prow[data-w='2026-12-14'] .stars")).to_have_count(0)
    await expect(pg.locator(".prow[data-w='2026-12-07'] .stars")).to_have_count(1)
    await ow(pg, "2026-12-14"); await expect(pg.locator("#hero .apage .lock")).to_have_count(1)
    assert "Anna on Beta" not in await pg.locator("#hero .apage").inner_text()
    await expect(pg.locator("#hero .apage .stars")).to_have_count(0)
    await pg.screenshot(path=f"{OUT}/{name}-club-viewer-hidden.png")
    await ow(pg, "2026-12-07"); await expect(pg.locator("#hero .apage .stars")).to_have_count(1)
    assert "Anna on Alpha" in await pg.locator("#hero .apage").inner_text()
    assert not errs, errs; await pg.close()
    # 5. Signed out: everything hidden, the same way
    pg, errs = await start(club_world(session="null"), hash_="#/u/anna")
    await expect(pg.locator(".pi .stars")).to_have_count(0); await expect(pg.locator(".pi .lock")).to_have_count(6)   # 5 reviews + this week's repeat of Alpha
    body = await pg.locator("#hero").inner_text(); assert "on Alpha" not in body and "on Epsilon" not in body, body
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator(".alb .stars, .utile .stars, .prow .stars")).to_have_count(0); await expect(pg.locator("#weeks")).not_to_contain_text("on Alpha")
    await pg.click("#hero .cov[data-id]"); await expect(pg.locator("#hero .apage")).to_be_visible(); await expect(pg.locator("#hero .apage .stars")).to_have_count(0)
    assert "on Alpha" not in await pg.locator("#hero").inner_text()
    assert not errs, errs; await pg.close()
    # 6. Stats: agreement (rated by me and another): Gamma 0, Eta 0.5 agreed; Delta 4, Alpha 3 split (Beta is unrated, Epsilon not mine)
    pg, errs = await start(club_world(), hash_="#/stats")
    await expect(pg.locator("#agreement")).to_be_visible()
    assert await pg.locator("#agreement .srow b").all_inner_texts() == ["Gamma", "Eta", "Delta", "Alpha"], await pg.locator("#agreement").inner_text()
    assert [x.lower() for x in await pg.locator("#agreement .agh").all_inner_texts()] == ["agreed most", "split most"]
    rows = await pg.locator("#agreement .srow .sr span.sub").all_inner_texts()
    assert rows[0].startswith("2.5 · 2½") and "–" not in rows[0] and rows[1].startswith("3.3 · 3–3½"), rows
    assert rows[2].startswith("3.0 · 1–5 ★") and rows[3].startswith("3.0 · 1½–4½ ★"), rows
    await expect(pg.locator("#agreement .srow img")).to_have_count(4)
    await expect(pg.locator("#disagree")).not_to_contain_text("Epsilon")
    await expect(pg.locator(".mrow", has_text="Anna")).to_contain_text("Rate it to see"); await expect(pg.locator(".mrow", has_text="Anna")).not_to_contain_text("Epsilon")
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "stats overflow"
    await pg.screenshot(path=f"{OUT}/{name}-club-stats.png", full_page=True)
    await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(600); await pg.screenshot(path=f"{OUT}/{name}-club-stats-E.png", full_page=True)
    await expect(pg.locator(".scard", has_text="Top albums")).not_to_contain_text("Epsilon")   # top/lowest lists only cover albums I rated
    assert not errs, errs; await pg.close()
    # 7. Stats without overlap: a hint
    pg, errs = await start(club_world(only=("u2", "u3")), hash_="#/stats")
    await expect(pg.locator("#agreement")).to_contain_text("Rate albums others have rated to see where the club agrees.")
    await expect(pg.locator("#agreement .srow")).to_have_count(0); assert not errs, errs; await pg.close()
    # 8. Icelandic
    pg, errs = await start(club_world(), lang="is", hash_="#/stats")
    await expect(pg.locator("#agreement")).to_contain_text("Samræmi klúbbsins"); await expect(pg.locator("#agreement")).to_contain_text("Mest sammála"); await expect(pg.locator("#agreement")).to_contain_text("Mest ósammála")
    await pg.evaluate("location.hash='#/'"); await tile(pg, "2026-12-14")
    await expect(pg.locator("#club")).to_contain_text("Klúbburinn"); await expect(pg.locator("#club")).to_contain_text("2 meðlimir hafa gefið einkunn. Gefðu einkunn til að sjá.")
    await pg.keyboard.press("Escape"); await pg.evaluate("location.hash='#/u/anna'")
    await expect(pg.locator("[data-sec=secReviews] .pi", has_text="Beta")).to_contain_text("Gefðu einkunn til að sjá")
    assert not errs, errs; await pg.close()
    # 9. Setting off (the default): Beta's club is open without rating; only the admin sees the switch, and it turns hiding on
    pg, errs = await start(club_world(hide=False))
    await tile(pg, "2026-12-14")
    await expect(pg.locator("#club")).to_contain_text("Anna on Beta"); await expect(pg.locator("#club .lockline")).to_have_count(0)
    await pg.keyboard.press("Escape"); await pg.evaluate("location.hash='#/u/anna'")
    await expect(pg.locator("[data-sec=secReviews] .pi", has_text="Beta")).to_contain_text("Anna on Beta"); await expect(pg.locator("#hidesw")).to_have_count(0)
    await pg.evaluate("location.hash='#/settings'"); await expect(pg.locator("#hidesw")).to_have_attribute("aria-checked", "false")
    await pg.click("#hidesw"); await expect(pg.locator("#hidesw")).to_have_attribute("aria-checked", "true")
    assert await pg.evaluate("window.__db.settings[0].hide_until_rated") is True
    await pg.evaluate("location.hash='#/'"); await tile(pg, "2026-12-14")
    await expect(pg.locator("#club")).to_contain_text("2 members have rated this. Rate it to see.")
    assert not errs, errs; await pg.close()
    pg, errs = await start(club_world(session="{user:{id:'u2',email:'a@example.com'}}", hide=False), hash_="#/u/anna")
    await expect(pg.locator("#pedit")).to_be_visible(); await expect(pg.locator("#hidesw")).to_have_count(0)   # not the admin: no switch
    await pg.evaluate("location.hash='#/settings'"); await expect(pg.locator("#hidesw, #glsw")).to_have_count(0); await expect(pg.locator("[data-sec=clubSec]")).to_have_count(0)
    assert not errs, errs; await pg.close()
    # 9b. Gloves are a secret mode: the admin sees the hands and can turn them on per member; others see only sleeve and record
    pg, errs = await start(club_world(hide=False), look="D")
    await tile(pg, "2026-12-14")
    await expect(pg.locator("#ed .stage img[src$='thumbs.webp']")).to_have_count(1); await expect(pg.locator("#ed .stage.bare")).to_have_count(0)
    await pg.keyboard.press("Escape"); await pg.evaluate("location.hash='#/u/helgi'"); await expect(pg.locator("#pedit")).to_be_visible(); await expect(pg.locator("#glsw")).to_have_count(0)   # own switch is on the settings page
    await pg.evaluate("location.hash='#/settings'"); await expect(pg.locator("#glsw")).to_have_attribute("aria-checked", "true")   # my own switch: on by default for the admin
    await pg.evaluate("location.hash='#/u/anna'"); await expect(pg.locator("#glsw")).to_have_attribute("aria-checked", "false")
    await pg.click("#glsw"); await expect(pg.locator("#glsw")).to_have_attribute("aria-checked", "true")
    assert await pg.evaluate("window.__db.settings[0].gloves") == ["u2"]
    # switching my own off: listed (the admin is the other way round), and my stage goes bare; back on removes me again
    await pg.evaluate("location.hash='#/settings'"); await pg.click("#glsw"); await expect(pg.locator("#glsw")).to_have_attribute("aria-checked", "false")
    assert await pg.evaluate("window.__db.settings[0].gloves") == ["u2", "u1"]
    await pg.evaluate("location.hash='#/'"); await tile(pg, "2026-12-14")
    await expect(pg.locator("#ed .stage.bare")).to_have_count(1); await expect(pg.locator("#ed .stage img[src$='thumbs.webp']")).to_have_count(0)
    await pg.keyboard.press("Escape"); await pg.evaluate("location.hash='#/settings'"); await pg.click("#glsw")
    await expect(pg.locator("#glsw")).to_have_attribute("aria-checked", "true"); assert await pg.evaluate("window.__db.settings[0].gloves") == ["u2"]
    assert not errs, errs; await pg.close()
    for gl, want in (("[]", 0), ("['u2']", 1)):
        sb = club_world(session="{user:{id:'u2',email:'a@example.com'}}", hide=False).replace("hide_until_rated:false}", f"hide_until_rated:false,gloves:{gl}}}")
        pg, errs = await start(sb, look="D")
        await tile(pg, "2026-12-14")
        await expect(pg.locator("#ed .stage img[src$='thumbs.webp']")).to_have_count(want); await expect(pg.locator("#ed .stage img[src$='back.webp']")).to_have_count(want)
        await expect(pg.locator("#ed .stage.bare")).to_have_count(1 - want); await expect(pg.locator("#ed .stage img[src$='record.webp']")).to_have_count(1)
        if not want: await pg.screenshot(path=f"{OUT}/{name}-no-gloves.png")
        await pg.keyboard.press("Escape"); await pg.evaluate("location.hash='#/u/bjorn'"); await expect(pg.locator("#vw")).to_be_visible()
        await expect(pg.locator("#glsw")).to_have_count(0)   # not the admin: no gloves switch
        assert not errs, errs; await pg.close()
    # 10. Test mode: no club section
    pg, errs = await page(b, width, "window.CONFIG={}")
    await pg.add_init_script("localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(600)
    await pg.click("#open"); await expect(pg.locator("#ed")).to_be_visible()
    await expect(pg.locator("#club")).to_have_text(""); await expect(pg.locator("#club .club")).to_have_count(0)
    assert not errs, errs; await pg.close()
    print(name, "club ratings ok")

TOKEN_RP = TOKEN_SC.replace("scope:'user-read-currently-playing user-read-recently-played user-top-read'", "scope:'user-read-recently-played'")
T0 = 1765368000000   # 2026-12-10 12:00 UTC, the page clock's start
LP_ROWS = [drow(1, "2026-12-07", "Alpha", "Artist X", aid="ALPHA", status="planned"),
           drow(2, "2026-12-14", "Beta", "Beta Band", "musicbrainz", status="planned"),
           drow(3, "2026-12-21", "Gamma", "Nobody", "manual", status="planned"),
           drow(4, "2027-01-04", "Done", "Artist D", aid="DONE", status="listened")]
for _r in LP_ROWS: _r["score"] = None if _r["status"] == "planned" else 7

def lp_world(fk, plays):
    fk.albums["ALPHA"] = [f"Alpha {i}" for i in range(12)]
    fk.albums["BETA"] = [f"Bee {i}" for i in range(5)]
    fk.albums["DONE"] = ["d1", "d2"]
    fk.search["beta"] = [{"id": "BETA", "name": "Beta (Deluxe Edition)", "artists": [{"name": "The Beta Band"}]}]
    fk.plays = [(T0 - 60000 * (i + 1) * 10 + k, f"ALPHA-{n}", "ALPHA") for k, (i, n) in enumerate(plays)]

async def progress(b, name, width):
    cfg = "window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}"
    seed = "if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);localStorage.setItem('lang','en');localStorage.setItem('look','C')}" % json.dumps(json.dumps(LP_ROWS))
    URL = "http://127.0.0.1:8765/"
    lps = lambda pg: pg.locator("#hero .lp:not(:empty)")
    async def poll(pg, reset=True):
        n = len(pg.fk.rp_q)
        if reset: await pg.evaluate("lpLast=0")
        await pg.evaluate("lpPoll()")
        for _ in range(40):
            if len(pg.fk.rp_q) > n or not reset: break
            await pg.wait_for_timeout(100)
        await pg.wait_for_timeout(500)
    # 1. No recently-played scope: nothing on the cards, no requests; the editor offers to connect
    pg, errs = await page(b, width, cfg); lp_world(pg.fk, [(0, 0), (1, 1)])
    await pg.add_init_script(seed + TOKEN)
    await pg.goto(URL); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#hero .alb").first).to_be_visible(); await expect(lps(pg)).to_have_count(0)
    assert not pg.fk.rp_q, "polled without scope"
    await pg.click("#open"); await expect(pg.locator("#ed .lpc")).to_have_text("Connect Spotify to track listening")
    await pg.screenshot(path=f"{OUT}/{name}-lp-1-noscope.png")
    await pg.click("#ed .lpc"); await pg.wait_for_url("**accounts.spotify.com/authorize**")
    assert not errs, errs; await pg.close()

    # 2. Scope present: 3 of 12 tracks of Alpha (one twice) and 1 of Beta (found by search, MusicBrainz source)
    pg, errs = await page(b, width, cfg); fk = pg.fk; lp_world(fk, [(0, 0), (1, 1), (2, 2), (3, 1)])
    fk.plays.append((T0 - 5000, "BETA-0", "BETA")); fk.plays.append((T0 - 4000, "OTHER-1", "OTHER"))
    await pg.add_init_script(seed + TOKEN_RP)
    await pg.goto(URL); await pg.wait_for_timeout(1500)
    await expect(lps(pg)).to_have_count(1); await expect(lps(pg)).to_contain_text("Played 3 of 12 tracks")
    await expect(pg.locator("#hero .lpm")).to_have_count(0)
    assert len(fk.rp_q) == 1 and "after" not in fk.rp_q[0] and fk.rp_q[0]["limit"] == ["50"], fk.rp_q
    st = json.loads(await pg.evaluate("localStorage.getItem('lp')"))
    assert st["v"] == 1 and st["after"] == T0 - 4000 and sorted(st["albums"]["ALPHA"]) == ["ALPHA-0", "ALPHA-1", "ALPHA-2"] and st["albums"]["BETA"] == ["BETA-0"], st
    assert fk.search_q == ['album:"Beta" artist:"Beta Band"', 'album:"Gamma" artist:"Nobody"'], fk.search_q   # resolved once by the playlists resolver
    await expect(pg.locator("#hero .lpb")).to_have_attribute("aria-valuenow", "3")
    await pg.screenshot(path=f"{OUT}/{name}-lp-2-hero.png")
    await pg.evaluate("location.hash='#/u/you'"); await pg.wait_for_timeout(500)
    await expect(pg.locator("[data-sec=secPlanned] .lp:not(:empty)")).to_have_text("Played 1 of 5 tracks")
    await expect(pg.locator("[data-sec=secWeek] .lp")).to_have_text("Played 3 of 12 tracks")
    await expect(pg.locator("[data-sec=secPlanned] .pi")).to_have_count(2)   # Gamma (no Spotify match) has an empty slot
    await expect(pg.locator("[data-sec=secPlanned] .lp:empty")).to_have_count(1)
    await pg.locator("[data-sec=secWeek]").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-lp-3-profile.png")
    # editor: progress above the status switch
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click("#open"); await expect(pg.locator("#ed .lped")).to_have_text("Played 3 of 12 tracks")
    await expect(pg.locator("#ed .lpm")).to_have_count(0)
    await pg.locator("#ed .lped").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-lp-4-editor.png")
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)

    # 3. Second poll: only newer plays are asked for (after=), no double counting
    mark = len(fk.rp_q)
    await pg.evaluate("lpPoll()"); await pg.wait_for_timeout(400)
    assert len(fk.rp_q) == mark, "polled again inside 3 minutes"
    fk.plays += [(T0 + 1000, "ALPHA-0", "ALPHA"), (T0 + 2000, "ALPHA-3", "ALPHA"), (T0 + 3000, "ALPHA-4", "ALPHA"), (T0 + 4000, "ALPHA-3", "ALPHA")]
    await poll(pg); assert fk.rp_q[-1]["after"] == [str(T0 - 4000)], fk.rp_q[-1]
    await expect(lps(pg)).to_contain_text("Played 5 of 12 tracks")
    # a track of the same album under another album id counts through the track id list
    fk.plays.append((T0 + 5000, "ALPHA-5", "OTHER-EDITION"))
    await poll(pg); await expect(lps(pg)).to_contain_text("Played 6 of 12 tracks")
    await poll(pg); await expect(lps(pg)).to_contain_text("Played 6 of 12 tracks")   # nothing new: unchanged
    # 4. 80 percent: 10 of 12 offers Mark as listened?
    fk.plays += [(T0 + 6000 + i, f"ALPHA-{i}", "ALPHA") for i in range(6, 10)]
    await poll(pg); await expect(lps(pg)).to_contain_text("Played 10 of 12 tracks")
    await expect(pg.locator("#hero .lpm")).to_have_text("Mark as listened?")
    await pg.screenshot(path=f"{OUT}/{name}-lp-5-mark.png")
    await pg.evaluate("location.hash='#/u/you'"); await pg.wait_for_timeout(500)
    await expect(pg.locator("[data-sec=secWeek] .lpm")).to_have_count(1); await expect(pg.locator("[data-sec=secPlanned] .lpm")).to_have_count(0)
    await pg.locator("[data-sec=secWeek]").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-lp-6-profile-mark.png")
    await pg.click("[data-sec=secWeek] .lpm")
    await expect(pg.locator("#ed #status [aria-pressed=true]")).to_have_attribute("data-s", "listened")
    await expect(pg.locator("#ed #card h3")).to_have_text("Alpha")
    assert json.loads(await pg.evaluate("localStorage.getItem('demo')"))[0]["status"] == "planned", "saved by itself"
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # in the editor the button only switches the status
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click("#open"); await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "planned")
    await expect(pg.locator("#ed .lped .lpm")).to_have_text("Mark as listened?")
    await pg.locator("#ed .lped").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-lp-7-editor-mark.png")
    await pg.click("#ed .lped .lpm")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "listened"); await expect(pg.locator("#ed .lped .lpm")).to_have_count(0)
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # 5. Icelandic, and the stored progress survives a reload
    await pg.evaluate("localStorage.setItem('lang','is')"); await pg.reload(); await pg.wait_for_timeout(1200)
    await expect(lps(pg)).to_contain_text("Spilað 10 af 12 lögum"); await expect(pg.locator("#hero .lpm")).to_have_text("Merkja sem hlustað?")
    await pg.click("#open"); await expect(pg.locator("#ed .lped")).to_contain_text("Spilað 10 af 12 lögum")
    await pg.screenshot(path=f"{OUT}/{name}-lp-8-is.png"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    # 6. Alpha becomes Listened: its progress is dropped on the next poll
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.demo);d[0].status='listened';localStorage.demo=JSON.stringify(d)})()"); await pg.evaluate("load()")
    await expect(pg.locator("#hero .lp")).to_have_count(0)
    await poll(pg); assert "ALPHA" not in json.loads(await pg.evaluate("localStorage.getItem('lp')"))["albums"]
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "overflow"
    assert not errs, errs; await pg.close()

    # 7. 403 from recently-played: stops quietly, no more requests
    pg, errs = await page(b, width, cfg); fk = pg.fk; lp_world(fk, [(0, 0)]); fk.rp_status = 403
    await pg.add_init_script(seed + TOKEN_RP)
    await pg.goto(URL); await pg.wait_for_timeout(1200)
    assert len(fk.rp_q) == 1, fk.rp_q
    await pg.evaluate("lpLast=0"); await pg.evaluate("lpPoll()"); await pg.wait_for_timeout(400)
    assert len(fk.rp_q) == 1, "kept polling after 403"; await expect(lps(pg)).to_have_count(0)
    assert not errs, errs; await pg.close()

    # 7b. Trimmed album (tracks removed in the editor): counts only kept tracks, out of the kept total
    pg, errs = await page(b, width, cfg); fk = pg.fk; lp_world(fk, [(i, i) for i in range(6)])
    await pg.add_init_script(seed + TOKEN_RP)
    await pg.goto(URL); await pg.wait_for_timeout(1500)
    await expect(lps(pg)).to_contain_text("Played 6 of 12 tracks")
    await pg.evaluate("(()=>{const d=JSON.parse(localStorage.demo);Object.assign(d[0].album,{tracks:['Alpha 0','Alpha 1','Alpha 8','Alpha 9'],trimmed:true});localStorage.demo=JSON.stringify(d)})()")
    await pg.evaluate("load()")   # as after saving: hidden until the recount, which runs within 15 s of the last poll
    await expect(lps(pg)).to_have_count(0)
    await expect(lps(pg)).to_contain_text("Played 2 of 4 tracks", timeout=20000)
    assert sorted(json.loads(await pg.evaluate("localStorage.getItem('lp')"))["albums"]["ALPHA"]) == ["ALPHA-0", "ALPHA-1"]
    fk.plays.append((T0 + 1000, "ALPHA-5", "ALPHA")); fk.plays.append((T0 + 2000, "ALPHA-8", "ALPHA"))   # a removed track doesn't count
    await poll(pg); await expect(lps(pg)).to_contain_text("Played 3 of 4 tracks")
    assert not errs, errs; await pg.close()

    # 8. Other members' planned albums show nothing (signed in as u1; Anna's planned album is this week too)
    sb = seeded(MORE, "[]").replace("reviews:[", "reviews:[{id:99,user_id:'u2',week:'2026-12-07',status:'planned',score:null,first_listen:null,album:{name:'Anna Plan',artist:'AP',year:'2020',cover:'',source:'spotify',id:'ALPHA',tracks:[]},thoughts:'',fav_tracks:[],least_tracks:[]},", 1)
    pg, errs = await page(b, width, SBCFG, sb); fk = pg.fk; lp_world(fk, [(0, 0), (1, 1), (2, 2)])
    fk.albums["P1"] = ["p1", "p2", "p3", "p4"]; fk.plays.append((T0 - 1000, "P1-0", "P1")); fk.plays.append((T0 - 900, "P1-1", "P1"))
    await pg.add_init_script(TOKEN_RP + "localStorage.setItem('lang','en')")
    await pg.goto(URL); await pg.wait_for_timeout(1500)
    assert len(fk.rp_q) == 1, fk.rp_q
    await expect(pg.locator("#hero .lp")).to_have_count(0)   # Helgi has nothing planned this week; Anna's row is not his
    st = json.loads(await pg.evaluate("localStorage.getItem('lp')")); assert list(st["albums"]) == ["P1"], st   # only my own planned album is tracked
    await pg.evaluate("location.hash='#/u/helgi'"); await pg.wait_for_timeout(500)
    await expect(pg.locator("[data-sec=secPlanned] .lp")).to_have_text("Played 2 of 4 tracks")
    await pg.evaluate("location.hash='#/u/anna'"); await pg.wait_for_timeout(500)
    await expect(pg.locator("[data-sec=secWeek] .pi")).to_have_count(2); await expect(pg.locator("[data-sec=secWeek] .lp")).to_have_count(0)
    await pg.evaluate("viewing='u2';location.hash='#/'"); await pg.wait_for_timeout(500)
    await expect(pg.locator("#hero .alb.planned")).to_contain_text("Anna Plan"); await expect(pg.locator("#hero .lp")).to_have_count(0)
    assert not errs, errs; await pg.close()

    # 9. Looks A, D light, D dark, E: hero, profile and editor with the Mark button
    for look, mode in (("C", None), ("D", "light"), ("D", "dark"), ("E", None)):
        pg, errs = await page(b, width, cfg); fk = pg.fk; lp_world(fk, [(i, i) for i in range(10)])
        await pg.add_init_script(seed + TOKEN_RP + f"localStorage.setItem('look','{look}');" + (f"localStorage.setItem('lookDMode','{mode}');" if mode else ""))
        await pg.goto(URL); await pg.wait_for_timeout(1400)
        await expect(pg.locator("#hero .lpm")).to_have_text("Mark as listened?")
        await pg.screenshot(path=f"{OUT}/{name}-lp-look{look}{mode or ''}-hero.png")
        await pg.evaluate("location.hash='#/u/you'"); await pg.wait_for_timeout(500)
        await pg.locator("[data-sec=secWeek]").scroll_into_view_if_needed(); await pg.screenshot(path=f"{OUT}/{name}-lp-look{look}{mode or ''}-profile.png")
        await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
        await pg.click("#open"); await pg.locator("#ed .lped").scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
        await pg.screenshot(path=f"{OUT}/{name}-lp-look{look}{mode or ''}-editor.png")
        assert await pg.evaluate("document.documentElement.scrollWidth") <= width, f"overflow {look}"
        assert not errs, errs; await pg.close()
    print(name, "progress ok")

async def weeks_home(b, name, width):
    """Home page: Up next tiles, Plan further, Earlier rows grouped by month, weeks beyond 56."""
    cv = SVG.format("teal")
    def rv(i, wk, nm, score=8, status="listened"):
        a = {"name": nm, "artist": "Artist " + nm, "year": "2001", "cover": cv, "tracks": [], "source": "manual"}
        return {"id": i, "user_id": "u1", "week": wk, "status": status, "score": score, "first_listen": None, "album": a, "thoughts": "", "replay": None, "fav_tracks": [], "least_tracks": []}
    rows = [rv(1, "2026-12-07", "Alpha"), rv(2, "2026-12-14", "Beta One", status="planned", score=None), rv(3, "2026-12-14", "Beta Two", status="planned", score=None),
            rv(4, "2027-01-04", "Zeta"), rv(5, "2028-03-06", "Far Away")]
    sb = FAKE_SB.replace("session=null,nid=1", "session={user:{id:'u1',email:'h@example.com'}},nid=1").replace("reviews:[],", "reviews:" + json.dumps(rows) + ",")
    async def start(clock=None, lang="en"):
        pg, errs = await page(b, width, SBCFG, sb)
        await pg.add_init_script(f"localStorage.setItem('lang','{lang}');localStorage.setItem('look','D')")
        if clock: await pg.clock.set_system_time(clock)
        await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1000)
        return pg, errs
    # 1. Today is in week 1: Up next = weeks 2-5, two tiles for the two-album week, empty tiles for the rest
    pg, errs = await start()
    await expect(pg.locator(".ugrid .ut")).to_have_count(52 + 1)                        # weeks 2-53 in one row; week 2 has two albums
    await expect(pg.locator(".utile[data-w='2026-12-14']")).to_have_count(2)
    labels = (await pg.locator(".ugrid .uwk").all_inner_texts())[:5]; assert labels == ["Wk 2", "Wk 2", "Wk 3", "Wk 4", "Wk 5"], labels
    assert await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "page scrolls sideways"
    g = await pg.evaluate("(()=>{const u=document.querySelector('#weeks .ugrid');return[u.scrollWidth>u.clientWidth,getComputedStyle(u).overflowX,u.getBoundingClientRect().height]})()")
    assert g[0] and g[1] == "auto" and g[2] < 220, g                                  # one sideways row, not a tall grid
    await expect(pg.locator(".utile[data-w='2026-12-14'] .pill.pl")).to_have_count(2)
    await expect(pg.locator("#erH")).to_have_count(0)                                    # nothing earlier yet
    await pg.screenshot(path=f"{OUT}/{name}-weeks-upnext.png", full_page=True)
    await pg.click(".utile[data-id='3']"); await expect(pg.locator("#hero .apage")).to_be_visible(); await pg.click("#aedit"); await expect(pg.locator("#ed")).to_be_visible()
    await expect(pg.locator("#ed [name=thoughts], #ed #card, #ed #fetch").first).to_be_attached()
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click(".utile.empty[data-w='2026-12-21']"); await expect(pg.locator("#ed")).to_be_visible(); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#planMore")).to_have_count(0)
    if width > 600:                                                                     # PC: arrows page the row
        await expect(pg.locator("#weeks .uprev")).to_be_disabled()
        await pg.click("#weeks .unext"); await pg.wait_for_timeout(700)
        assert await pg.evaluate("document.querySelector('#weeks .ugrid').scrollLeft") > 100
        await expect(pg.locator("#weeks .uprev")).to_be_enabled()
    assert not errs, errs; await pg.close()
    # 2. Three weeks later (week 9, Wed 3 Feb 2027): Earlier lists weeks 8..1 newest first under month headings
    pg, errs = await start("2027-02-03T12:00:00")
    ws = await pg.locator(".prow").evaluate_all("els => els.map(e => e.dataset.w)")
    assert ws[0] == "2027-01-25" and ws[-1] == "2026-12-07" and len(ws) == 9, ws          # 8 weeks, 2026-12-14 has two albums
    assert ws == sorted(ws, reverse=True), ws
    heads = await pg.locator(".mh").all_inner_texts(); assert heads == ["January 2027", "December 2026"], heads
    chips = await pg.locator(".mchip").all_inner_texts(); assert chips == ["Jan", "Dec ’26"], chips
    await expect(pg.locator(".prow.none")).to_have_count(5)                              # 4 Jan weeks minus Zeta, plus 12-21 and 12-28
    await expect(pg.locator(".prow.none").first).to_contain_text("Wk 8 · Nothing picked yet")
    await expect(pg.locator(".prow[data-id='1'] .stars")).to_have_count(1); await expect(pg.locator(".prow[data-id='1'] .uwk")).to_have_text("Wk 1")
    await expect(pg.locator(".prow[data-id='2'] .stars")).to_have_count(0)               # planned: no score
    assert await pg.evaluate("[...document.querySelectorAll('.prow img')].every(i=>i.loading==='lazy')")
    assert await pg.evaluate("document.documentElement.scrollWidth") <= width, "overflow"
    await pg.screenshot(path=f"{OUT}/{name}-weeks-earlier.png", full_page=True)
    await pg.click(".mchip >> nth=1"); await pg.wait_for_timeout(900)
    top = await pg.evaluate("[document.getElementById('mo-2026-12').getBoundingClientRect().top, scrollY, document.documentElement.scrollHeight - innerHeight]")
    assert top[1] > 0 and (top[0] < 40 or top[1] >= top[2] - 2), ("chip did not scroll to the month", top)   # at the top, or the page ends first
    await pg.click(".prow[data-id='1']"); await expect(pg.locator("#hero .apage")).to_be_visible(); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.click(".prow.none[data-w='2026-12-21']"); await expect(pg.locator("#ed #fetch, #ed #link").first).to_be_attached()   # empty past week: editor to add an album
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    assert not errs, errs; await pg.close()
    # 3. Weeks go on past 56: a review in week 66 (6 Mar 2028), today in week 67
    pg, errs = await start("2028-03-15T12:00:00", lang="is")
    assert await pg.evaluate("[thisWeek().n, wk('2028-03-06').n, weekAt(100).date]") == [67, 66, "2028-10-30"]
    await expect(pg.locator(".prow[data-id='5'] .uwk")).to_have_text("Vika 66")
    await expect(pg.locator(".mh").first).to_have_text("mars 2028")
    await pg.click(".prow[data-id='5']"); await expect(pg.locator("#hero .apage")).to_contain_text("Far Away"); await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(300)
    await pg.evaluate("openWeek(wk('2028-03-06'))"); await expect(pg.locator("#wk")).to_have_value("2028-03-06")
    assert not errs, errs; await pg.close()
    print(name, "weeks ok")

# Desktop app (desktop/, Tauri): records each invoke; spotify_login answers like the loopback redirect would
FAKE_TAURI = """window.__inv=[];window.__TAURI__={core:{invoke(cmd,args,opts){
 window.__inv.push([cmd,args instanceof Uint8Array?{png:args[0]===0x89&&args[1]===0x50&&args[2]===0x4e,size:args.length,name:opts&&opts.headers&&opts.headers['x-name']}:args]);
 if(cmd==='spotify_login'&&window.__spErr) return Promise.reject(window.__spErr);
 if(cmd==='spotify_login') return new Promise(ok=>setTimeout(()=>ok('code=c1&state='+new URL(args.url).searchParams.get('state')),300));
 if(cmd==='save_image') return Promise.resolve(true);
 return Promise.resolve(null)}},event:{listen(){return Promise.resolve(()=>{})}}};"""
INV = "c => window.__inv.filter(x => x[0] === c).map(x => x[1])"

async def desktop(b, name, width):
    # 1. Test mode: desktop flag, title bar follows the look, share card goes to the save dialog, Copy picture
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}")
    await pg.context.grant_permissions(["clipboard-read", "clipboard-write"], origin="http://127.0.0.1:8765")
    await pg.add_init_script(FAKE_TAURI + "if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);localStorage.setItem('lang','en');localStorage.setItem('look','D')}" % json.dumps(json.dumps(OLD)))
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    assert await pg.evaluate("DESKTOP && document.documentElement.classList.contains('desktop')")
    cols = await pg.evaluate(INV, "set_title_color"); meta = await pg.evaluate("document.querySelector('meta[name=theme-color]').content")
    assert cols and cols[-1] == {"color": meta}, (cols, meta)
    await pg.click(".looks [data-look=E]"); await pg.wait_for_timeout(300)
    assert (await pg.evaluate(INV, "set_title_color"))[-1] == {"color": "#0d0d0d"}
    await pg.click(".looks [data-look=D]")
    assert (await pg.evaluate(INV, "overlay_lang"))[-1] == {"lang": "en"}  # the overlay follows the site's language
    await pg.evaluate("location.hash='#/'"); await pg.wait_for_timeout(200); await pg.click("#hero .cov >> nth=0"); await pg.click("#aedit"); await pg.wait_for_timeout(1200)
    await pg.click("#ed #share"); await expect(pg.locator("#ed .msg:not(#smsg)")).to_have_text("Picture saved.")
    sv = await pg.evaluate(INV, "save_image")
    assert len(sv) == 1 and sv[0]["png"] and sv[0]["size"] > 1000 and sv[0]["name"].startswith("album-club-") and sv[0]["name"].endswith(".png"), sv
    await pg.click("#ed #copypic"); await expect(pg.locator("#ed .msg:not(#smsg)")).to_have_text("Picture copied. Paste it anywhere.")
    typ = await pg.evaluate("navigator.clipboard.read().then(i=>i[0].types)")
    assert "image/png" in typ, typ
    # new-tab links go to the system browser
    await pg.evaluate("""() => { const a = document.createElement('a'); a.href = 'https://open.spotify.com/album/x'; a.target = '_blank'; a.id = 'xl'; a.textContent = 'x'; document.querySelector('#ed').append(a) }""")
    await pg.click("#xl"); assert await pg.evaluate(INV, "open_external") == [{"url": "https://open.spotify.com/album/x"}]
    assert len(pg.context.pages) == 1
    # a failed login says why, in the pop-up at the bottom; a click hides it
    await pg.evaluate("window.__spErr='timeout'; spotifyLogin(null)")
    await expect(pg.locator("#dnote")).to_have_text("Spotify didn't send the login back to the app. Try again, and finish it in the browser tab that opens.")
    assert await pg.evaluate("document.querySelector('#dnote').matches(':popover-open')")
    await pg.click("#dnote"); await expect(pg.locator("#dnote")).to_be_hidden()
    await pg.screenshot(path=f"{OUT}/{name}-desktop-album.png")
    # overlay options on the settings page: args sent to the shell, Show/Hide buttons, remembered per device
    assert (await pg.evaluate(INV, "overlay_settings"))[-1] == {"auto": 0, "hotkey": True}   # sent at start
    await pg.evaluate("location.hash='#/settings'"); await expect(pg.locator("#ovc")).to_be_visible(); await expect(pg.locator("#ovold")).to_be_hidden()
    await expect(pg.locator("#ovsec")).to_be_disabled()
    await pg.click("#ovauto"); await expect(pg.locator("#ovsec")).to_be_enabled()
    assert (await pg.evaluate(INV, "overlay_settings"))[-1] == {"auto": 10, "hotkey": True}
    await pg.select_option("#ovsec", "30"); assert (await pg.evaluate(INV, "overlay_settings"))[-1] == {"auto": 30, "hotkey": True}
    await pg.click("#ovkey"); assert (await pg.evaluate(INV, "overlay_settings"))[-1] == {"auto": 30, "hotkey": False}
    assert json.loads(await pg.evaluate("localStorage.getItem('ovSet')")) == {"auto": 30, "hotkey": False}
    await pg.click("#ovshow"); assert (await pg.evaluate(INV, "overlay_show"))[-1] == {"show": True}
    await pg.click("#ovhide"); assert (await pg.evaluate(INV, "overlay_show"))[-1] == {"show": False}
    await pg.screenshot(path=f"{OUT}/{name}-settings-desktop.png")
    if width < 721:
        await pg.evaluate("setMenu(true)"); await pg.screenshot(path=f"{OUT}/{name}-settings-menu.png"); await pg.evaluate("setMenu(false)")
    await pg.reload(); await pg.wait_for_timeout(800); await expect(pg.locator("#ovauto")).to_have_attribute("aria-checked", "true"); await expect(pg.locator("#ovkey")).to_have_attribute("aria-checked", "false")
    assert (await pg.evaluate(INV, "overlay_settings"))[-1] == {"auto": 30, "hotkey": False}   # resent after a restart
    # an older app without the commands: only the update note
    await pg.evaluate("window.__TAURI__.core.invoke = c => /^overlay_(settings|show)$/.test(c) ? Promise.reject('not allowed') : Promise.resolve(null)")
    await pg.evaluate("render()"); await expect(pg.locator("#ovold")).to_be_visible(); await expect(pg.locator("#ovc")).to_be_hidden()
    await expect(pg.locator("#ovold")).to_have_text("Update the desktop app to use the overlay.")
    assert not errs, errs; await pg.close()

    # 2. Signed in: Connect Spotify runs in the system browser; the page stays, swaps the code at the loopback address, then shows stats
    pg, errs = await page(b, width, SBCFG, seeded(MORE, NP_ROWS))
    posted = []
    async def tok(r):
        if r.request.method == "OPTIONS": return await r.fulfill(status=204, headers=CORS, body="")
        posted.append(r.request.post_data or "")
        await r.fulfill(json={"access_token": "new", "refresh_token": "r2", "expires_in": 3600, "scope": "user-read-currently-playing user-read-recently-played user-top-read"}, headers=CORS)
    await pg.route("https://accounts.spotify.com/api/token", tok)
    await pg.add_init_script(FAKE_TAURI + TOKEN + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/#/stats"); await pg.wait_for_timeout(1200)
    await pg.click("#spc")
    await expect(pg.locator("#dnote")).to_have_text("Finish connecting Spotify in your browser, then come back here.")
    await expect(pg.locator("#spc")).to_have_count(0, timeout=5000)
    login = await pg.evaluate(INV, "spotify_login")
    assert len(login) == 1 and "redirect_uri=http%3A%2F%2F127.0.0.1%3A43117%2Fspotify" in login[0]["url"], login
    assert posted and "code=c1" in posted[0] and "redirect_uri=http%3A%2F%2F127.0.0.1%3A43117%2Fspotify" in posted[0], posted
    assert pg.url.startswith("http://127.0.0.1:8765/") and await pg.evaluate("JSON.parse(localStorage.getItem('sp_tok')).access") == "new"
    assert await pg.evaluate("localStorage.getItem('sp_pkce')") is None
    await expect(pg.locator("#dnote")).to_be_hidden()
    assert not errs, errs; await pg.close()
    print(name, "desktop ok")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w in (("pc", 1100), ("phone", 390)):
            if run("test"): await test_mode(b, name, w)
        for name, w in (("pc", 1100), ("phone", 390)):
            if run("signed"): await signed_in(b, name, w)
            if run("join"): await joining(b, name, w)
            if run("spotify"): await spotify_feature(b, name, w)
            if run("playlists"): await playlists(b, name, w)
            if run("club"): await club_ratings(b, name, w)
            if run("progress"): await progress(b, name, w)
            if run("weeks"): await weeks_home(b, name, w)
            if run("desktop"): await desktop(b, name, w)
        if run("header"): await header_tests(b)
        await b.close()
    srv.shutdown()
    print("screenshots:", OUT)

asyncio.run(main())
