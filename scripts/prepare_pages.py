#!/usr/bin/env python3
"""Package the original standalone game, apply small browser fixes, and validate local assets."""
import re
import sys
import shutil
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
CSP = (
    "default-src 'self' data: blob:; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; "
    "style-src 'self' 'unsafe-inline' data:; img-src 'self' data: blob:; "
    "connect-src 'self' data: blob:; font-src 'self' data: blob:; "
    "media-src 'self' blob: data:; worker-src 'self' blob:; "
    "object-src 'none'; frame-src 'none'; base-uri 'self'"
)

def replace_once(text, before, after, what):
    if text.count(before) != 1:
        raise ValueError(f"Unexpected upstream {what}; refusing to apply an unsafe patch")
    return text.replace(before, after, 1)

def patch_html(path):
    text=path.read_text(encoding="utf-8")
    if not re.search(r'<head\b[^>]*>',text,re.I):
        raise ValueError(f"Missing HTML head in {path}")
    text=re.sub(r'<head\b[^>]*>', lambda m: m[0]+'\n<meta http-equiv="Content-Security-Policy" content="'+CSP+'">',text,count=1,flags=re.I)
    text=replace_once(text,'<script src="freetype-glue.js"></script>','<script src="freetype-glue.js?v=2"></script>',"font script version")
    text=replace_once(text,'<script src="mindustry.js"></script>',
        '<script src="mindustry-browser-boot.js"></script>\n    <script src="mindustry.js"></script>',"game scripts")
    text=replace_once(text,"window.main([]);",
        "window.MindustryBrowserBoot.start(() => window.main([])).catch(error => { console.error('[boot]', error); document.title = 'BOOT FAILED'; });","entrypoint")
    path.write_text(text,encoding="utf-8")

def patch_font(path):
    text=path.read_text(encoding="utf-8")
    # The upstream canvas shim incorrectly subtracts the stroke padding from
    # FreeType's top bearing. For outlined text this can displace the outline
    # and foreground by several pixels, particularly tutorial messages.
    # Use identical integral pixel origins in rasterization and bearings.
    text=replace_once(text,"const w = Math.min(1024, Math.ceil(bb.x2 - bb.x1) + pad * 2);",
        "const x0 = Math.floor(bb.x1), y0 = Math.floor(bb.y1);\n      const w = Math.min(1024, Math.ceil(bb.x2) - x0 + pad * 2);","glyph width")
    text=replace_once(text,"const h = Math.min(1024, Math.ceil(bb.y2 - bb.y1) + pad * 2);",
        "const h = Math.min(1024, Math.ceil(bb.y2) - y0 + pad * 2);","glyph height")
    text=replace_once(text,"ctx.translate(-bb.x1 + pad, -bb.y1 + pad);",
        "ctx.translate(-x0 + pad, -y0 + pad);","glyph origin")
    text=replace_once(text,"top: -Math.ceil(bb.y1) - pad,",
        "top: -y0 + pad,","glyph top bearing")
    text=replace_once(text,"left: Math.floor(bb.x1) - pad,",
        "left: x0 - pad,","glyph left bearing")
    # Resource/wave/cost counters need non-overlapping digit advances.
    # Resolve lazy OpenType paths before measuring and use a stable tabular
    # advance large enough for every digit's actual ink and spacing.
    text=replace_once(text,"const scale = face.sizePx / face.font.unitsPerEm;\n    face.current = {",
        """const scale = face.sizePx / face.font.unitsPerEm;
    let advance = Number(glyph.advanceWidth) * scale;
    if (code >= 48 && code <= 57) {
      if (!face.digitMetrics || face.digitMetrics.size !== face.sizePx) {
        let width = 0;
        for (let cp = 48; cp <= 57; cp++) {
          const idx = face.font.charToGlyphIndex(String.fromCodePoint(cp));
          if (!idx) continue;
          const g = face.font.glyphs.get(idx);
          const bb = g.getPath(0, 0, face.sizePx).getBoundingBox();
          const ink = Math.max(0, bb.x2 - Math.min(0, bb.x1));
          if (Number.isFinite(ink)) width = Math.max(width, ink + Math.max(1, face.sizePx * 0.055));
          if (Number.isFinite(g.advanceWidth)) width = Math.max(width, g.advanceWidth * scale);
        }
        face.digitMetrics = {size: face.sizePx, width: Math.ceil(width)};
      }
      advance = Math.max(Number.isFinite(advance) ? advance : 0, face.digitMetrics.width);
    }
    if (!Number.isFinite(advance) || advance < 0) advance = 0;
    face.current = {""","digit advances")
    text=replace_once(text,"advanceX: Math.round((glyph.advanceWidth || 0) * scale * 64),",
        "advanceX: Math.round(advance * 64),","advance output")
    text=replace_once(text,"const k = f.font.getKerningValue(f.font.glyphs.get(gl), f.font.glyphs.get(gr));",
        """const a = f.font.glyphs.get(gl), b = f.font.glyphs.get(gr);
        if (a && b && a.unicode >= 48 && a.unicode <= 57 && b.unicode >= 48 && b.unicode <= 57) return 0;
        const k = f.font.getKerningValue(a, b);""","digit kerning")
    # Account for the font's actual line gap to prevent adjoining lines of
    # outlined tutorial/HUD text from being packed too tightly together.
    text=replace_once(text,"getHeight(h) { const f = get(h); return scaled(f, f.font.ascender - f.font.descender); },",
        """getHeight(h) {
      const f = get(h);
      const gap = Math.max(0, Number(f.font.tables.hhea && f.font.tables.hhea.lineGap) || 0);
      const units = Math.max(f.font.ascender - f.font.descender + gap, f.font.unitsPerEm * 1.12);
      return scaled(f, units);
    },""","font line height")
    path.write_text(text,encoding="utf-8")

class LocalAssets(HTMLParser):
    def __init__(self,p): super().__init__(); self.path=p
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        for key in ("src","href"):
            if key not in d or not d[key]: continue
            ref=d[key].split("?",1)[0].split("#",1)[0]
            if key=="href" and tag!="link":continue
            if not ref or ref.startswith(("data:","blob:")):continue
            if ref.startswith(("http:","https:","//","/")):
                raise ValueError(f"External or root-relative runtime asset: {ref} in {self.path}")
            if not (self.path.parent/ref).exists():
                raise ValueError(f"Missing runtime asset: {ref} in {self.path}")

def main():
    site=Path(sys.argv[1])
    game=site/"games"/"mindustry"
    for name in ("index.html","mindustry.js","asset-manifest.txt","freetype-glue.js","LICENSE.txt"):
        if not (game/name).is_file():raise ValueError(f"Incomplete Mindustry bundle: {name}")
    shutil.copyfile(ROOT/"site"/"index.html",site/"index.html")
    shutil.copyfile(ROOT/"site"/"mindustry-browser-boot.js",game/"mindustry-browser-boot.js")
    patch_html(game/"index.html")
    patch_font(game/"freetype-glue.js")
    LocalAssets(game/"index.html").feed((game/"index.html").read_text(encoding="utf-8"))
    LocalAssets(site/"index.html").feed((site/"index.html").read_text(encoding="utf-8"))
    # A new manifest build stamp prevents an old browser asset cache from
    # masking a deployed update; leave every original asset entry intact.
    manifest=game/"asset-manifest.txt"
    original=manifest.read_text(encoding="utf-8")
    manifest.write_text("# browser profile v2, font metrics corrected\n"+original,encoding="utf-8")
    for line in original.splitlines():
        if not line or line.startswith("#"):continue
        name=line.split("\t")[0].strip()
        if not (game/name).is_file():raise ValueError(f"Missing game asset: {name}")
    if (site/"games"/"endless-sky").exists():raise ValueError("Unexpected second game")
    size=sum(p.stat().st_size for p in site.rglob("*") if p.is_file())
    print(f"Static Mindustry output: {size/1024**2:.1f} MiB")
    if size >= 1_000_000_000:raise ValueError("Published site exceeds GitHub Pages limit")
    (site/".nojekyll").touch()
    print("Mindustry-only site, native controls and font patches validated.")
if __name__=="__main__": main()
