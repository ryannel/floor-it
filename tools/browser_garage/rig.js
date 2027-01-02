// The node hierarchy and arm frames come from tools/portable.py. The time
// source is the actual game bench. No part is driven by an animation loop.
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'

const V = T.Vector3, Q = T.Quaternion
const X = new V(1,0,0), Y = new V(0,1,0), Z = new V(0,0,1)
const q = new Q(), v = new V(), t = new V()
const callbacks = new Map()
const requests = new Map()
window.garagePart = (name, data, spans=[]) => callbacks.get(name)?.({data,spans})
const buffer = encoded => {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(encoded)
  const copy = atob(encoded), bytes = new Uint8Array(copy.length)
  for(let i=0; i<copy.length; i++) bytes[i] = copy.charCodeAt(i)
  return bytes
}

export async function simulator() {
  const {instance} = await WebAssembly.instantiate(buffer(window.garageTray.wasm))
  return instance.exports
}

let textures
async function binaryPart(name) {
  // Files are loaded on demand, even when opened directly on disk.
  const {data,spans} = await new Promise((resolve, reject) => {
    const script = document.createElement('script')
    callbacks.set(name, resolve)
    script.src = 'garage/' + name + '.js'
    script.onerror = () => {
      script.remove(); callbacks.delete(name)
      reject(new Error('Cannot open ' + script.src))
    }
    script.onload = () => { script.remove(); callbacks.delete(name) }
    document.head.appendChild(script)
  })
  const stream = new Blob([buffer(data)]).stream().pipeThrough(new DecompressionStream('gzip'))
  const binary = await new Response(stream).arrayBuffer()
  if(spans.length) {
    textures ??= binaryPart('textures').then(raw=>new Uint8Array(raw))
    const src=await textures, dst=new Uint8Array(binary)
    for(const [to,from,length] of spans) dst.set(src.subarray(from,from+length),to)
  }
  return binary
}

async function unpack(name) {
  const binary = await binaryPart(name)
  const loader = new GLTFLoader()
  // The unmodified file contains two demo clips, including animated light
  // pointers. This view drives those properties directly from the live bench.
  loader.register(parser => ({
    name:'FloorItBench',
    beforeRoot() { parser.json.animations = [] }
  }))
  const asset = await loader.parseAsync(binary,'')
  const root = asset.scene
  root.traverse(o => {
    if (!o.isMesh) return
    o.castShadow = name !== 'stand' && !o.material.transparent
    o.receiveShadow = !o.material.transparent
  })
  return root
}

export function read(name) {
  if (!requests.has(name)) {
    requests.set(name,unpack(name).finally(()=>requests.delete(name)))
  }
  return requests.get(name)
}

export function release(root) {
  const data = new Set()
  root.traverse(o => {
    if(o.geometry) data.add(o.geometry)
    for(const material of [o.material || []].flat()) {
      data.add(material)
      for(const field of Object.values(material)) if(field?.isTexture) data.add(field)
    }
  })
  for(const item of data) {
    item.image?.close?.()
    item.dispose()
  }
  root.removeFromParent()
}

export async function workroom() {
  const [stand, cradle, roller] = await Promise.all(['stand','cradle','roller'].map(read))
  const room = new T.Group()
  room.add(stand)
  const drums = Array.from({length:6}, () => {
    const block=cradle.clone(), a=roller.clone(), b=roller.clone()
    room.add(block,a,b)
    return {block,a,b}
  })
  return {room,drums}
}

function moveDrum({block,a,b},x,z,r,h,spin,visible=true) {
  block.visible = a.visible = b.visible = visible
  if (!visible) return
  const gap = .179
  const centre = r-Math.sqrt((r+.141)**2-gap*gap)+h
  block.position.set(x,centre,z)
  a.position.set(x,centre,z-gap)
  b.position.set(x,centre,z+gap)
  a.rotation.x = b.rotation.x = spin
}

const line = new V()
function segment(node, base, tip, horizontal=false, mirror=null) {
  line.subVectors(tip,base)
  const span = line.length()
  node.position.copy(base)
  node.scale.set(horizontal?span:1,horizontal?1:span,1)
  v.copy(horizontal?X:Y)
  if (mirror) v.applyQuaternion(mirror)
  node.quaternion.setFromUnitVectors(v,line.normalize())
  if (mirror) node.quaternion.multiply(mirror)
}

function wheel(suffix, get, body, id) {
  const part = name => get(suffix+' '+name)
  const hub = part('hub'), knuckle = part('knuckle'), tyre = part('tyre')
  const wall = part('whitewall'), tandem = part('tandem tyre'), beam = part('walking beam')
  const upper = part('upper link'), lower = part('lower link'), coil = part('coilover')
  const barrel = part('barrel'), piston = part('piston')
  const sign = suffix.endsWith('L') ? -1 : 1
  const mirror = new Q().setFromAxisAngle(Y,sign<0?Math.PI:0)
  const foot = new V(), top = new V(), start = new V(), end = new V(), axis = new V()
  const inner = [2,3,5].includes(id%6) && id<12 ? .083 : .123
  const local = a => a.applyQuaternion(body.quaternion).add(body.position)
  return {
    show(visible) {
      for (const piece of [tyre,wall,tandem]) if (piece) piece.visible = visible
    },
    pose(c,f) {
      const [x,y,z,r,tilt,steer,spin,,,rocker] = c
      if (upper) {
        // Static has two parallel links and a telescoping damper.
        hub.position.copy(local(t.fromArray(c,10)))
        hub.quaternion.copy(body.quaternion)
        lower.quaternion.setFromAxisAngle(Z,c[16]).multiply(mirror)
        upper.quaternion.copy(lower.quaternion)
        foot.fromArray(c,13)
        segment(coil,foot,barrel.position)
        barrel.quaternion.copy(coil.quaternion)
        piston.position.copy(foot)
        piston.quaternion.copy(coil.quaternion)
        piston.scale.y = barrel.scale.y = c[17]
      } else {
        hub.position.set(x,y,z)
        hub.quaternion.setFromAxisAngle(Z,tilt)
        axis.copy(X).multiplyScalar(sign).applyQuaternion(hub.quaternion)
        foot.copy(hub.position).addScaledVector(axis,-f[10])
        local(top.set(x-sign*f[10],f[11],z))
        local(start.set(sign*inner,r,z))
        end.copy(foot).addScaledVector(axis,.017)
        segment(coil,foot,top)
        segment(lower,start,end,true,mirror)
      }
      tyre.quaternion.setFromAxisAngle(X,-spin).multiply(mirror)
      if (wall) wall.quaternion.copy(tyre.quaternion)
      if (tandem) {
        // The extra rear tyres share a walking beam with the main pair.
        q.setFromAxisAngle(X,rocker)
        beam.quaternion.copy(q).multiply(mirror)
        tandem.position.set(0,0,.319).applyQuaternion(q)
        knuckle.position.copy(tandem.position).negate()
        tandem.quaternion.copy(tyre.quaternion)
      } else knuckle.quaternion.setFromAxisAngle(Y,steer)
    }
  }
}

function bulbs(get,name,colour,peak) {
  const lenses = []
  const covers = name === 'headlight' ? ['Headlamps','Raised headlamps'] : ['Brake lenses']
  for(const key of covers) get(key)?.traverse(o=>{
    if(o.isMesh && o.material.emissive) lenses.push(o.material)
  })
  const lights = []
  for (const side of ['Left','Right']) get(side+' '+name)?.traverse(o=>{
    if(o.isLight) lights.push(o)
  })
  const tint = new T.Color(...colour)
  // The studio tone mapper rolls saturated brake lights into orange. The
  // red lens is a signal colour, so keep its hue through the full stroke.
  const tail = name === 'brake'
  if(tail) for(const m of lenses) m.toneMapped = false
  return level => {
    const glow = tail ? .014+level*1.52 : .024+level*2.35
    for(const m of lenses) m.emissive.copy(tint).multiplyScalar(glow)
    for(const l of lights) l.intensity = level*level*peak
  }
}

export function bind(root,id) {
  const find = name => root.getObjectByName(T.PropertyBinding.sanitizeNodeName(name))
  const model = window.garageTray.cars[id]
  const body = find('Sprung chassis'), wheelRim = find('Steering wheel')
  const lids = find('Hinged buckets')
  const lamps = bulbs(find,'headlight',[1,.83,.5],34)
  // Keep the surrounding reflector dark at running intensity. These point
  // sources sit very close to the lenses and fall off with distance squared.
  const brakes = bulbs(find,'brake',[1,.012,.003],.09)
  const parts = model.joints.map((part,index)=>{
    const node=find(part.name)
    if (!node) throw new Error(model.name+' is missing '+part.name)
    if(!part.ratio) node.userData.panel=index
    return {node,axes:part.turns.map(turn=>new V(...turn.axis).normalize())}
  })
  const wheels = ['FL','FR','RL','RR'].map(s=>wheel(s,find,body,id))
  const meshes = []
  root.traverse(o=>{ if(o.isMesh) meshes.push([o,o.material]) })
  const clay = new T.MeshStandardMaterial({color:0xbcb8b0,roughness:.7,metalness:.08})
  return {
    id,root,body,model,parts,
    silhouette(camera) {
      // Measure the posed vertices in camera space. A box around the whole
      // vehicle misses the shape of an angled ladder or a scissor door.
      root.updateMatrixWorld(true)
      const m = new T.Matrix4()
      let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity
      for(const [mesh] of meshes) {
        const points=mesh.geometry.attributes.position
        m.multiplyMatrices(camera.matrixWorldInverse,mesh.matrixWorld)
        for(let i=0;i<points.count;i++) {
          v.fromBufferAttribute(points,i).applyMatrix4(m)
          const x=-v.x/v.z, y=v.y/v.z
          left=Math.min(left,x); right=Math.max(right,x)
          top=Math.min(top,y); bottom=Math.max(bottom,y)
        }
      }
      return {left,right,top,bottom}
    },
    dispose() {
      this.style(false,false)
      release(root)
      clay.dispose()
    },
    style(bare,hidden) {
      for (const [o,m] of meshes) {
        o.material = bare && !m.transparent ? clay : m
        o.visible = !(bare && m.transparent)
      }
      for(const w of wheels) w.show(!hidden)
    },
    pose(f,station,brakeTest) {
      const [heave,pitch,roll,rack,lift,,,spin,,radius]=f
      body.quaternion.setFromAxisAngle(X,pitch).multiply(q.setFromAxisAngle(Z,roll))
      body.position.set(0,heave+radius,0).sub(t.set(0,radius,0).applyQuaternion(body.quaternion))
      wheelRim.quaternion.setFromAxisAngle(X,-.55).multiply(q.setFromAxisAngle(Z,-1.83*rack))
      if (lids) lids.quaternion.setFromAxisAngle(X,lift*f[15])
      lamps(lift)
      brakes(brakeTest ? 1 : f[12])
      for (let j=0;j<parts.length;j++) {
        const {node,axes} = parts[j]
        node.quaternion.identity()
        for (let k=0;k<axes.length;k++) {
          node.quaternion.multiply(q.setFromAxisAngle(axes[k],f[92+j*3+1+k]))
        }
      }
      for (let i=0;i<4;i++) {
        const c = f.subarray(20+i*18,38+i*18)
        wheels[i].pose(c,f)
        if (!station) continue
        const [x,,z,r,,,,h] = c
        const dual = i>=2 && model.key==='alarm'
        moveDrum(station.drums[i],x,z-(dual?.319:0),r,h,spin)
        if(i>=2) moveDrum(station.drums[i+2],x,z+.319,r,h,spin,dual)
      }
    }
  }
}
