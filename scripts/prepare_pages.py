#!/usr/bin/env python3
"""Package locally served builds. Do not rewrite game logic."""
import re
import sys
import shutil
from pathlib import Path
from html.parser import HTMLParser

CSP = (
    "default-src 'self' data: blob:; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob:; "
    "style-src 'self' 'unsafe-inline' data:; img-src 'self' data: blob:; "
    "connect-src 'self' data: blob:; font-src 'self' data: blob:; "
    "media-src 'self' blob: data:; worker-src 'self' blob:; "
    "object-src 'none'; frame-src 'none'; base-uri 'self'"
)

def patch_html(path, endless=False):
    text=path.read_text(encoding="utf-8")
    if endless:
        text=re.sub(r'<script\b[^>]*src="https://plausible\.io/[^"]+"[^>]*>\s*</script>', '', text)
        text=re.sub(r'const showRemotePlugins = .*?;', 'const showRemotePlugins = false;', text)
        # Use local copies of these dependencies, with their original SRI hashes.
        text=text.replace("https://cdnjs.cloudflare.com/ajax/libs/jszip/3.5.0/jszip.js", "vendor/jszip.js")
        text=text.replace("https://cdnjs.cloudflare.com/ajax/libs/jszip-utils/0.1.0/jszip-utils.js", "vendor/jszip-utils.js")
    if not re.search(r'<head\b[^>]*>',text,re.I) or not re.search(r'</body\s*>',text,re.I):
        raise ValueError(f"Missing HTML head/body in {path}")
    text=re.sub(r'<head\b[^>]*>', lambda m: m[0] + '\n<meta http-equiv="Content-Security-Policy" content="' + CSP + '">',text,count=1,flags=re.I)
    text=re.sub(r'</body\s*>','<script src="../../nav.js" defer></script>\n</body>',text,count=1,flags=re.I)
    path.write_text(text,encoding="utf-8")

class LocalAssets(HTMLParser):
    def __init__(self,p): super().__init__(); self.path=p
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        for key in ("src","href"):
            if key not in d or not d[key]: continue
            ref=d[key].split("?",1)[0].split("#",1)[0]
            if key=="href" and tag!="link": continue
            if not ref or ref.startswith(("data:","blob:")): continue
            if ref.startswith(("http:","https:","//","/")):
                raise ValueError(f"External or root-relative runtime asset: {ref} in {self.path}")
            if not (self.path.parent/ref).exists():
                raise ValueError(f"Missing runtime asset: {ref} in {self.path}")

def main():
    site=Path(sys.argv[1])
    mindustry=site/"games"/"mindustry"
    endless=site/"games"/"endless-sky"
    for game in (mindustry,endless):
        index=game/"index.html"
        if not index.is_file(): raise ValueError(f"Missing game entrypoint {index}")
        patch_html(index,game==endless)
        LocalAssets(index).feed(index.read_text(encoding="utf-8"))
    if not (mindustry/"mindustry.js").is_file() or not (mindustry/"asset-manifest.txt").is_file():
        raise ValueError("Incomplete Mindustry bundle")
    for ext in ("js","wasm","data"):
        if not list(endless.glob("endless-sky-*."+ext)):
            raise ValueError(f"Incomplete Endless Sky bundle ({ext})")
    for asset in (site/"art"/"mindustry.png",site/"art"/"ship.png",site/"nav.js"):
        if not asset.is_file():raise ValueError(f"Missing launcher asset {asset}")
    # GitHub Pages has a 1 GB published-site limit. Avoid uploading a site that cannot fit.
    size=sum(p.stat().st_size for p in site.rglob("*") if p.is_file())
    print(f"Static output: {size/1024**2:.1f} MiB")
    if size >= 1_000_000_000:raise ValueError("Published site exceeds GitHub Pages' 1 GB limit")
    (site/".nojekyll").touch()
    print("Both local game entrypoints and launcher art verified.")
if __name__=="__main__": main()
