"""Reassemble every offline GLB, sweep the live bench and exercise its controls."""
import argparse
import base64
import gzip
from io import BytesIO
import json
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from build import ROOT, TAGS


def payload(folder, key, library=None):
    raw = (folder / (key + ".js")).read_text()
    name, data, spans = json.loads("[" + raw.split("window.garagePart(", 1)[1][:-3] + "]")
    assert name == key
    out = bytearray(gzip.decompress(base64.b64decode(data)))
    for offset, start, size in spans:
        out[offset:offset + size] = library[start:start + size]
    return out


def verify_files(root):
    folder = root / "garage"
    library = payload(folder, "textures")
    for i, key in enumerate(TAGS):
        path = ROOT / "art/rigged" / ("rivals" if i >= 6 else "") / (key + ".glb")
        assert payload(folder, key, library) == path.read_bytes(), key
    for key in ["stand", "cradle", "roller"]:
        model = ROOT / "assets/moving" / (key + ".glb")
        assert payload(folder, key, library) == model.read_bytes(), key
    print("All 23 models match the source files byte for byte.", flush=True)


def bench(p):
    # Use a second instance so a failed stroke cannot alter the UI tests.
    return p.evaluate("""async () => {
        const {instance} = await WebAssembly.instantiate(
          Uint8Array.from(atob(garageTray.wasm), x=>x.charCodeAt(0)))
        const api=instance.exports, names=[]
        const step = (...args) => {
          const ptr=api.advance(...args)
          const out=new Float32Array(api.memory.buffer,ptr,110).slice()
          if(!out.every(Number.isFinite)) throw Error('Invalid pose')
          return out
        }
        let count=0
        for(const [i,car] of garageTray.cars.entries()){
          const check=(ok,message)=>{ if(!ok) throw Error(car.name+' '+message) }
          api.mount(i,true,true)
          const arrival=step(0,false,false,false,true,true)
          check(arrival[4]===1 && arrival[6]===1,'lighting when changing cars')
          api.mount(i,false,false)
          const panels=car.joints.filter(j=>!j.ratio)
          const off=step(1)
          check(off[4]===0 && off[12]===0,'unlit')
          const run=step(90,true,false,false,true,true)
          check(run[4]===1 && run[6]===1 && Math.abs(run[12]-.26)<1e-5,'tail lights')
          check(run[8]>3 && run[7]!==0 && run[26]!==0,'spinning')
          const stop=step(16,false,false,false,true,true)
          check(stop[12]>.9 && stop[5]>.8,'under braking')
          const stopped=step(100,false,false,false,true,true)
          check(stopped[8]===0 && Math.abs(stopped[12]-.26)<.001,'brakes released')
          for(let wheel=0;wheel<4;wheel++){
            api.lift(wheel)
            const f=step(75,false,true,true)
            check(f[27+18*wheel]>.1,'platform '+wheel)
            check(Math.abs(step(120)[27+18*wheel])<.001,'lowering '+wheel)
          }
          panels.forEach((j,n)=>{
            api.panel(n,1,false)
            const first=step(20)
            const idx=92+n*3
            check(first[idx]>0 && first[idx]<1,'opening '+j.name)
            api.panel(n,0,false)
            const reversed=step(4)
            check(reversed[idx]<first[idx] && reversed[idx]>0,'reversing '+j.name)
            api.panel(n,.37,true)
            check(Math.abs(step(40)[idx]-.37)<.00001,'hold '+j.name)
            api.panel(n,1,false)
            const end=step(120)
            check(end[idx]===1,'open '+j.name)
            j.turns.forEach((turn,k)=>check(Math.abs(turn.radians-end[idx+1+k])<.00001,'pivot '+j.name))
            panels.forEach((_,k)=>check(k===n||end[92+3*k]===0,'cross talk '+k))
            api.panel(n,0,false)
            check(step(120)[idx]===0,'latch '+j.name)
            count++
          })
          names.push(car.key)
        }
        return [names,count]
    }""")


def check_frame(p, key, view):
    """Measure the real silhouette behind the controls, independent of the fit code."""
    p.click('[data-view="'+view+'"]')
    p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    boxes = p.evaluate("""()=>['header','.day','#views','#camera','#dock'].map(s=>{
        const {left,top,right,bottom}=document.querySelector(s).getBoundingClientRect()
        return [s,...[left,top,right,bottom].map(Math.round)]
    })""")
    # Keep layout intact. Isolate mode supplies an unbroken paper background.
    png = p.screenshot(style="#stage>*:not(canvas),#stage::before{visibility:hidden!important}")
    with Image.open(BytesIO(png)) as image:
        rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
    mask = np.any(abs(rgb - rgb[0, 0]) > 12, axis=2)
    assert mask.mean() > .01, (key, view, "car missing")
    assert not mask[[0, -1]].any() and not mask[:, [0, -1]].any(), (key, view, "clipped")
    for selector, left, top, right, bottom in boxes:
        assert not mask[top:bottom, left:right].any(), (key, view, "behind", selector)


def rear_lights(p, key):
    """Confirm both lenses actually brighten, even if a panel hides a light node."""
    # Keep controls and the name strip out of the samples. Measuring the
    # same pixels in all three states excludes red paint and indicators.
    clip = {"x": 100, "y": 120, "width": 620, "height": 500}

    def frame():
        p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        png = p.screenshot(clip=clip)
        with Image.open(BytesIO(png)) as image:
            return np.asarray(image.convert("RGB"), dtype=np.int16)

    off = frame()
    p.keyboard.press("h")
    p.wait_for_timeout(380)  # Let the game raise the headlights.
    on = frame()
    p.keyboard.press("k")
    stop = frame()
    p.keyboard.press("k")
    p.keyboard.press("h")
    red, green, blue = on.transpose(2, 0, 1)
    lit = ((red > 2 * green) & (red > 2 * blue)
           & (red - off[:, :, 0] > 28) & (stop[:, :, 0] - red > 24))
    for side, region in zip(("left", "right"), np.hsplit(lit, 2)):
        assert region.sum() >= 40, (key, side, "tail or brake light obscured", region.sum())


def browser(root):
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True,
                                 args=["--enable-unsafe-swiftshader"])
        p = app.new_page(viewport={"width": 1080, "height": 720}, offline=True)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("request", lambda r: errors.append(r.url[:120]) if r.url.startswith(("http:","https:")) else None)
        p.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)

        def loaded(key):
            p.wait_for_function("""key=>document.documentElement.dataset.loaded===key &&
                                document.documentElement.dataset.bench==='ready'""",
                                arg=key, timeout=90000)
            assert not errors, errors[:1]

        def stroke(amount):
            p.wait_for_function("n=>document.querySelector('#fraction').value===n+'%'",
                                arg=amount, timeout=16000)

        doc = root / "Garage.html"
        previous = root / "Compare.html"
        p.goto((previous if previous.exists() else doc).as_uri() + "#tango")
        loaded("tango")
        assert p.url.endswith("Garage.html#tango")
        keys, count = bench(p)
        assert keys == TAGS and count == 60
        print("Verified 60 panels, 80 lifts, headlamps, tails and brakes.", flush=True)
        # Pick the middle of Tangerine's near door in the default view.
        # A double-click or orbit starting here must leave the latch alone.
        door = (491, 393)
        p.mouse.move(*door)
        assert p.locator("#tooltip").inner_text() == "Left scissor door"
        p.mouse.click(*door)
        stroke(100)
        assert p.locator("#partName").inner_text() == "Left scissor door"
        p.click("#reset")
        p.mouse.dblclick(*door)
        p.wait_for_timeout(460)
        assert not p.locator("#parts [aria-pressed=true]").count()
        p.click("#reset")
        p.mouse.move(*door)
        p.mouse.down()
        p.mouse.move(735, 450, steps=6)
        p.mouse.up()
        p.wait_for_timeout(460)
        assert not p.locator("#parts [aria-pressed=true]").count()
        p.click("#reset")
        presets = ["roof", "side", "rear", "under", "ramp", "garage"]
        for key in TAGS:
            p.select_option("#car", key)
            loaded(key)
            assert p.locator("#car").input_value() == key
            assert p.url.endswith("#"+key)
            p.click("#room")
            for position in [0, 100]:
                stroke(position)
                for view in presets:
                    check_frame(p, key, view)
                p.click("#all")
            stroke(0)
            p.locator("#travel").evaluate("s=>{s.value=44;s.dispatchEvent(new Event('input'))}")
            stroke(44)
            p.click("#reset")
            stroke(0)
            print(key, end=" ", flush=True)
        print("\nAll 240 exterior views clear the controls.", flush=True)
        p.click('[data-view="rear"]')
        p.click("#night")
        p.click("#roadTab")
        for key in TAGS:
            p.select_option("#car", key)
            loaded(key)
            rear_lights(p, key)
        print("\nBoth sides visibly brighten at dusk on all 20 cars.", flush=True)
        p.click("#reset")
        p.select_option("#car", "tango")
        loaded("tango")
        p.click('[data-view="rear"]')
        p.click("#night")
        p.click("#lights")
        p.click("#roadTab")
        p.click("#brake")
        p.click("#run")
        for key in ["night","lights","brake","run"]:
            assert p.locator("#"+key).get_attribute("aria-pressed") == "true"
        p.click("#reset")
        for key in ["night","lights","brake","run"]:
            assert p.locator("#"+key).get_attribute("aria-pressed") == "false"
        p.keyboard.press("e")
        loaded("frank")
        p.keyboard.press("q")
        loaded("tango")
        p.keyboard.press("ArrowRight")
        p.keyboard.press("ArrowUp")
        stroke(100)
        assert p.locator('#parts [aria-pressed=true]').inner_text() == "Left scissor door"
        p.keyboard.press("ArrowDown")
        stroke(0)
        p.click('[data-view="rear"]')
        p.keyboard.press("v")
        p.keyboard.press("h")
        assert p.url.endswith("#tango/rear/dusk/lights")
        p.keyboard.press("k")
        p.click("#panelsTab")
        p.locator("#travel").fill("56")
        stroke(56)
        assert p.url.endswith("#tango/rear/dusk/lights/brake/p0-56-0-0")
        p.reload()
        loaded("tango")
        assert p.locator('#views [aria-pressed=true]').get_attribute("data-view") == "rear"
        for key in ["night", "lights", "brake"]:
            assert p.locator("#"+key).get_attribute("aria-pressed") == "true"
        p.click("#panelsTab")
        stroke(56)
        assert p.locator("#partName").inner_text() == "Left scissor door"
        p.click("#reset")
        assert p.url.endswith("#tango")
        for name in ["driver","garage","ramp","under","side","rear","roof"]:
            p.click('[data-view="'+name+'"]')
            assert p.locator('#views [aria-pressed=true]').get_attribute("data-view") == name
        p.select_option("#car","rally")
        loaded("rally")
        p.click("#room")
        for width, height in [(320,640),(393,852),(740,400),(768,1024),(910,660),(1440,870)]:
            p.set_viewport_size(dict(width=width,height=height))
            p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            assert p.evaluate("""()=>['#dock','#views','.day','.choice'].every(s=>{
                const b=document.querySelector(s).getBoundingClientRect()
                return b.left>=-1 && b.right<=innerWidth+1 && b.top>=-1 && b.bottom<=innerHeight+1
            })"""), (width, height)
            check_frame(p, "rally", "roof")
        assert not errors, errors[:1]
        app.close()
        print("\nPassed all browser controls offline.")


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--out", type=Path, default=ROOT / "captures/fit")
    root = arg.parse_args().out.resolve()
    verify_files(root)
    browser(root)
