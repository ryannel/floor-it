"""Exercise the local review document in a clean, offline Chrome profile."""

from pathlib import Path
import json
import sys
from playwright.sync_api import sync_playwright

home = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1]
)
folder = home / "target/proofs"
folder.mkdir(parents=True, exist_ok=True)
source = (home / "Floor It Workshop.html").as_uri()
files = ["button", "parcel", "comet", "grape", "tango", "frank"]


def check(playwright):
    report = []
    errors = []
    req = []
    browser = playwright.chromium.launch(
        channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"]
    )
    context = browser.new_context(viewport={"width": 1320, "height": 864}, offline=True)
    p = context.new_page()
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on(
        "console",
        lambda x: (
            errors.append(x.text[:300])
            if x.type in {"error", "warning"} and "ReadPixels" not in x.text
            else None
        ),
    )
    p.on(
        "request",
        lambda r: (
            req.append(r.url[:140]) if r.url.startswith(("http:", "https:")) else None
        ),
    )

    def take(name):
        p.screenshot(path=folder / (name + ".png"), full_page=True)

    def rear_lights():
        return p.evaluate("""()=>{
          const part = name => observed.current.getObjectByName(name)
          return [part('Left_brake').intensity, part('Right_brake').intensity,
                  part('Brake_lenses').material.emissive.r]
        }""")

    def click(key):
        p.locator('[data-key="' + key + '"]').click()
        p.wait_for_selector('[data-key="' + key + '"][aria-pressed=true]')

    def ready():
        p.wait_for_function(
            "() => Array.from(document.images).filter(i=>i.offsetWidth).every(i=>i.complete&&i.naturalWidth>0)"
        )

    def bounds():
        extent = p.evaluate("""async ()=>{
            await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
            const view=observed, v=view.camera.position.clone()
            view.pedestal.updateMatrixWorld(true)
            let x=0,y=0
            for(const mesh of view.surfaces){
                const p=mesh.geometry.attributes.position
                for(let j=0;j<p.count;j++){
                    v.fromBufferAttribute(p,j).applyMatrix4(mesh.matrixWorld).project(view.camera)
                    x=Math.max(x,Math.abs(v.x))
                    y=Math.max(y,Math.abs(v.y))
                }
            }
            return [x,y]
        }""")
        assert 0.1 < max(extent) < 0.98,extent
        return extent

    def fit():
        info = p.evaluate("""()=>({
          page: document.documentElement.scrollWidth,
          current: window.innerWidth,
          spill: [...document.querySelectorAll('button,h1')].filter(o=>o.offsetWidth&&o.scrollWidth>o.clientWidth+1).map(o=>o.textContent)
        })""")
        assert info["page"] <= info["current"] + 1 and not info["spill"], info

    p.goto(source)
    ready()
    fit()
    take("workshop")
    garage = home / p.locator("#garage").get_attribute("href")
    assert garage.is_file() and garage.name == "Floor It - Garage.blend"
    from hashlib import sha256

    assert (
        sha256(garage.read_bytes()).hexdigest()
        == json.loads((home / "evidence/garage.json").read_text())["sha256"]
    )
    # Retain the public preview passed into the pose panel for independent
    # joint, light and release checks. No inspection API ships in the page.
    p.evaluate("""()=>{
        const make = window.manualBench
        window.manualBench = (v, spec) => {
          window.observed=v
          window.limits=spec
          return make(v,spec)
        }
    }""")
    for item in files:
        click("pair")
        click(item)
        for link in ["portrait", "details", "sheet", "glb", "blend"]:
            path = home / p.locator("#" + link).get_attribute("href")
            assert path.is_file() and path.stem == item, path
            if link in {"portrait", "details"}:
                from PIL import Image

                with Image.open(path) as frame:
                    assert frame.size == (
                        (1920, 1280) if link == "portrait" else (1680, 1120)
                    )
                    assert frame.mode == "RGB"
                    frame.verify()
        for direction in ["top", "front", "back", "left"]:
            click(direction)
            ready()
            fit()
            assert (
                p.locator("#old")
                .get_attribute("src")
                .endswith(item + "/tripo-" + direction + ".png")
            )
            assert (
                p.locator("#new")
                .get_attribute("src")
                .endswith(item + "/rebuilt-" + direction + ".png")
            )
        click("wipe")
        p.locator("#wipe").press("Home")
        p.locator("#wipe").press("ArrowRight")
        assert (
            p.locator("#pictures").evaluate("(e)=>e.style.getPropertyValue('--cut')")
            == "1%"
        )
        p.locator("#wipe").fill("41")
        if item == "parcel":
            take("wipe")
        click("film")
        p.wait_for_function(
            "()=>Number.isFinite(document.querySelector('video').duration)"
        )
        width = p.locator("#film").evaluate("(e)=>e.videoWidth")
        assert width >= 1100
        click("bench")
        p.wait_for_selector(f'#motion[data-model="{item}"]')
        p.wait_for_selector("#notice", state="hidden")
        p.locator("#play").click()
        p.wait_for_function("()=>Number(document.querySelector('#frame').value)>2")
        p.locator("#play").click()
        assert p.locator("#play").inner_text() == "Play"
        p.locator("#frame").fill("97")
        assert "97 / 97" in p.locator("#count").inner_text()
        p.locator("#frame").press("Home")
        p.locator("#frame").press("ArrowRight")
        assert p.locator("#frame").input_value() == "2"
        p.locator("#frame").fill("33")
        p.locator("#model").press("ArrowRight")
        p.locator("#model").press("0")
        p.locator("#less").click()
        p.locator("#more").click()
        p.locator("#home").click()
        p.wait_for_timeout(175)
        take("live-" + item)
        p.locator("#suspension").click()
        assert p.locator("#suspension").get_attribute("aria-pressed") == "true"
        p.wait_for_timeout(160)
        if item in ("grape", "button"):
            take("shocks-" + item)
        p.locator("#suspension").click()
        p.locator("#wire").click()
        assert p.locator("#wire").get_attribute("aria-pressed") == "true"
        if item == "tango":
            take("wire-tango")
        p.locator("#wire").click()
        p.locator("#cutaway").click()
        p.locator("#depth").fill("28")
        p.locator("#depth").press("ArrowRight")
        assert p.locator("#percent").inner_text() == "29%"
        p.wait_for_timeout(170)
        take("cut-" + item)
        p.locator("#flip").click()
        assert "right" in p.locator("#depth").get_attribute("aria-valuetext")
        p.locator("#flip").click()
        fit()
        p.locator("#pose").click()
        p.wait_for_selector("#levers")
        for key, value in [
            ("FL", "100"),
            ("FR", "-100"),
            ("RL", "-46"),
            ("RR", "57"),
            ("steer", "100"),
            ("roll", "39"),
        ]:
            p.locator("#" + key).fill(value)
        p.locator("#dusk").click()
        dark = rear_lights()
        p.locator("#lamp").click()
        running = rear_lights()
        p.locator("#stop").click()
        braking = rear_lights()
        assert all(off < tail < stop for off, tail, stop in zip(dark, running, braking)), item
        p.locator("#stop").click()
        assert rear_lights() == running, item
        p.locator("#stop").click()
        checks = p.evaluate("""()=>{
            const root=observed.current
            const get=k=>root.getObjectByName(k)
            const plane=observed.sectionPlane
            const clip = plane?.normal.x===1 &&
              observed.surfaces.every(o=>o.material.clippingPlanes?.includes(plane)) &&
              observed.floor.material.clippingPlanes===null &&
              Math.abs(plane.constant+(observed.sectionBox.min.x*.71+observed.sectionBox.max.x*.29))<1e-6
            const unit=get('FL_hub').position.clone()
            const endpoints=(o,x,y,z)=>unit.clone().set(x,y,z).applyQuaternion(o.quaternion).add(o.position)
            let reach=0
            let i=0
            for(const k of ['FL','FR','RL','RR']) {
              const hub=get(k+'_hub'), link=get(k+'_lower_link'), spring=get(k+'_coilover')
              const expected=[limits.up,-limits.drop,-.46*limits.drop,.57*limits.up][i++]
              const hand=Math.sign(hub.position.x)
              const end=endpoints(link,link.scale.x,0,0)
              const dx=(k[0]==='F') ? -limits.drop-limits.up : .57*limits.up+.46*limits.drop
              const angle=limits.camber*Math.atan(dx/(2*Math.abs(hub.position.x)))
              const spindle=unit.clone().set(hand*Math.cos(angle),hand*Math.sin(angle),0)
              const base=hub.position.clone().addScaledVector(spindle,-limits.pin)
              const pin=base.clone().addScaledVector(spindle,.017)
              const cap=endpoints(spring,0,spring.scale.y,0)
              reach=Math.max(reach,end.distanceTo(pin),Math.abs(hub.position.y-link.position.y-expected),
                Math.abs(hub.rotation.z-angle),base.distanceTo(spring.position),
                Math.abs(cap.x-(hub.position.x-hand*limits.pin)))
            }
            const lights=['Left_headlight','Right_headlight','Left_brake','Right_brake'].map(k=>get(k).intensity)
            const toe=['FL','FR','RL','RR'].map(k=>get(k+'_knuckle').rotation.y)
            const lamps=get('Hinged_buckets')
            return { clip,reach,lights,toe,hinge:lamps?Math.abs(lamps.rotation.x):null }
        }""")
        assert checks["clip"]
        p.locator("#cutaway").click()
        assert p.evaluate(
            "()=>!observed.sectionPlane&&observed.surfaces.every(o=>o.material.clippingPlanes===null)"
        )
        assert checks["reach"] < 1.0e-5 and min(checks["lights"]) > 0, checks
        a, b, c, d = checks["toe"]
        assert abs(b) > abs(a) > 0 and abs(c) + abs(d) < 1.0e-6, checks
        assert item != "tango" or checks["hinge"] > 0.1, checks
        p.locator("#open").click()
        p.wait_for_function(
            "()=>document.querySelector('#open').getAttribute('aria-pressed')==='true'"
        )
        verify = p.evaluate("""()=>{
            const root=observed.current
            const get=k=>root.getObjectByName(k.replaceAll(" ","_"))
            const {joints}=limits
            const count=document.querySelectorAll('#panels input').length
            const measure=()=>joints.map(j=>{
              const o=get(j.name)
              const q=o.quaternion.clone().identity()
              const value=document.getElementById('open-'+j.key)?.valueAsNumber/100
              for (const t of j.turns) {
                let v=Math.max(0,Math.min(1,(value-t.start)/(t.end-t.start)))
                if(j.turns.length>1) v=v*v*(3-2*v)
                const spin=j.ratio*2*Math.PI*document.getElementById('roll').valueAsNumber/100
                q.multiply(q.clone().setFromAxisAngle(o.position.clone().fromArray(t.axis), j.ratio?spin:t.radians*v))
              }
              const pos=o.position.distanceTo(o.position.clone().fromArray(j.pivot))
              const diff=q.angleTo(o.quaternion)
              if(j.glass && get(j.name+' glass').parent!==o)throw Error('Detached glass')
              return Math.max(pos,diff)
            })
            let errors=measure()
            for(const edit of document.querySelectorAll('#panels input')){
              for(const x of [0,11,28,69,100]){
                edit.value=x
                edit.dispatchEvent(new Event('input',{bubbles:true}))
                errors.push(...measure())
              }
            }
            return {count, pins:joints.length, poses:errors.length,error:Math.max(...errors)}
        }""")
        assert (
            verify["count"] == [4, 5, 1, 4, 4, 1][files.index(item)]
            and verify["error"] < 0.00001
        ), verify
        checks["hinges"] = verify
        checks["open_extent"]=bounds()
        fit()
        if item in ("grape", "tango", "button", "parcel"):
            p.wait_for_timeout(170)
            take("pose-" + item)
        p.locator("#suspension").click()
        if item == "grape":
            p.wait_for_timeout(170)
            take("pose-shocks")
        p.locator("#suspension").click()
        p.locator("#neutral").click()
        assert p.locator("#FR").input_value() == "0"
        assert rear_lights() == dark, item
        assert p.evaluate(
            "()=>observed.current.getObjectByName('Left_headlight').intensity===0"
        )
        p.locator("#dusk").click()
        p.locator("#pose").click()
        assert p.locator("#frame").input_value() == "33"
        summary = dict(
            model=item,
            manual=checks,
            paired_images=8,
            frames=97,
            film_width=width,
            light_channels=int(p.locator("#motion").get_attribute("data-lights")),
        )
        assert summary["light_channels"] == (7 if item == "tango" else 6), summary
        report.append(summary)
        print(item, summary, "errors", errors[:2], flush=True)
    click("pair")
    click("parcel")
    for w, h in [
        (1920, 1080),
        (1280, 720),
        (910, 870),
        (800, 875),
        (480, 874),
        (375, 820),
        (320, 620),
    ]:
        p.set_viewport_size({"width": w, "height": h})
        for mode in ["pair", "wipe", "bench", "film"]:
            click(mode)
            if mode == "bench":
                p.wait_for_selector("#notice", state="hidden")
                p.locator("#open").click()
                p.wait_for_function("()=>document.querySelector('#open').getAttribute('aria-pressed')==='true'")
                bounds()
                p.locator("#cutaway").click()
                assert p.locator("#cutaway").is_visible()
                assert p.evaluate(
                    "()=>document.querySelector('#wire').getBoundingClientRect().right<=innerWidth"
                )
                fit()
                if w in (1280, 375, 320):
                    take("posed-" + str(w))
                p.locator("#pose").click()
                p.locator("#cutaway").click()
            fit()
            if w in [1280, 910, 375] and mode in ["pair", "bench"]:
                take(f"plate-{mode}-{w}")
    p.set_viewport_size({"width": 1276, "height": 827})
    p.select_option("#theme", "dark")
    click("pair")
    click("top")
    p.reload()
    p.wait_for_selector("[data-key=top][aria-pressed=true]")
    assert p.locator("#theme").input_value() == "dark"
    ready()
    take("plate-dark")
    p.go_back()
    p.wait_for_selector("[data-key=left][aria-pressed=true]")
    assert not errors, errors[:6]
    assert not req, req
    # A missing GPU or asset must leave both the file links and stills usable.
    fail = context.new_page()
    fail.route("**/grape/model.js", lambda r: r.abort())
    fail.goto(source + "#grape/bench/left")
    fail.wait_for_function(
        "()=>document.getElementById('notice').textContent.includes('could not start')"
    )
    fail.locator("[data-key=pair]").click()
    fail.wait_for_selector("#pictures")
    browser.close()
    return dict(
        models=report,
        widths=[1920, 1280, 910, 800, 480, 375, 320],
        remote_requests=req,
        browser_errors=errors,
        missing_model="recoverable",
    )


with sync_playwright() as pw:
    data = check(pw)
    (home / "evidence/workshop.json").write_text(json.dumps(data, indent=2) + "\n")
    print("All workshop checks passed")
