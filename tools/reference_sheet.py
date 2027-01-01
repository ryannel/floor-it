"""Print a side-by-side design review. Every vehicle view is a real Blender render."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
from bench import TAGS
from rival_garage import MODELS
from foundry import TITLES
from workshop import HOME

VIEWS = ("left", "top", "front", "back")


def proof(page, key, revision, suffix):
    i=TAGS.index(key)
    title=(TITLES[i] if i<6 else MODELS[i-6].title)
    path=HOME/"captures/compare"/key
    img=HOME/"concepts"/("turnarounds" if i<6 else "rivals" if i<12 else "classmates")/(key+".png")
    def asset(url):
        if not url.is_file():
            raise FileNotFoundError(url)
        return '<img src="'+url.as_uri()+'">'
    def contact(prefix):
        return '<div class="grid">'+''.join('<div>'+asset(path/f"{prefix}-{v}.png")+'</div>' for v in VIEWS)+'</div>'
    body=f"""<!doctype html><meta charset="utf-8"><title>{title}</title>
<style>
* {{box-sizing:border-box}}
body {{ margin:0;padding:24px;background:#102433;color:#f8eed5;font-family:Helvetica Neue,Helvetica, sans-serif}}
header,section {{display:flex;align-items:center;justify-content:space-between;gap:14px}}
header {{padding:2px 6px 21px}}
header b {{font-weight:900;font-size:33px;letter-spacing:-.8px}}
header strong {{font-style:italic; font-size:31px;color:#ffbe4a;letter-spacing:-1.6px}}
span {{font-weight:600;letter-spacing:1px;color:#b1ccce;font-size:15px}}
section>div {{width:50%}}
h2 {{color:#f7ecd9;font-weight:600;font-size:21px;margin:0 0 11px 1px}}
em {{font-size:15px;color:#ffbe4a;font-style:normal;font-weight:600;margin-right:6px;vertical-align:1px}}
img,.grid {{display:block;width:100%;aspect-ratio:3/2;object-fit:contain;overflow:hidden}}
.grid {{display:grid;grid-template-columns:repeat(2,1fr);grid-template-rows:repeat(2,1fr);gap:1px}}
.grid div {{overflow:hidden}}
.grid img {{width:100%;height:100%;object-fit:cover;transform:scale(1.34) translateY(-2%)}}
.grid div:nth-child(n+3) img {{transform:scale(1.44) translateY(-3%)}}
section+section {{margin-top:19px}}
</style>
<header><strong>FLOOR IT!</strong><b>{title}</b><span>TOY {i+1:02d} / 20</span></header>
<section><div><h2><em>01</em> Concept art</h2>{asset(img)}</div>
<div><h2><em>02</em> Tripo reference</h2>{contact('tripo')}</div></section>
<section><div><h2><em>03</em> Previous model</h2>{contact('previous')}</div>
<div><h2><em>04</em> New working model</h2>{contact(revision)}</div></section>"""
    page.goto(path.as_uri()+"/")
    page.set_content(body,wait_until="load")
    page.evaluate("()=>Promise.all(Array.from(document.images).map(i=>i.decode()))")
    page.screenshot(full_page=True,path=path/(suffix+".png"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys",nargs="*")
    parser.add_argument("--version",default="rebuilt")
    parser.add_argument("--out",default="review")
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        page=browser.new_page(viewport={"width":1450,"height":740},device_scale_factor=1.5,offline=True)
        for key in args.keys or TAGS:
            proof(page,key,args.version,args.out)
        browser.close()

if __name__=="__main__":
    main()
