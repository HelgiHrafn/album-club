"""Smoke test in test mode (no Supabase, fake Spotify). Run: python tests/smoke.py [screenshot-dir]"""
import asyncio, pathlib, tempfile, json, sys, http.server, threading, functools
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

async def run(b, name, width):
    pg = await b.new_page(viewport={"width": width, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
    await pg.clock.set_fixed_time("2026-12-10T12:00:00")
    await pg.route("**/config.js", lambda r: r.fulfill(body="window.CONFIG={SUPABASE_URL:'',SUPABASE_KEY:'',SPOTIFY_CLIENT_ID:'test'}", content_type="text/javascript"))
    await pg.route("**/*supabase*", lambda r: r.fulfill(body="", content_type="text/javascript"))
    await pg.route("https://api.spotify.com/**", lambda r: r.fulfill(json=FAKE))
    await pg.add_init_script("if(!localStorage.getItem('demo')){localStorage.setItem('demo',%s);localStorage.setItem('sp_tok',JSON.stringify({access:'x',refresh:'y',exp:Date.now()+3.6e6}));localStorage.setItem('lang','en')}" % json.dumps(json.dumps(OLD)))
    await pg.goto("http://127.0.0.1:8765/")
    await pg.wait_for_timeout(1200)
    await pg.screenshot(path=f"{OUT}/{name}-1-home.png", full_page=False)

    # Existing review: old fields carried over, then rate, pick tracks, save
    await pg.click("#open")
    await expect(pg.locator("[name=thoughts]")).to_have_value("Sounds big\n\nSample verdict")
    await expect(pg.locator(".tg.fav.on")).to_have_count(1)
    box = await pg.locator("#rater .stars").bounding_box()
    await pg.mouse.click(box["x"] + box["width"] * 0.65, box["y"] + box["height"] / 2)  # 3.5 stars
    await expect(pg.locator("#rater .val")).to_have_text("3½")
    await pg.click(".tg.fav[data-i='1']"); await pg.click(".tg.least[data-i='2']")
    await pg.click("#replay [data-v=Yes]")
    await pg.screenshot(path=f"{OUT}/{name}-2-editor.png")
    await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("#hero .stars")).to_have_attribute("style", "--v:70%")

    # Second album in the same week via the (fake) Spotify link
    await pg.click("#open"); await pg.click("#another")
    await pg.fill("#link", "https://open.spotify.com/album/1234567890abcdefghijkl"); await pg.click("#fetch")
    await expect(pg.locator("#card h3")).to_have_text("Fake Second Album")
    for i in ("0", "3", "5"): await pg.click(f".tg.fav[data-i='{i}']")
    await pg.click(".tg.fav[data-i='6']")
    await expect(pg.locator("#dlg .msg")).to_have_text("You can pick up to 3.")
    await pg.fill("[name=thoughts]", "Second one"); await pg.click("#save"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-w='2026-12-07'] .badge")).to_have_text("+1")
    await expect(pg.locator("#hero .also button")).to_have_count(1)

    # Week view with both albums, then edit the theme from the dialog header
    await pg.click("[data-w='2026-12-07']")
    await expect(pg.locator(".arow")).to_have_count(2)
    await pg.click("#dth .pen"); await pg.fill("#dth input", "Chrome core"); await pg.press("#dth input", "Enter")
    await expect(pg.locator("#dth .tt")).to_have_text("Chrome core")
    await expect(pg.locator("#hth .tt")).to_have_text("Chrome core")
    await pg.screenshot(path=f"{OUT}/{name}-3-week.png")
    await pg.click("#dlg .x")

    # Icelandic
    await pg.click(".lang [data-l=is]")
    await expect(pg.locator("#yearh")).to_have_text("Árið")
    hero_kick = await pg.inner_text("#hero .kick")
    tile_date = await pg.inner_text("[data-w='2027-03-15'] .td span")
    await pg.screenshot(path=f"{OUT}/{name}-4-is.png", full_page=True)

    # Delete the second album
    await pg.click("[data-w='2026-12-07']"); await pg.click(".arow >> nth=1"); await pg.click("#del"); await pg.wait_for_timeout(300)
    await expect(pg.locator("[data-w='2026-12-07'] .badge")).to_have_count(0)

    overflow = await pg.evaluate("document.documentElement.scrollWidth")
    print(name, "errors:", errs, "| width:", overflow, "| hero:", hero_kick, "| tile:", tile_date)
    assert not errs and overflow <= width
    await pg.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w in (("pc", 1100), ("phone", 390)):
            await run(b, name, w)
        await b.close()
    srv.shutdown()
    print("screenshots:", OUT)

asyncio.run(main())
