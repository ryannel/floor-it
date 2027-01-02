import * as T from 'three'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {simulator,read,workroom,bind,release} from './rig.js'

const $ = id => document.getElementById(id)
const all = selector=>[...document.querySelectorAll(selector)]
const pressed = (id,on)=>$(id).setAttribute('aria-pressed',String(on))
const clamp=T.MathUtils.clamp, pi=Math.PI
const cars=window.garageTray.cars
const canvas=$('scene'), dock=$('dock')
const scene=new T.Scene(), camera=new T.PerspectiveCamera(35,1,.014,85)
const state={
  lamps:false,dusk:false,run:false,firm:false,gas:false,hold:false,wheel:3,pan:false,brake:false,
  clay:false,hidden:false,isolate:false,active:0,tab:'panels',targets:[],view:'garage'
}
const V=T.Vector3, ray=new T.Raycaster(), mouse=new T.Vector2()
const target=new V(), offset=new V(), tmp=new V()
const keys=new Set()
let renderer,room,sim,car,frame,selected=-1,requestId=0
let width=0,height=0,available=0,headspace=0,centreX=0,centreY=0,framing
let yaw=-.84,pitch=.34,zoom=1,inside=false,measured=false
let dirty=true,animateTo=0,last=0,fraction=0,hover=-1,moved=false,ctrls=[],meters=[]
let horn,noticeTimer,pointTimer
const light=new T.DirectionalLight(0xffe6c6,2.4)
const sky=new T.HemisphereLight(0xfff6e3,0xe5bba0,.76)
const bulbs=[
  [0xffdeb2,[-2.4,3.65,-2.9],21],
  [0xffbf79,[1.09,3.69,3.313],27],
  [0xd4eaff,[3.216,2.686,-1.34],22]
].map(([tint,p,intensity])=>{
  const l = new T.PointLight(tint,intensity,12,2)
  l.position.set(...p)
  scene.add(l)
  return [l,new T.Color(tint),intensity]
})
function update(seconds=0) {
  dirty=true
  animateTo=Math.max(animateTo,performance.now()+seconds*1000)
}
function message(text) {
  $('banner').textContent=text
  $('banner').hidden=false
  clearTimeout(noticeTimer)
  noticeTimer=setTimeout(()=>$('banner').hidden=true,1300)
}
function fail(error) {
  console.error(error)
  $('status').hidden=false
  $('status').textContent='Garage unavailable. '+error.message
}
function setup() {
  renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false})
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.toneMapping=T.ACESFilmicToneMapping
  renderer.toneMappingExposure=1.006
  const softbox=new RoomEnvironment()
  // Keep the enamel readable when the body reflects a large overhead light.
  softbox.traverse(o=>{
    const m=o.material
    if(m?.emissiveIntensity>1) m.emissiveIntensity=Math.min(11.5,m.emissiveIntensity*.58)
  })
  const pmrem=new T.PMREMGenerator(renderer)
  scene.environment=pmrem.fromScene(softbox,.04).texture
  scene.environmentRotation.y=-.63
  pmrem.dispose()
  softbox.dispose()
  light.position.set(-4,7,-4)
  light.castShadow=true
  light.shadow.mapSize.set(1536,1536)
  Object.assign(light.shadow.camera,{left:-3.1,right:3.1,bottom:-3.1,top:3.1,near:1,far:16})
  light.shadow.camera.updateProjectionMatrix()
  light.shadow.bias=-.00015
  light.shadow.normalBias=.005
  light.shadow.radius=3
  scene.add(light,sky)
  scene.background=new T.Color(0xe6dbca)
  scene.fog=new T.Fog(0x9c7658,7.8,31)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1,1.8))
  new ResizeObserver(resize).observe($('stage'))
  new ResizeObserver(resize).observe(dock)
  resize()
}
const day=new T.Color(0xffe6c6),moon=new T.Color(0xacc5ff)
const paper=new T.Color(0xe6dbca),ink=new T.Color(0x182439)
function illuminate() {
  const d=frame[6]
  light.color.copy(day).lerp(moon,d)
  light.intensity=2.28-2.03*d
  sky.intensity=.72-.57*d
  scene.environmentIntensity=.545-.417*d
  scene.background.copy(paper).lerp(ink,d)
  scene.fog.color.setHex(0x987757).lerp(ink,d)
  for(const [bulb,tint,energy] of bulbs){
    bulb.color.copy(tint).lerp(moon,d)
    bulb.intensity=energy*(1-.91*d)
  }
}
function resize() {
  width=canvas.clientWidth; height=canvas.clientHeight
  if(!width||!height) return
  renderer.setSize(width,height,false)
  const stacked=!dock.hidden && width<=740 && (height>520 || height>=width)
  const bounds=s=>document.querySelector(s).getBoundingClientRect()
  const top=Math.max(bounds('header').bottom,bounds('.day').bottom)
  let bottom=stacked ? bounds('#dock').top : bounds('#views').top
  if($('camera').offsetWidth) bottom=Math.min(bottom,bounds('#camera').top)
  const oldWidth=available,oldHeight=headspace
  available=stacked || dock.hidden ? width : bounds('#dock').left
  headspace=Math.max(80,bottom-top)
  centreX=available/2; centreY=(top+bottom)/2
  if(measured && framing) {
    // Keep a detail under inspection centred when folding away the tools.
    const scale=Math.min(available/oldWidth,headspace/oldHeight)
    framing.focal*=scale
    framing.x*=scale; framing.y*=scale
  } else framing=null
  update()
}
function toggleDock(on) {
  dock.hidden=!on
  $('tools').setAttribute('aria-expanded',String(on))
  resize()
}
const heights=[.581,.691,.406,.91,.42,.508,.835,.92,.6,.91,.534,.859,.85,.82,.745,.727,.63,.733,.636,.55]
const eye=[
  [-.254,1.194,.126,-.296],[-.243,1.149,-.127,-.413],[0,1.082,.46,-.34],
  [-.234,1.899,-.079,-.5],[-.151,.796,.217,-.27],[0,1.451,.831,-.382],
  [-.297,1.4,.15,-.28],[-.254,1.29,-.247,-.3],[0,.999,.218,-.42],
  [0,1.749,-.218,-.465],[-.198,.921,.068,-.309],[-.061,1.548,.848,-.32],
  [-.201,1.186,-.332,-.37],[0,1.152,.18,-.34],[-.207,1.184,.221,-.33],
  [0,1.855,.744,-.519],[0,1.358,.111,-.352],[-.222,1.029,.053,-.32],
  [0,1.438,.522,-.43],[-.214,1.035,.13,-.313]
]
function view(name) {
  state.view=name
  inside=name==='driver'
  framing=null
  measured=false
  offset.set(0,0,0)
  zoom=1
  ;[yaw,pitch]=({
    garage:[-.855,.333],driver:[0,0],side:[-pi/2,.016],rear:[pi,.124],
    roof:[0,pi/2-.0001],ramp:[-2.52,-.527],under:[-pi/2,-pi/2+.0001]
  })[name]
  all('#views button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view===name)))
  if(inside && !dock.hidden && width<=740) toggleDock(false)
  state.pan=false; pressed('pan',false)
  bookmark()
  update()
}
function fitCamera(arm) {
  // Fit named views once per pose. The rollers and suspension should move
  // inside a steady frame, and the user can still pan or zoom past the fit.
  if(measured && framing) return
  const stamp=[yaw,pitch,...ctrls.map((_,i)=>frame[92+3*i])].join(',')
  if(framing?.stamp===stamp) return
  const {left,right,top,bottom}=car.silhouette(camera)
  const focal=Math.min(
    .9*available/(right-left), .93*headspace/(bottom-top),
    arm*height/(state.view==='rear'?2.38:3.12),
    arm*available/(state.view==='garage'?4.08:2.92))
  framing={stamp,focal,x:(left+right)*focal/2,y:(top+bottom)*focal/2}
}
function reframe() {
  const k=car.id
  camera.aspect=width/height
  if(inside) {
    const [x,y,z,look]=eye[k]
    camera.position.set(x,y,z).applyQuaternion(car.body.quaternion).add(car.body.position)
    camera.quaternion.copy(car.body.quaternion).multiply(new T.Quaternion().setFromEuler(new T.Euler(
      clamp(look+pitch,-1.54,1.54),yaw,0,'YXZ')))
    camera.fov=clamp(([9,15].includes(k)?78:67)/zoom,23,108)
    camera.setViewOffset(width,height,width/2-centreX,height/2-centreY,width,height)
  } else {
    const raised=measured||state.view==='under'?0:frame[19]
    target.set(0,heights[k]+.2*raised,0).add(offset)
    const arm=5.56+.58*raised
    camera.position.set(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),
                        -Math.cos(yaw)*Math.cos(pitch)).multiplyScalar(arm).add(target)
    camera.lookAt(target)
    camera.updateMatrixWorld()
    fitCamera(arm)
    camera.fov=2*Math.atan(height/(2*framing.focal*zoom))*180/pi
    camera.setViewOffset(width,height,width/2-centreX+framing.x,height/2-centreY+framing.y,width,height)
  }
  camera.updateProjectionMatrix()
  camera.updateMatrixWorld()
  if(room) room.room.visible=!state.isolate&&(inside||pitch>-.055)
}
function magnify(amount) {
  zoom=clamp(zoom*amount,inside?.69:.64,inside?2.85:7.8)
  update()
}
function move(dx,dy,pan) {
  if(!pan||inside) {
    yaw+=dx*.008
    pitch=clamp(pitch+dy*.007,-1.57069,1.57069)
  } else {
    const ratio=camera.position.distanceTo(target)*2*Math.tan(camera.fov*pi/360)/height
    offset.addScaledVector(tmp.setFromMatrixColumn(camera.matrixWorld,0),-dx*ratio)
    offset.addScaledVector(tmp.setFromMatrixColumn(camera.matrixWorld,1),dy*ratio).clampLength(0,3.3)
    measured=true
  }
  update()
}
function selectTab(name) {
  state.tab=name
  for (const tab of ['panels','road']) {
    $(tab).hidden=tab!==name
    pressed(tab+'Tab',name===tab)
  }
  resize()
}
function selectPart(index) {
  if(!ctrls.length) return
  state.active=(index+ctrls.length)%ctrls.length
  ctrls.forEach((b,j)=>b.setAttribute('aria-current',String(j===state.active)))
  $('partName').textContent=car.model.joints[state.active].name
  update()
}
function aimPanel(i,t,snap=false) {
  if (!car || i<0 || i>=ctrls.length) return
  sim.panel(i,t,snap)
  state.targets[i]=t
  ctrls[i].setAttribute('aria-pressed',String(t>.001))
  $('all').textContent=state.targets.every(v=>v>0)?'Close all':'Open all'
  if(!snap) bookmark()
  update(1.1)
}
function togglePart(i) {
  selectPart(i)
  aimPanel(i,state.targets[i]>0?0:1)
}
function everything(){
  const target=state.targets.every(v=>v>0)?0:1
  ctrls.forEach((_,i)=>aimPanel(i,target))
}
function newControls() {
  const leaves=car.model.joints.filter(j=>!j.ratio)
  $('parts').replaceChildren()
  ctrls=leaves.map((j,i)=>{
    const b=document.createElement('button')
    b.type='button'; b.dataset.part=i
    b.textContent=j.name
    b.setAttribute('aria-pressed','false')
    b.appendChild(document.createElement('i'))
    b.onclick=()=>togglePart(i)
    $('parts').appendChild(b)
    return b
  })
  state.targets=leaves.map(()=>0)
  $('all').textContent='Open all'
  selectPart(0)
  $('name').textContent=car.model.name
  document.title=car.model.name+' · Floor It! Garage'
  $('count').textContent=String(car.id+1).padStart(2,'0')+' / '+cars.length
  $('car').value=car.model.key
  horn?.pause()
  horn=new Audio(car.model.horn)
  horn.volume=.45
}
function style() {
  car?.style(state.clay,state.hidden)
  pressed('clay',state.clay)
  pressed('tyres',state.hidden)
  pressed('room',state.isolate)
  update()
}
function change(name) {
  state[name]=!state[name]
  if(name==='lamps') pressed('lights',state.lamps)
  if(name==='dusk') pressed('night',state.dusk)
  for (const key of ['firm','run','pan','brake']) pressed(key,state[key])
  $('run').querySelector('span').textContent=state.run?'Stop rollers':'Run rollers'
  style()
  bookmark()
  update(1.7)
}
function reset() {
  if(!car) return
  for(const key of ['lamps','dusk','run','firm','pan','clay','hidden','isolate','brake']) if(state[key]) change(key)
  state.gas=false; state.hold=false; state.wheel=3
  sim.mount(car.id,false,false)
  newControls(); selectTab('panels'); view('garage'); style()
  update(1.2)
}
function raise(corner) {
  if(!car) return
  state.wheel=corner
  state.hold=true
  sim.lift(corner)
  all('#corners button').forEach((b,i)=>b.classList.toggle('held',i===corner))
  update(2.4)
}
function drop(){
  state.hold=false
  all('#corners button').forEach(b=>b.classList.remove('held'))
  update(1.9)
}
function playHorn() {
  if(!horn) return
  horn.currentTime=0
  horn.play().catch(()=>message('Allow audio to hear the horn'))
}
function controls() {
  const stroke=Math.round(frame[92+3*state.active]*100)
  $('fraction').textContent=stroke+'%'
  if(!$('travel').matches(':active')) $('travel').value=stroke
  if(state.tab==='road') {
    $('speed').textContent=frame[8]>.005?(frame[8]*3.6).toFixed(1)+' km/h':'Stopped'
    for(let i=0;i<4;i++){
      const n=clamp(frame[28+18*i]*445,-50,50)
      const bar=meters[i]
      bar.style.setProperty('--start',Math.min(50,50+n)+'%')
      bar.style.setProperty('--range',Math.abs(n)+'%')
    }
  }
}
function paint(now) {
  requestAnimationFrame(paint)
  if(!car || !width || document.hidden) {last=now;return}
  const dt=last?Math.min(.25,(now-last)/1000):0
  last=now
  if(keys.size) {
    const horiz=Number(keys.has('d'))-Number(keys.has('a'))
    const vert=Number(keys.has('w'))-Number(keys.has('s'))
    move(horiz*dt*240,vert*dt*182,false)
  }
  if(!dirty && now>animateTo && !state.hold && !state.gas && !state.run) return
  dirty=false
  fraction+=120*dt
  const steps=Math.floor(fraction)
  fraction-=steps
  const ptr=sim.advance(steps,state.run||state.gas,state.hold,state.firm,state.lamps,state.dusk)
  frame=new Float32Array(sim.memory.buffer,ptr,110)
  // Keep the last frame exact even on a slow GPU or after a background tab.
  if(state.targets.some((goal,i)=>Math.abs(goal-frame[92+3*i])>.00001)
     || Math.abs(frame[4]-Number(state.lamps))>.00001
     || Math.abs(frame[6]-Number(state.dusk))>.00001
     || (!state.hold && frame[27+18*state.wheel]>.0001)
     || (!state.gas && !state.run && (frame[8]>.0001 || frame[5]>.0001))) dirty=true
  car.pose(frame,room,state.brake)
  reframe()
  illuminate()
  controls()
  renderer.render(scene,camera)
  document.documentElement.dataset.loaded=car.model.key
}
async function load(id,link) {
  id=(id+cars.length)%cars.length
  selected=id
  const stamp=++requestId
  const model=cars[id]
  $('status').textContent='Loading '+model.name+'…'
  $('status').hidden=false
  const root=await read(model.key)
  if(stamp!==requestId) {
    if(selected!==id && root!==car?.root) release(root)
    return
  }
  const next=bind(root,id)
  car?.dispose()
  scene.add(root)
  car=next
  drop()
  state.wheel=3
  newControls()
  if(link) {
    const [name,...flags]=link
    view(all('#views button').some(b=>b.dataset.view===name)?name:'garage')
    for(const [flag,key] of Object.entries(switches)) {
      if(state[key]!==flags.includes(flag)) change(key)
    }
    selectTab(state.brake?'road':'panels')
  }
  sim.mount(id,state.lamps,state.dusk)
  if(link) {
    const stops=link.find(s=>/^p\d{1,3}(-\d{1,3}){0,5}$/.test(s))
    if(stops) {
      const pose=stops.slice(1).split('-').map(Number)
      pose.forEach((v,i)=>aimPanel(i,Math.min(v,100)/100,true))
      const moving=pose.findIndex(v=>v>0 && v<100)
      if(moving>=0 && moving<ctrls.length) selectPart(moving)
    }
  }
  style()
  measured=false
  offset.set(0,0,0)
  $('status').hidden=true
  document.documentElement.dataset.loaded=''
  bookmark()
  resize()
  update(1.15)
}
function choose(index,link){
  if(sim) load(index,link).catch(fail)
}
// A bookmark restores a repeatable inspection, without recording a running
// motor or every movement of the mouse. Existing links such as #tango work.
const switches={dusk:'dusk',lights:'lamps',brake:'brake',clay:'clay',wells:'hidden',isolate:'isolate'}
let queued=false, localHash=''
function bookmark(){
  if(!car || queued) return
  queued=true
  queueMicrotask(()=>{
    queued=false
    if(car.id!==selected) return
    const parts=[car.model.key,state.view]
    for(const [flag,key] of Object.entries(switches)) if(state[key]) parts.push(flag)
    if(state.targets.some(v=>v>0)) parts.push('p'+state.targets.map(v=>Math.round(100*v)).join('-'))
    if(parts.length===2 && state.view==='garage') parts.pop()
    const hash='#'+parts.join('/')
    if(location.hash===hash) return
    try {history.replaceState(null,'',hash)}
    catch {localHash=hash; location.replace(hash)}
  })
}
function fromLink(){
  if(localHash && localHash===location.hash){ localHash=''; return }
  const [key,...link]=location.hash.slice(1).split('/')
  const index=cars.findIndex(c=>c.key===key)
  choose(index<0?1:index,link)
}
const pointers=new Map()
function hit(x,y) {
  if(!car) return null
  mouse.set(x/width*2-1,1-y/height*2)
  ray.setFromCamera(mouse,camera)
  const hits=ray.intersectObject(car.root,true)
  for(const entry of hits) {
    let n=entry.object,index=-1,shown=true
    for(;n;n=n.parent) {
      if(!n.visible) shown=false
      if(n.userData.panel!==undefined) index=n.userData.panel
    }
    if(!shown || (index<0 && entry.object.material.transparent)) continue
    return {index,point:entry.point}
  }
  return null
}
function hideTip() {
  $('tooltip').hidden=true
  canvas.style.cursor=''
  hover=-1
}
function hint(e) {
  if(!car || e.pointerType==='touch') return
  const i=hit(e.clientX,e.clientY)?.index??-1
  if(i<0){ hideTip();return }
  hover=i
  const tip=$('tooltip')
  tip.textContent=car.model.joints[i].name
  tip.hidden=false
  tip.style.left=Math.max(8,Math.min(e.clientX+17,width-tip.offsetWidth-8))+'px'
  tip.style.top=Math.max(8,Math.min(e.clientY+15,height-tip.offsetHeight-8))+'px'
  canvas.style.cursor='pointer'
}
function pointerControls() {
  canvas.oncontextmenu=e=>e.preventDefault()
  canvas.onwheel=e=>{
    e.preventDefault()
    const amount=clamp(e.deltaY*(e.deltaMode?20:1),-180,180)
    magnify(Math.exp(-amount*(e.ctrlKey?.009:.0018)))
  }
  canvas.onpointerdown=e=>{
    canvas.focus({preventScroll:true})
    hideTip()
    canvas.setPointerCapture(e.pointerId)
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,origin:[e.clientX,e.clientY],pan:e.button!==0})
    moved=pointers.size>1
    canvas.classList.add('dragging')
  }
  canvas.onpointermove=e=>{
    const point=pointers.get(e.pointerId)
    if(!point) {if(!pointers.size) hint(e);return}
    const dx=e.clientX-point.x,dy=e.clientY-point.y
    const [x,y]=point.origin
    if(Math.hypot(e.clientX-x,e.clientY-y)>4) moved=true
    if(pointers.size===2) {
      const other=[...pointers.values()].find(p=>p!==point)
      const before=Math.hypot(point.x-other.x,point.y-other.y)
      const after=Math.hypot(e.clientX-other.x,e.clientY-other.y)
      if(before>8 && after>8) magnify(after/before)
      move(dx/2,dy/2,true)
    } else if(moved) move(dx,dy,point.pan||state.pan)
    point.x=e.clientX; point.y=e.clientY
  }
  canvas.onpointerleave=hideTip
  canvas.onpointercancel=canvas.onpointerup=e=>{
    const point=pointers.get(e.pointerId)
    if(!point) return
    pointers.delete(e.pointerId)
    if(pointers.size) return
    canvas.classList.remove('dragging')
    if(moved||point.pan||e.type==='pointercancel') return
    const pick=hit(e.clientX,e.clientY)
    if(!pick) return
    if(e.detail>1) return
    const now=performance.now()
    const last=pointTimer
    if(last && now-last.time<260 && Math.hypot(last.x-e.clientX,last.y-e.clientY)<16) {
      clearTimeout(last.timer); pointTimer=null
      if(!inside) {
        offset.copy(pick.point).sub(tmp.set(0,heights[car.id],0))
        if(framing) framing.x=framing.y=0
        zoom=Math.min(6,zoom*1.95)
        measured=true; update()
      }
    } else {
      const owner=car
      const timer=setTimeout(()=>{
        if(car!==owner || pick.index<0) return
        togglePart(pick.index)
        if(state.tab==='road') selectTab('panels')
        hideTip()
      },260)
      pointTimer={timer,time:now,x:e.clientX,y:e.clientY}
    }
  }
}
function connect() {
  const selector=$('car')
  for(const model of cars) selector.add(new Option(model.name,model.key))
  selector.onchange=()=>{choose(selector.selectedIndex);selector.blur()}
  $('prev').onclick=()=>choose(selected-1)
  $('next').onclick=()=>choose(selected+1)
  window.addEventListener('hashchange',fromLink)
  for(const name of ['panels','road']) $(name+'Tab').onclick=()=>selectTab(name)
  for(const [id,key] of Object.entries({lights:'lamps',night:'dusk',firm:'firm',pan:'pan',clay:'clay',
    tyres:'hidden',room:'isolate',run:'run',brake:'brake'})) $(id).onclick=()=>change(key)
  $('tools').onclick=()=>toggleDock(dock.hidden)
  $('all').onclick=everything
  $('travel').oninput=e=>aimPanel(state.active,Number(e.target.value)/100,true)
  $('travel').onchange=bookmark
  $('plus').onclick=()=>magnify(1.3)
  $('minus').onclick=()=>magnify(1/1.3)
  $('reset').onclick=reset
  $('horn').onclick=playHorn
  $('help').onclick=()=>$('instructions').showModal()
  $('dismiss').onclick=()=>$('instructions').close()
  $('instructions').onclick=e=>{if(e.target===$('instructions')) $('instructions').close()}
  all('#views button').forEach(b=>b.onclick=()=>view(b.dataset.view))
  all('#corners button').forEach((b,i)=>{
    b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);raise(i)}
    b.onpointerup=b.onpointercancel=drop
    b.onclick=e=>{if(e.detail===0 && !e.pointerType){raise(i);drop()}}
    b.oncontextmenu=e=>e.preventDefault()
  })
  for(const key of ['FL','FR','RL','RR']) {
    const label=document.createElement('label')
    label.textContent=key
    const bar=document.createElement('i')
    label.appendChild(bar)
    $('meters').appendChild(label)
    meters.push(bar)
  }
  const shortcuts={
    q:()=>choose(selected-1),e:()=>choose(selected+1),
    k:()=>{selectTab('road');change('brake')},
    h:()=>change('lamps'),v:()=>change('dusk'),c:()=>view(inside?'garage':'driver'),
    i:()=>toggleDock(dock.hidden),j:()=>change('isolate'),m:()=>change('clay'),
    t:()=>change('hidden'),r:reset,b:everything,f:playHorn,'?':()=>$('help').click(),
    arrowleft:()=>selectPart(state.active-1),arrowright:()=>selectPart(state.active+1),
    arrowup:()=>aimPanel(state.active,1),arrowdown:()=>aimPanel(state.active,0),
    ' ':()=>{state.gas=true;update()},g:()=>raise((state.wheel+1)%4),
    shift:()=>change('firm'),'=':()=>magnify(1.2),'+':()=>magnify(1.2),'-':()=>magnify(1/1.2)
  }
  window.addEventListener('keydown',e=>{
    if(!car||$('instructions').open||e.metaKey||e.altKey||e.ctrlKey) return
    const key=e.key.toLowerCase()
    if(e.target.matches('select,input') && (key.startsWith('arrow')||key===' ')) return
    if(key===' ' && e.target.matches('button:focus-visible')) return
    if(['w','a','s','d'].includes(key)) keys.add(key)
    if(key==='escape') {if(inside)view('garage');else toggleDock(false)}
    if(!Object.hasOwn(shortcuts,key)) return
    e.preventDefault()
    if(!e.repeat || ['-','+','='].includes(key)) shortcuts[key]()
  })
  window.addEventListener('keyup',e=>{
    keys.delete(e.key.toLowerCase())
    if(e.key===' '){state.gas=false;update(2)}
    if(e.key.toLowerCase()==='g')drop()
  })
  window.addEventListener('blur',()=>{keys.clear();state.gas=false;drop();hideTip()})
  pointerControls()
}
async function start() {
  setup()
  if(width<=740||height<520) toggleDock(false)
  connect()
  sim=await simulator()
  view('garage')
  fromLink()
  requestAnimationFrame(paint)
  room=await workroom()
  scene.add(room.room)
  update(.6)
  document.documentElement.dataset.bench='ready'
}
start().catch(fail)
