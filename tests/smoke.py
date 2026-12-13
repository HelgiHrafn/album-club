"""Smoke test with a fake Spotify. Run: python tests/smoke.py [screenshot-dir]
1. Test mode (no Supabase) at PC and phone sizes: editing, stars, tracks, planned, several albums, themes, Icelandic, looks.
2. Signed-in path against a fake Supabase client: in-page sign-in, add, save."""
import base64, asyncio, pathlib, tempfile, json, sys, http.server, threading, functools
from playwright.async_api import async_playwright, expect

ROOT = str(pathlib.Path(__file__).resolve().parent.parent)
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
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

FAKE_SB = """window.supabase={createClient(){
 const db={members:[{user_id:'u1',name:'Helgi'}],reviews:[],themes:[]};let session=null,nid=1;
 const from=tbl=>{let op='select',val=null;const f=[];const api={
  select(){return api},order(){return api},eq(k,v){f.push([k,v]);return api},
  insert(p){op='insert';val=p;return api},update(p){op='update';val=p;return api},delete(){op='delete';return api},upsert(p){op='upsert';val=p;return api},
  then(ok,bad){const m=r=>f.every(([k,v])=>r[k]===v);let out={data:null,error:null};
   if(op!=='select'&&!session) out.error={message:'permission denied'};
   else if(op==='select') out.data=JSON.parse(JSON.stringify(db[tbl]));
   else if(op==='insert') db[tbl].push({...val,id:nid++});
   else if(op==='update') db[tbl].filter(m).forEach(r=>Object.assign(r,val));
   else if(op==='delete') db[tbl]=db[tbl].filter(r=>!m(r));
   else if(op==='upsert'){const i=db[tbl].findIndex(r=>r.week===val.week);i>=0?Object.assign(db[tbl][i],val):db[tbl].push(val)}
   return Promise.resolve(out).then(ok,bad)}};return api};
 return{from,auth:{getSession:async()=>({data:{session}}),
  signInWithPassword:async({email,password})=>password==='pw'?(session={user:{id:'u1',email}},{error:null}):{error:{message:'Invalid login credentials'}},
  signOut:async()=>{session=null}}}}};"""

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

async def page(b, width, config, sb_js=""):
    pg = await b.new_page(viewport={"width": width, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
    await pg.clock.install(time="2026-12-10T12:00:00"); await pg.clock.resume()   # starts at this date, then runs normally (timers need it)
    await pg.route("**/config.js", lambda r: r.fulfill(body=config, content_type="text/javascript"))
    await pg.route("**/*supabase*", lambda r: r.fulfill(body=sb_js, content_type="text/javascript"))
    await pg.route("https://api.spotify.com/**", lambda r: r.fulfill(json=FAKE))
    calls = {"rg": 0}
    def rg(r):
        calls["rg"] += 1
        return r.fulfill(status=503, body="busy") if calls["rg"] == 1 else r.fulfill(json=GROUPS, headers={"access-control-allow-origin": "*"})
    await pg.route("https://musicbrainz.org/ws/2/release-group*", rg)
    await pg.route("https://musicbrainz.org/ws/2/release?*", lambda r: r.fulfill(json=RELEASE, headers={"access-control-allow-origin": "*"}))
    await pg.route("https://coverartarchive.org/**", lambda r: r.fulfill(body=PNG, content_type="image/png") if "aaaaaaaa" in r.request.url else r.fulfill(status=404, body=""))
    pg.mb_calls = calls
    return pg, errs

async def test_mode(b, name, width):
    pg, errs = await page(b, width, "window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}")
    await pg.add_init_script("if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);%slocalStorage.setItem('lang','en');localStorage.setItem('look','A')}" % (json.dumps(json.dumps(OLD)), TOKEN))
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1500)
    await expect(pg.locator("#yearh")).to_have_count(0)
    await pg.screenshot(path=f"{OUT}/{name}-1-home.png")

    # Existing review: old fields carried over, then rate, pick tracks, save
    await pg.click("#open")
    await expect(pg.locator("[name=thoughts]")).to_have_value("Sounds big\n\nSample verdict")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "listened")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_count(0)
    await pg.click("#first [data-v=true]")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_attribute("data-v", "true")
    await pg.click("#first [data-v=true]")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_count(0)
    await pg.click("#first [data-v=true]")
    await pg.locator("#rater .stars").focus()
    await pg.keyboard.press("ArrowLeft")
    await expect(pg.locator("#rater .stars")).to_have_attribute("aria-valuetext", "3½")
    await pg.click(".tg.fav[data-i='1']"); await pg.click(".tg.least[data-i='2']"); await pg.click("#replay [data-v=Yes]")
    await pg.screenshot(path=f"{OUT}/{name}-2-editor.png")
    await pg.fill("[name=thoughts]", "\n".join(f"line {i}" for i in range(30)))  # long review folds
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero .stars")).to_have_attribute("style", "--v:70%")
    await expect(pg.locator("#hero .fold.long")).to_have_count(1)
    await pg.click("#hero .more")
    await expect(pg.locator("#hero .fold.open")).to_have_count(1)
    await expect(pg.locator("#hero .more")).to_have_text("Show less")
    await pg.click("#hero .cov")
    await expect(pg.locator("#dlg #first [aria-pressed=true]")).to_have_attribute("data-v", "true")
    await pg.click("#dlg .xclose")

    # Second album in the same week, marked planned
    await pg.click("#open"); await pg.click("#another")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    await expect(pg.locator("#status [aria-pressed=true]")).to_have_attribute("data-s", "planned")  # new albums start planned
    await expect(pg.locator("#lsec")).to_be_hidden()
    await pg.click("#status [data-s=listened]")
    await pg.click("#first [data-v=false]")
    await expect(pg.locator("#first [aria-pressed=true]")).to_have_attribute("data-v", "false")
    for i in ("0", "3", "5"): await pg.click(f".tg.fav[data-i='{i}']")
    await pg.click(".tg.fav[data-i='6']")
    await expect(pg.locator(".tg.fav.on")).to_have_count(4)   # no limit on picks
    await pg.click("#status [data-s=planned]")
    await expect(pg.locator("#lsec")).to_be_hidden()
    await pg.fill("[name=picked_by]", "Anna"); await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-w='2026-12-07'].two .mini")).to_have_count(2)
    await expect(pg.locator("#hero .alb")).to_have_count(2)
    await expect(pg.locator("#hero .alb.planned .pill")).to_have_text("Planned")
    await pg.screenshot(path=f"{OUT}/{name}-3-two.png")

    # Dialogs close with the corner X and by clicking outside
    await pg.click("[data-w='2027-03-15']")
    await expect(pg.locator("dialog[open]")).to_have_count(1)
    await pg.click("#dlg .xclose")
    await expect(pg.locator("dialog[open]")).to_have_count(0)
    await pg.click("[data-w='2027-03-15']")
    await pg.mouse.click(4, 400)
    await expect(pg.locator("dialog[open]")).to_have_count(0)
    await pg.click("[data-w='2027-03-15']")
    await pg.click("#dlg [name=picked_by]")   # a click inside must not close it
    await expect(pg.locator("dialog[open]")).to_have_count(1)
    await pg.click("#dlg .xclose")

    # Week view, theme edit from the dialog header
    await pg.click("[data-w='2026-12-07']")
    await expect(pg.locator(".arow")).to_have_count(2)
    await pg.click("#dth .pen"); await pg.fill("#dth input", "Chrome core"); await pg.press("#dth input", "Enter")
    await expect(pg.locator("#hth .tt")).to_have_text("Chrome core")
    await pg.click("#dlg .x")

    # Album sources: MusicBrainz search (first call 503 -> retried), then manual entry
    await pg.click("[data-w='2027-03-22']")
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
    await pg.click("#status [data-s=listened]"); await pg.click(".tg.fav[data-i='1']")
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await pg.click("[data-w='2027-03-22']")
    await expect(pg.locator("#dlg .acard a")).to_have_attribute("href", "https://musicbrainz.org/release-group/aaaaaaaa-0000-0000-0000-000000000001")
    await pg.click("#dlg .xclose")
    # second pick has no cover art: stored cover is empty, placeholder shown
    await pg.click("[data-w='2027-03-29']")
    await pg.click("#srcseg [data-p=search]"); await pg.fill("#sq", "Covers"); await pg.click("#sgo")
    await expect(pg.locator("#sres .arow")).to_have_count(2, timeout=15000)
    await pg.locator("#sres .arow").nth(1).click()
    await expect(pg.locator("#card h3")).to_have_text("Covers Missing", timeout=15000)
    assert await pg.evaluate("document.querySelector('#card .cov img').src.startsWith('data:image/svg')")
    await pg.click("#dlg .xclose")
    # manual
    await pg.click("[data-w='2027-04-05']")
    assert await pg.evaluate("localStorage.getItem('albumSource')") == '"search"'   # last used pane is remembered
    await expect(pg.locator("#srcseg [aria-pressed=true]")).to_have_attribute("data-p", "search")
    await pg.click("#srcseg [data-p=manual]")
    await pg.click("#m-use"); await expect(pg.locator("#dlg .msg")).to_have_text("Title and artist are required.")
    await pg.fill("#m-name", "Home Tape"); await pg.fill("#m-artist", "Local Band")
    await pg.fill("#m-url", "javascript:alert(1)"); await pg.click("#m-use")
    await expect(pg.locator("#dlg .msg")).to_contain_text("must start with http")
    await expect(pg.locator("#card h3")).to_have_count(0)
    await pg.fill("#m-url", "https://www.bandcamp.com/localband"); await pg.fill("#m-cover", "data:image/png;base64,AAAA"); await pg.click("#m-use")
    await expect(pg.locator("#dlg .msg")).to_contain_text("cover link")
    await pg.fill("#m-cover", ""); await pg.fill("#m-year", "2023"); await pg.fill("#m-tracks", " First \n\n Second\n")
    await pg.click("#m-use")
    await expect(pg.locator("#card h3")).to_have_text("Home Tape")
    await expect(pg.locator("#card a")).to_have_text("Open on bandcamp.com ↗")
    await expect(pg.locator("ol.tracks li .tn")).to_have_text(["First", "Second"])
    await pg.screenshot(path=f"{OUT}/{name}-6-manual.png")
    await pg.click("#status [data-s=listened]"); await pg.click("#save"); await pg.wait_for_timeout(300)
    await pg.click("[data-w='2027-04-05']")      # now saved: opens on the manual pane, prefilled
    await expect(pg.locator("#srcseg [aria-pressed=true]")).to_have_attribute("data-p", "manual")
    await expect(pg.locator("#m-name")).to_have_value("Home Tape")
    await pg.click("#dlg .xclose")
    # manual album without tracks or link
    await pg.click("[data-w='2027-04-12']"); await pg.click("#srcseg [data-p=manual]")
    await pg.fill("#m-name", "Bare"); await pg.fill("#m-artist", "Nobody"); await pg.click("#m-use")
    await expect(pg.locator("#card h3")).to_have_text("Bare"); await expect(pg.locator("#card a")).to_have_count(0)
    await expect(pg.locator("ol.tracks")).to_have_count(0)
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await pg.click("[data-w='2027-04-05']")      # the viewer is shown to non-editors only; here the editor: close, check tile cover
    await pg.click("#dlg .xclose")
    assert await pg.evaluate("[...document.querySelectorAll('[data-w=\"2027-04-05\"] .mini img')].every(i=>i.complete&&i.naturalWidth>0)"), "placeholder tile"

    # Looks and Icelandic
    for k in "BCD":
        await pg.click(f".looks [data-look={k}]"); await pg.wait_for_timeout(2500)
        await expect(pg.locator("body")).to_have_class(f"t-{k}")
        await pg.screenshot(path=f"{OUT}/{name}-look-{k}.png")
    # Look D dark mode: follows the system setting until the toggle overrides it
    tog = pg.locator("#tmode"); key = "localStorage.getItem('lookDMode')"
    await expect(tog).to_have_attribute("aria-pressed", "false")
    await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(500)
    await expect(pg.locator("body")).to_have_class("t-D dark")
    assert await pg.evaluate("document.querySelector('meta[name=theme-color]').content") == "#101010"
    await expect(tog).to_have_attribute("aria-pressed", "true")
    await pg.screenshot(path=f"{OUT}/{name}-look-D-dark.png")
    await pg.click("#hero .cov >> nth=0"); await pg.wait_for_timeout(1500)
    srcs = await pg.evaluate("[...document.querySelectorAll('#card .stage img.lay')].map(i=>i.getAttribute('src'))")
    assert srcs and all(x.startswith("stage/dark/") for x in srcs), srcs
    assert await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)"), "dark stage images did not load"
    await pg.screenshot(path=f"{OUT}/{name}-look-D-dark-album.png")
    await pg.click("#dlg .xclose")
    await tog.click(); await expect(tog).to_have_attribute("aria-pressed", "false")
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
    await pg.click(".looks [data-look=C]")
    await expect(pg.locator("body")).to_have_class("t-C"); await expect(pg.locator("#tmode")).to_have_count(0)
    await pg.click(".looks [data-look=D]"); await expect(pg.locator("body")).to_have_class("t-D")
    # Look D: gloved hands hold the album in the album view; a blank sleeve before a link
    await pg.click("#hero .cov >> nth=0"); await pg.wait_for_timeout(1500)
    await expect(pg.locator("#card .stage:not(.blank)")).to_have_count(1)
    loaded = await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)")
    assert loaded, "stage images did not load"
    deco = await pg.evaluate("getComputedStyle(document.querySelector('ol.tracks li.l .tn')).textDecorationLine")
    assert "line-through" not in deco, deco   # a least favourite is a dislike, not a deletion
    await pg.screenshot(path=f"{OUT}/{name}-look-D-album.png")
    await pg.click("#dlg .xclose")
    await pg.click("[data-w='2027-03-15']")
    await expect(pg.locator("#card .stage.blank")).to_have_count(1)
    await pg.click("#srcseg [data-p=spotify]")
    await pg.fill("#link", LINK); await pg.click("#fetch")
    await expect(pg.locator("#card .stage:not(.blank) .cover")).to_have_count(1)
    await pg.click("#dlg .xclose")
    await pg.click("[data-w='2027-04-05']"); await pg.wait_for_timeout(1200)   # manual album, placeholder cover in the stage
    await expect(pg.locator("#card .stage:not(.blank)")).to_have_count(1)
    assert await pg.evaluate("[...document.querySelectorAll('#card .stage img')].every(i=>i.complete&&i.naturalWidth>0)"), "stage placeholder"
    await pg.screenshot(path=f"{OUT}/{name}-look-D-manual.png")
    await pg.click("#dlg .xclose")
    await pg.click(".looks [data-look=A]")
    await pg.click(".lang [data-l=is]")
    await expect(pg.locator("header h1")).to_have_text("Plötuklúbburinn")
    kick = await pg.inner_text("#hero .kick"); tile = await pg.inner_text("[data-w='2027-03-15'] .td")
    assert "VIKA" in kick.upper() and tile == "15.–21. mar.", (kick, tile)
    await pg.screenshot(path=f"{OUT}/{name}-4-is.png")

    # Delete the second album
    await pg.click("[data-w='2026-12-07']"); await pg.click(".arow >> nth=1"); await pg.click("#del"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-w='2026-12-07'].two")).to_have_count(0)

    width_used = await pg.evaluate("document.documentElement.scrollWidth")
    print(name, "errors:", errs, "| width:", width_used, "| hero:", kick, "| tile:", tile)
    assert not errs and width_used <= width
    await pg.close()

async def signed_in(b):
    pg, errs = await page(b, 1100, "window.CONFIG={SUPABASE_URL:'https://x.supabase.co',SUPABASE_KEY:'k',SPOTIFY_CLIENT_ID:'test'}", FAKE_SB)
    await pg.add_init_script(TOKEN + "localStorage.setItem('lang','en')")
    await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(1200)
    await expect(pg.locator("#open")).to_be_hidden()                     # visitor, empty week: no edit button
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
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero h2")).to_have_text("Fake Second Album")
    print("signed-in errors:", errs)
    assert not errs
    await pg.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w in (("pc", 1100), ("phone", 390)):
            await test_mode(b, name, w)
        await signed_in(b)
        await b.close()
    srv.shutdown()
    print("screenshots:", OUT)

asyncio.run(main())
