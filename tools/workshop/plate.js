'use strict'
;(()=>{
const $=id=>document.getElementById(id)
const rows=window.FloorToys
const number=n=>n.toLocaleString('en-US')
const root='captures/compare/'
let item,angle,mode,current,view,request=0,flight,playing=false,hidden=false,wire=false,sliced=false
const scripts=new Map()
function load(path) {
  if(scripts.has(path)) return scripts.get(path)
  const promise=new Promise((resolve,reject)=>{
    const s=document.createElement('script')
    s.src=root+path
    s.onload=resolve
    s.onerror=()=>{scripts.delete(path);reject(Error('Missing workshop component'))}
    document.head.appendChild(s)
  })
  scripts.set(path,promise)
  return promise
}
function pick(id,choice) {
  for(const node of $(id).children) node.setAttribute('aria-pressed',String(node.dataset.key===choice))
}
function frame(t,d) {
  const pos=1+Math.round(t/(d||1)*96)
  $('frame').value=pos
  $('count').value=pos+' / 97'
}
function play(go) {
  playing=go
  $('play').textContent=go?'Pause':'Play'
  if(go&&view?.time>=view?.duration) view.seek(0)
  view?.setPlaying(go)
}
function look() {
  $('suspension').setAttribute('aria-pressed',String(hidden))
  $('wire').setAttribute('aria-pressed',String(wire))
  set('cutaway',sliced)
  view?.display({hideBody:hidden,wireframe:wire})
  section()
}
function section() {
  $('section-settings').hidden=!sliced||mode!=='bench'
  const n=$('depth').valueAsNumber
  const side=active('flip')
  $('percent').textContent=n+'%'
  $('depth').setAttribute('aria-valuetext',n+' percent from the '+(side?'right':'left'))
  view?.section(sliced?(side?'-x':'x'):null,n/100)
}
function controls(active) {
  for(const id of ['suspension','cutaway','depth','flip','wire','less','more','home','frame','play','pose','dusk','open']) $(id).disabled=!active
}
async function preview(car) {
  const turn=++request
  const path=car.file
  $('notice').textContent='Loading '+car.name+'…'
  $('notice').hidden=false
  controls(false)
  $('section-settings').hidden=true
  try {
    await Promise.all([load('ui/prop.js'),load(path+'/model.js')])
    if(turn!==request) return
    if(!view) view=new ThrumProps.PropPreview($('model'),{
      onFrame:frame,lightScale:0.018,
      shell(o) {for(let n=o;n;n=n.parent) if(n.name==='Sprung_chassis') return true;return false}
    })
    view.activate(true)
    if(current!==path || flight){
      const bytes=Uint8Array.from(atob(window.toyParts[path]),c=>c.charCodeAt(0))
      flight=view.load(bytes.buffer)
      const details=await flight
      if(turn!==request||!details) return
      flight=null
      if(details.channels!==car.channels || !details.parts || Math.abs(details.duration-4)>0.001) throw Error('Could not verify the animated assembly.')
      current=path
      $('motion').dataset.lights=details.channels
      $('motion').dataset.model=path
    }
    look()
    $('notice').hidden=true
    controls(true)
  } catch(e) {
    if(turn!==request) return
    console.error(e)
    flight=null
    current=null
    $('notice').textContent='The 3D preview could not start. Open Film for the recorded test, or open the GLB in Blender.'
  }
}
function hash(k,m,a){return '#'+[k,m,a].join('/')}
function change(k=item.file,m=mode,a=angle) {
  const next=hash(k,m,a)
  if(location.hash!==next) location.hash=next
}
function slide(){
  $('pictures').style.setProperty('--cut',$('wipe').value+'%')
  $('wipe').setAttribute('aria-valuetext',$('wipe').value+' percent Tripo')
}
function bindGroup(id,select){
  $(id).addEventListener('click',e=>{
    const b=e.target.closest('button[data-key]')
    if(b)select(b.dataset.key)
  })
  $(id).addEventListener('keydown',e=>{
    if(!['ArrowLeft','ArrowUp','ArrowDown','ArrowRight','Home','End'].includes(e.key))return
    const buttons=Array.from($(id).querySelectorAll('button'))
    let k=buttons.indexOf(e.target)
    if(k<0)return
    e.preventDefault()
    const delta=e.key==='ArrowLeft'||e.key==='ArrowUp'?-1:1
    k=e.key==='Home'?0:e.key==='End'?buttons.length-1:(k+delta+buttons.length)%buttons.length
    buttons[k].focus()
    select(buttons[k].dataset.key)
  })
}
let manual=null
const ranges=['steer','roll','FL','FR','RL','RR']
const switches=['lamp','stop']
let doorLevers=[]
let animating
function fitPanels(){
  const panel=$('panels')
  panel.replaceChildren()
  doorLevers=item.limits.joints.filter(j=>!j.ratio).map(({key,name})=>{
    const label=document.createElement('label')
    label.textContent=name
    const input=document.createElement('input')
    input.id='open-'+key
    input.type='range'
    input.min=0
    input.max=100
    input.step=1
    input.value=0
    input.oninput=()=>{cancelAnimationFrame(animating);apply()}
    label.append(input)
    panel.append(label)
    return {input,key}
  })
}
function showState(open) {
  set('open',open)
  const one=doorLevers.length===1
  $('open').textContent=(open?'Close':'Open')+(one?' panel':' all')
}
const active=id=>$(id).getAttribute('aria-pressed')==='true'
const set=(id,yes)=>$(id).setAttribute('aria-pressed',String(yes))
function apply(){
  if(!manual) return
  const pose={}
  for(const key of ranges){
    const value=$(key).valueAsNumber
    pose[key]=(key==='steer'?-1:1)*value/100
    const hint=key==='steer'? (value===0?'straight':value<0?'left':'right')
      :key==='roll'? 'of one turn':value===0?'at rest':value<0?'droop':'compression'
    $(key).setAttribute('aria-valuetext',Math.abs(value)+'% '+hint)
  }
  for(const {input,key} of doorLevers) {
    const value=input.valueAsNumber
    pose[key]=value/100
    input.setAttribute('aria-valuetext',value===0?'closed':value+'% open')
  }
  showState(doorLevers.every(l=>l.input.valueAsNumber===100))
  for(const key of switches)pose[key]=active(key)
  manual.apply(pose)
}
function neutral(){
  cancelAnimationFrame(animating)
  for(const {input} of doorLevers) input.value=0
  for(const key of ranges)$(key).value='0'
  for(const key of switches)set(key,false)
  apply()
}
const clipHint='Drag to orbit. Shift-drag to pan. Pinch or use + and − to zoom. Try frame 31 with the body hidden.'
function manualMode(on){
  if(on){
    play(false)
    manual=manualBench(view,item.limits)
    if(hidden){hidden=false;look()}
    neutral()
  } else {
    cancelAnimationFrame(animating)
    showState(false)
    manual?.release()
    manual=null
  }
  $('pose').textContent=on?'Back to clip':'Pose by hand'
  $('pose').setAttribute('aria-expanded',String(on))
  $('timeline').hidden=!$('motion').hidden?on:true
  $('levers').hidden=!on
  if(on||mode==='bench') $('hint').textContent=on?'Slide each panel to open it. Roll turns the wheels and drives Top Dog’s gears.':clipHint
}
for(const key of ranges)$(key).oninput=apply
for(const key of switches)$(key).onclick=()=>{set(key,!active(key));apply()}
$('neutral').onclick=neutral
$('pose').onclick=()=>manualMode(!manual)
$('open').onclick=()=>{
  if(!manual) manualMode(true)
  if(hidden){hidden=false;look()}
  cancelAnimationFrame(animating)
  const start=performance.now()
  const from=doorLevers.map(({input})=>input.valueAsNumber)
  const end=active('open')?0:100
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches
  function move(now) {
    let t=reduce?1:Math.min(1,Math.max(0,(now-start)/762))
    for(const [i,{input}] of doorLevers.entries()) input.value=from[i]+(end-from[i])*t*t*(3-2*t)
    apply()
    if(t<1) animating=requestAnimationFrame(move)
  }
  move(start)
}
$('dusk').onclick=()=>{
  set('dusk',!active('dusk'))
  view.lighting(active('dusk')?0.24:1)
}

function draw(){
  if(manual)manualMode(false)
  const [toy,kind,camera]=location.hash.slice(1).split('/')
  const old=item
  item=rows.find(q=>q.file===toy)||rows[0]
  mode=['pair','wipe','bench','film'].includes(kind)?kind:'pair'
  angle=['left','top','front','back'].includes(camera)?camera:'left'
  pick('cars',item.file)
  pick('modes',mode)
  pick('views',angle)
  if(item!==old){
    const active=$('cars').querySelector('[aria-pressed=true]')
    if($('cars').scrollWidth>$('cars').clientWidth) $('cars').scrollLeft=active.offsetLeft-$('cars').offsetLeft-5
  }
  $('name').textContent=item.name
  document.title=item.name+' · Floor It!'
  const budget=mode==='bench'||mode==='film'?item.articulated:item.triangles
  $('budget').textContent=number(item.reference)+' → '+number(budget)+' triangles'
  $('saving').textContent=(100-100*budget/item.reference).toFixed(1)+'% fewer'
  const k=item.file
  fitPanels()
  showState(false)
  $('portrait').href='captures/portraits/'+k+'.png'
  $('details').href='captures/details/'+k+'.png'
  $('sheet').href='concepts/turnarounds/'+k+'.png'
  $('sheet').target='_blank'
  $('sheet').rel='noopener'
  for(const [id,path] of [['glb','art/rigged/'+k+'.glb'],['blend','art/blender/rolling/'+k+'.blend']]) {
    $(id).href=path
    $(id).download=path.split('/').pop()
  }
  const stat=mode==='pair'||mode==='wipe'
  play(false)
  $('views').hidden=!stat
  $('pictures').hidden=!stat
  $('mask').hidden=mode!=='wipe'
  $('pictures').classList.toggle('overlay',mode==='wipe')
  $('small').hidden=mode!=='film'
  $('bench-controls').hidden=mode!=='bench'
  $('small').textContent=mode==='film'?'Cycles · 24 fps':'Four-wheel suspension'
  $('motion').hidden=$('timeline').hidden=mode!=='bench'
  $('cinema').hidden=mode!=='film'
  $('section-settings').hidden=true
  $('film').pause()
  if(mode!=='bench'){request++;view?.activate(false)}
  if(stat){
    const title={left:'side',front:'front',back:'rear',top:'top'}[angle]
    for(const [id,part] of [['old','tripo'],['new','rebuilt']]){
      $(id).src=root+k+'/'+part+'-'+angle+'.png'
      $(id).alt=item.name+' '+title+' view, '+(id==='old'?'Tripo reference':'Blender rebuild')
    }
    $('hint').textContent=mode==='wipe'?'Drag the divider or use the arrow keys to compare the two silhouettes.':item.caption
    slide()
  } else if(mode==='bench'){
    $('hint').textContent=clipHint
    preview(item)
  } else {
    $('film').src='captures/bench/'+k+'.mp4'
    $('hint').textContent='A raised strip under the left wheels tips the body. The brake lights come on as the car slows down.'
  }
}
for(const row of rows){
  const button=document.createElement('button')
  button.dataset.key=row.file
  button.style.setProperty('--tone',row.paint)
  const img=document.createElement('img')
  img.src=root+row.file+'/rebuilt-left.png'
  img.alt=''
  button.append(img,document.createTextNode(row.name))
  $('cars').appendChild(button)
}
bindGroup('cars',key=>change(key))
bindGroup('views',key=>change(undefined,undefined,key))
bindGroup('modes',key=>change(undefined,key))
$('wipe').oninput=slide
$('play').onclick=()=>play(!playing)
$('home').onclick=()=>view.reset()
$('less').onclick=()=>view.scaleBy(1/1.26)
$('more').onclick=()=>view.scaleBy(1.26)
$('frame').oninput=()=>{play(false);view.seek(($('frame').valueAsNumber-1)/24)}
$('suspension').onclick=()=>{hidden=!hidden;if(hidden)sliced=false;look()}
$('cutaway').onclick=()=>{sliced=!sliced;if(sliced)hidden=false;look()}
$('depth').oninput=section
$('flip').onclick=()=>{set('flip',!active('flip'));section()}
$('wire').onclick=()=>{wire=!wire;look()}
$('model').onkeydown=e=>{if(e.code==='Space'&&!manual&&!$('play').disabled){e.preventDefault();play(!playing)}}
$('theme').onchange=()=>{
  const theme=$('theme').value
  document.documentElement.style.colorScheme=theme==='system'?'light dark':theme
  try {localStorage.setItem('floor-appearance',theme)}catch{}
}
try{
  const val=localStorage.getItem('floor-appearance')
  if(['system','light','dark'].includes(val)){$('theme').value=val;$('theme').onchange()}
}catch{}
document.addEventListener('visibilitychange',()=>{
  if(document.hidden){play(false);$('film').pause()}
  view?.activate(!document.hidden&&mode==='bench')
})
window.addEventListener('hashchange',draw)
draw()
})()
