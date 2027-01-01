"""Seek the shipped files in both directions. Check every channel against the GLB bytes."""

import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

home = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1]
)
source = (home / "Floor It Workshop.html").as_uri()
report = []
check = r"""async name=>{
  const data=Uint8Array.from(atob(window.toyParts[name]),c=>c.charCodeAt(0)).buffer
  const head=new DataView(data)
  const length=head.getUint32(12,true)
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,length)))
  const read=id=>{
    const a=doc.accessors[id], b=doc.bufferViews[a.bufferView]
    if(a.componentType!==5126 || b.byteStride || a.sparse) throw Error('Expected contiguous float keys')
    const n={SCALAR:1,VEC3:3,VEC4:4}[a.type]
    return new Float32Array(data,length+28+(b.byteOffset||0)+(a.byteOffset||0),n*a.count)
  }
  const viewer=window.probe
  const info=await viewer.load(data)
  const get=n=>{
    const o=viewer.current.getObjectByName(n.name.replaceAll(' ','_'))
    if(!o)throw Error('Missing '+n.name)
    return o
  }
  const clip=doc.animations[0], errors={}
  const tracks=clip.channels.map(({target,sampler})=>{
    const s=clip.samplers[sampler]
    const path=target.path, times=read(s.input), raw=read(s.output)
    if(times.length!==97)throw Error('Wrong count')
    let value, key=path
    if(path==='pointer'){
      const ptr=target.extensions.KHR_animation_pointer.pointer.split('/')
      if(ptr[1]==='materials'){
        key='emission'
        const n=doc.nodes.find(o=>o.mesh!=null && doc.meshes[o.mesh].primitives.some(p=>p.material===Number(ptr[2])))
        const m=get(n).material
        value=()=>m.emissive.toArray()
      }else{
        key='intensity'
        const n=doc.nodes.find(o=>o.extensions?.KHR_lights_punctual?.light===Number(ptr[4]))
        const lamp=get(n)
        value=()=>[lamp.intensity]
      }
    }else{
      const k={translation:'position',rotation:'quaternion',scale:'scale'}[path]
      const object=get(doc.nodes[target.node])
      value=()=>object[k].toArray()
    }
    return {key,times,raw,value}
  })
  // Jump from the last frame to the middle, reverse every pose and replay
  // after a second end-of-animation stop. Check absolute, local transforms.
  const forward=Array.from({length:97},(_,i)=>i)
  const frames=[96,54,0,...forward,...forward.slice().reverse(),96,0]
  for(const frame of frames){
    viewer.seek(tracks[0].times[frame])
    for(const {key,times,raw,value} of tracks){
      const v=value()
      if(v.length*times.length!==raw.length)throw Error('Incorrect width '+key)
      const delta=Math.max(...v.map((q,j)=>Math.abs(q-raw[frame*v.length+j])))
      if(!Number.isFinite(delta)||delta>0.00001)throw Error(name+' '+key+' at frame '+frame+' differs by '+delta)
      errors[key]=Math.max(errors[key]||0,delta)
    }
  }
  return {name,tracks:tracks.length,seeks:frames.length,animatedLightsAndLenses:info.channels,maxError:errors}
}"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"]
    )
    page = browser.new_page(offline=True)
    page.goto(source)
    parts = home / "captures/compare"
    page.add_script_tag(url=(parts / "ui/prop.js").as_uri())
    page.evaluate(
        "()=>{window.probe=new ThrumProps.PropPreview(document.createElement('canvas'))}"
    )
    for name in ["button", "parcel", "comet", "grape", "tango", "frank"]:
        page.add_script_tag(url=(parts / name / "model.js").as_uri())
        row = page.evaluate(check, name)
        report.append(row)
        print(row, flush=True)
    page.evaluate("()=>window.probe.dispose()")
    browser.close()
(home / "evidence/scrub.json").write_text(json.dumps(report, indent=2) + "\n")
