"""Draws the app icons: a black record with a red label on white.
Run from the repo root: python tools/make-icons.py  (needs Pillow). Writes icon-*.png, apple-touch-icon.png, favicon.ico, favicon.svg, desktop/app-icon.png (the tab and desktop icons have no background;
then run `npm run icons` in desktop/ to rebuild the Tauri icons)."""
from PIL import Image, ImageDraw

BG, VINYL, GROOVE, SHINE, LABEL, HOLE = "#ffffff", "#111111", "#2a2a2a", "#3a3a3a", "#d7263d", "#ffffff"

def draw(size, pad, bg=BG):
    S = 8 * size                                  # supersample, then shrink for smooth edges
    im = Image.new("RGBA", (S, S), bg); d = ImageDraw.Draw(im)
    c = S / 2; R = S / 2 - pad * S
    circ = lambda r, **k: d.ellipse((c - r, c - r, c + r, c + r), **k)
    circ(R, fill=VINYL)
    if size >= 64:                                # grooves only where they can be seen
        w = max(1, round(S / 256))
        for f in (0.92, 0.84, 0.76, 0.68, 0.6, 0.52):
            circ(R * f, outline=GROOVE, width=w)
        d.arc((c - R * .88, c - R * .88, c + R * .88, c + R * .88), 200, 250, fill=SHINE, width=w * 3)
        d.arc((c - R * .88, c - R * .88, c + R * .88, c + R * .88), 20, 70, fill=SHINE, width=w * 3)
    circ(R * 0.38, fill=LABEL)
    circ(R * (0.07 if size >= 64 else 0.1), fill=HOLE)
    return im.resize((size, size), Image.LANCZOS)

draw(512, 0.06).convert("RGB").save("icon-512.png")
draw(192, 0.06).convert("RGB").save("icon-192.png")
draw(180, 0.06).convert("RGB").save("apple-touch-icon.png")      # iOS rounds the corners itself; no transparency
draw(1024, 0.02, (0, 0, 0, 0)).save("desktop/app-icon.png")   # desktop app: no white square behind the record on Windows/macOS
draw(48, 0.02, (0, 0, 0, 0)).save("favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
open("favicon.svg", "w").write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
<circle cx="16" cy="16" r="15.5" fill="{VINYL}"/><circle cx="16" cy="16" r="5.9" fill="{LABEL}"/><circle cx="16" cy="16" r="1.5" fill="{HOLE}"/></svg>
''')
