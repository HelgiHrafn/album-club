import asyncio,pathlib,tempfile,json,http.server,threading,functools
from playwright.async_api import async_playwright
ROOT=str(pathlib.Path(__file__).resolve().parent.parent);OUT=tempfile.mkdtemp()
H=functools.partial(http.server.SimpleHTTPRequestHandler,directory=ROOT)
s=http.server.ThreadingHTTPServer(("127.0.0.1",8765),H);threading.Thread(target=s.serve_forever,daemon=True).start()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for name,w in (("pc",1100),("phone",390)):
            pg=await b.new_page(viewport={"width":w,"height":800});errs=[]
            pg.on("pageerror",lambda e:errs.append(str(e)))
            await pg.route("**/*supabase*",lambda r:r.fulfill(body="",content_type="text/javascript"))
            svg="data:image/svg+xml,"+"%3Csvg xmlns='http://www.w3.org/2000/svg' width='9' height='9'%3E%3Crect width='9' height='9' fill='teal'/%3E%3C/svg%3E"
            row={"week":"2026-12-07","score":8,"verdict":"Sample verdict","album":{"name":"Sample Album","artist":"Sample Artist","year":"1999","cover":svg,"tracks":["One","Two"]}}
            await pg.add_init_script("localStorage.setItem('demo',%s)"%json.dumps(json.dumps({"2026-12-07":row})))
            await pg.goto("http://127.0.0.1:8765/");await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"{OUT}/{name}.png")
            await pg.click("#open");await pg.fill("[name=verdict]","Edited");await pg.click("button.primary >> text=Save");await pg.wait_for_timeout(500)
            print(name,errs,await pg.inner_text("#hero p"),await pg.evaluate("document.documentElement.scrollWidth"))
        await b.close()
    s.shutdown()
asyncio.run(main())
