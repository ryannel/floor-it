"""Exercise the actual sound room offline in a fresh browser profile."""

import argparse
import json
import re
import tempfile
from pathlib import Path

import numpy as np
from playwright.sync_api import expect, sync_playwright
from sound_room import PAGE, ROOT, library, wav
from soundkit import digest


def visit(file, folder, stage=False):
    proof = ROOT / "target/proofs"
    errors = []
    played = []
    states = []
    pressed = ["aria-pressed", "true"]

    def compare(saved, expected):
        a, b = wav(saved), wav(expected)
        assert a.shape == b.shape
        residual = np.max(np.abs(a - b))
        assert residual < 6.2 / 32768.0, (expected, residual)
        return float(residual)

    def inspect(label):
        geometry = p.evaluate("""() => {
            const issues=[];
            for(const node of document.querySelectorAll('header a,button,select,input,h1,h2,.channel')){
                if(!node.offsetWidth)continue;
                const box=node.getBoundingClientRect();
                if(box.left<-.51||box.right>innerWidth+.51||node.scrollWidth>node.clientWidth+1&&node.tagName!=='INPUT'){
                   issues.push([node.id||node.className||node.innerText.slice(0,20),box.left,box.right,node.clientWidth,node.scrollWidth]);
                }
            }
            return {width:innerWidth,content:document.documentElement.scrollWidth,issues};
        }""")
        assert geometry["width"] == geometry["content"] and not geometry["issues"], (
            label,
            geometry,
        )
        states.append([label, geometry["width"]])

    def save(name):
        with p.expect_download(timeout=90000) as item:
            p.click("#save")
        out = tmp / name
        item.value.save_as(out)
        return out

    def began():
        expect(p.locator("#play strong")).to_have_text("Pause", timeout=60000)
        expect(p.locator("#clock")).to_have_text(
            re.compile(r"0:0[1-9]|[1-9]\.\d\d s"), timeout=35000
        )

    def shot(name):
        p.screenshot(path=proof / ("deck-" + name + ".png"))

    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        tmp = Path(work)
        browser = pw.chromium.launch(channel="chrome", headless=True)
        p = browser.new_page(viewport={"width": 1280, "height": 800}, offline=True)
        p.set_default_timeout(90000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "request",
            lambda r: (
                errors.append(r.url[:66])
                if r.url.startswith(("http:", "https:"))
                else None
            ),
        )
        p.on(
            "console",
            lambda x: (
                errors.append(x.text[:95]) if x.type in {"error", "warning"} else None
            ),
        )
        p.goto(file.as_uri(), timeout=60000)
        p.select_option("#theme", "light")
        keys = p.locator("nav a")
        inspect("mix")
        p.click("#play")
        began()
        shot("mix")
        p.locator(".solo").first.click()
        expect(p.locator(".solo").first).to_have_attribute(*pressed)
        solo = compare(save("one.wav"), folder / "Motors.wav")
        p.locator(".mute").first.click()
        expect(p.locator(".mute").first).to_have_attribute(*pressed)
        p.locator("#level3").press("Home")
        expect(p.locator(".strip output").nth(3)).to_have_text("0%")
        p.keyboard.press("Escape")
        expect(p.locator("#play strong")).to_have_text("Play")
        p.reload(timeout=60000)
        expect(p.locator("#level3")).to_have_value("0")
        p.click("#reset")
        dry = compare(save("sum.wav"), folder / "Mix.wav")
        p.click("#repeat")
        p.click("#start")
        began()
        p.locator("#seek").press("End")
        keys.nth(1).click()
        expect(p.locator(".item")).to_have_count(22)
        p.select_option("#toys", "grape")
        p.locator(".item").first.click()
        began()
        shot("grape")
        chosen = next(
            s["path"] for s in library() if s["path"].name == "grape_idle.wav"
        )
        assert digest(save("truck.wav")) == digest(chosen)
        p.fill("#search", "skating bananas")
        expect(p.locator("#empty")).to_be_visible()
        p.click("#empty button")
        p.fill("#search", "wheelspin")
        expect(p.locator(".item")).to_have_count(1)
        p.locator(".item").first.click()
        expect(p.locator("#title")).to_contain_text("wheelspin")
        keys.nth(2).click()
        p.select_option("#rooms", "world")
        p.fill("#search", "Paw")
        p.locator(".item").first.click()
        expect(p.locator("#title")).to_contain_text("Paw")
        p.go_back()
        expect(p.locator("#title")).to_contain_text("wheelspin")
        keys.last.click()
        p.select_option("#theme", "dark")
        p.locator(".item").nth(1).click()
        began()
        shot("album")
        assert digest(save("pocket.mp3")) == digest(
            ROOT / "captures/audio/Saturday Morning/02 Pocket Rockets.mp3"
        )
        p.keyboard.press("Escape")
        for i, width in enumerate([1440, 1280, 1024, 960, 880, 786, 610, 390, 320]):
            p.set_viewport_size({"width": width, "height": 800})
            p.select_option("#theme", ("auto", "dark", "light")[i % 3])
            for n in range(4):
                keys.nth(n).click()
                expect(keys.nth(n)).to_have_attribute("aria-current", "page")
                inspect(("mix", "cars", "world", "music")[n])
                if n == 1:
                    p.select_option("#toys", "parcel")
                    p.fill("#search", "springs")
                    p.locator(".item").first.click()
                    inspect("long")
                if width == 960 and n == 2:
                    shot("rooms")
                if width == 390 and n == 0:
                    shot("narrow")
        # A corrupt sample cannot hide behind a working landing page.
        if not stage:
            played = p.evaluate("""async () => {
                const ctx=new OfflineAudioContext(2,128,48000);
                let out=[];
                for (const item of document.querySelectorAll('script[type="application/octet-stream"]')){
                    const bytes=Uint8Array.fromBase64(item.textContent);
                    const decoded=await ctx.decodeAudioData(bytes.buffer);
                    out.push([decoded.length,decoded.numberOfChannels]);
                }
                return out;
            }""")
            assert len(played) == 233 and min(n for n, _ in played) > 0
        browser.close()
    assert not errors, errors[:6]
    return dict(
        player=digest(file),
        offline=True,
        geometry=states,
        errors=errors,
        decoded=len(played),
        solo_residual=solo,
        sum_residual=dry,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draft", action="store_true")
    p.add_argument("--folder", type=Path, default=ROOT / "target/listening/stems")
    args = p.parse_args()
    file = (ROOT / "target/deck10" if args.draft else ROOT) / PAGE
    result = visit(file, args.folder, args.draft)
    (
        file.parent / ("proof.json" if args.draft else "evidence/sound-room.json")
    ).write_text(json.dumps(result, indent=2) + "\n")
    print(
        len(result["geometry"]), "layouts,", result["decoded"], "decodes •", file.name
    )
