(()=>{
"use strict";
const $=id=>document.getElementById(id);
const db=JSON.parse($("manifest").textContent);
const names=["race","cars","house","album"];
const mixes=db.stems.map(()=>({gain:1,solo:false,mute:false}));
const store={
 read:(key,fallback)=>{try{return JSON.parse(localStorage.getItem("floor.it/audio/"+key))??fallback}catch{return fallback}},
 write:(key,value)=>{try{localStorage.setItem("floor.it/audio/"+key,JSON.stringify(value))}catch{}}
};
const theme=$("theme");
function scheme(){
 document.documentElement.style.colorScheme=theme.value==="auto"?"light dark":theme.value;
 store.write("theme",theme.value);
}
theme.value=store.read("theme","auto");scheme();theme.onchange=scheme;
const mode=()=>names.includes(location.hash.slice(1).split("/")[0])?location.hash.slice(1).split("/")[0]:"race";
const format=sec=>Math.floor(sec/60)+":"+String(Math.floor(sec%60)).padStart(2,"0");
const length=sec=>sec<10?sec.toFixed(2)+" s":format(sec);
const group=(key)=>db.cars.concat(db.house).find(q=>q[0]===key);
const make=(tag,cls,label)=>{
 const el=document.createElement(tag);if(cls)el.className=cls;if(label!=null)el.textContent=label;return el;
};
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
function validMix(){
 const data=store.read("mix",[]);
 return Array.isArray(data)&&data.length===6&&data.every(m=>m&&Number.isFinite(m.gain)&&m.gain<=1&&m.gain>=0&&typeof m.solo==="boolean"&&typeof m.mute==="boolean")?data:null;
}
validMix()?.forEach((m,j)=>Object.assign(mixes[j],m));
let ctx=null;
let now="race", bank="", chosen=null, duration=0, repeat=false;
let begun=0, revision=0, offset=0, playing=false, loading=false;
let parts=[],paintKey="",bufs=[],taps=[],requests=new Map();
const say=text=>$("message").textContent=text;
function media(s){
 const txt=$("sound"+s.id).textContent;
 if(Uint8Array.fromBase64)return Uint8Array.fromBase64(txt);
 const data=atob(txt),arr=new Uint8Array(data.length);
 for(let i=0;i<arr.length;i++)arr[i]=data.charCodeAt(i);
 return arr;
}
function clock(){
 if(!playing||!ctx)return offset;
 const sec=Math.max(0,ctx.currentTime-begun);
 return repeat?sec%duration:Math.min(sec,duration);
}
function stopNodes(){
 for(const n of taps){
  n.source.onended=null;
  n.gain.gain.cancelScheduledValues(ctx.currentTime);
  n.gain.gain.setTargetAtTime(0,ctx.currentTime,.004);
  n.source.stop(ctx.currentTime+.021);
 }
 taps=[];
}
function pause(at=clock()){
 revision++;
 offset=at;
 stopNodes();
 playing=loading=false;
 transport();
}
function transport(){
 const live=playing||loading;
 $("play").classList.toggle("busy",live);
 $("play").querySelector("strong").textContent=loading?"Cancel":playing?"Pause":"Play";
 $("repeat").setAttribute("aria-pressed",repeat);
 $("seek").max=duration;
 $("duration").textContent=length(duration);
 tick();
}
function gain(i){
 if(now!=="race")return now==="album"?.878:.619;
 const p=mixes[i];
 return ((mixes.some(m=>m.solo)&&!p.solo)||p.mute)?0:p.gain;
}
function levels(){
 const alone=mixes.some(m=>m.solo);
 document.querySelectorAll(".strip").forEach((row,i)=>{
  const m=mixes[i];
  row.dataset.off=(alone&&!m.solo)||m.mute||m.gain===0;
  row.querySelector("input").value=Math.round(m.gain*100);
  row.querySelector("output").value=Math.round(m.gain*100)+"%";
  for(const key of ["solo","mute"])row.querySelector("."+key).setAttribute("aria-pressed",m[key]);
 });
 taps.forEach((tap,i)=>tap.gain.gain.setTargetAtTime(gain(i),ctx.currentTime,.009));
 store.write("mix",mixes);
}
async function start(at=offset){
 pause(at);
 const stamp=revision;
 if(!ctx)ctx=new AudioContext({sampleRate:48000});
 loading=true;
 transport();say("");
 try{
  if(ctx.state!=="running")await ctx.resume();
  const data=await Promise.all(parts.map(s=>{
   if(!requests.has(s.id)){
    const p=ctx.decodeAudioData(media(s).buffer);
    requests.set(s.id,p);
   }
   return requests.get(s.id);
  }));
  if(stamp!==revision)return;
  bufs=data;
  if(data.some(d=>d.length!==data[0].length))throw new Error("Track lengths differ");
  duration=data[0].duration;
  if(at>=duration-.002)at=0;
  
  taps=data.map((buf,i)=>{
   const source=ctx.createBufferSource(),node=ctx.createGain();
   source.buffer=buf;source.loop=repeat;node.gain.value=gain(i);
   source.connect(node).connect(ctx.destination);
   return {source,gain:node};
  });
  const t=ctx.currentTime+.026;
  begun=t-at;
  taps.forEach(v=>v.source.start(t,at));
  taps[0].source.onended=()=>{
   if(stamp!==revision)return;
   pause(0);
   if(now==="album"&&!repeat){
     const idx=db.album.indexOf(chosen);
     if(idx+1<db.album.length)choose(db.album[idx+1],true);
   }
  };
  loading=false;
  playing=true;
  transport();
 }catch(e){
  if(stamp!==revision)return;
  pause(0);requests.clear();
  say("This recording could not play. Try Play again or save the file.");
 }
}
const toggle=()=>playing||loading?pause():start();
$("play").onclick=toggle;
$("start").onclick=()=>start(0);
$("repeat").onclick=()=>{
 const pos=clock();repeat=!repeat;
 if(playing)start(pos);else transport();
};
document.addEventListener("keydown",ev=>{
 if(ev.key==="Escape"){pause(0);return}
 if(ev.code==="Space"&&!ev.repeat&&!/^(INPUT|BUTTON|SELECT|A)$/.test(ev.target.tagName)){
  ev.preventDefault();toggle();
 }
});
let seeking=false;
$("seek").oninput=()=>{
 if(!seeking)seeking=playing||loading;
 pause(Number($("seek").value));
};
$("seek").onchange=()=>{
 if(seeking)start();seeking=false;
};
function tick(){
 const t=clock(),v=clamp(duration>0?t/duration:0,0,1);
 $("line").style.left=(100*v)+"%";
 $("seek").value=t;
 $("seek").setAttribute("aria-valuetext",format(t)+" of "+length(duration));
 $("clock").textContent=duration<10?t.toFixed(2)+" s":format(t);
 const shape=chosen?.wave||db.wave;
 let key=(chosen?.id??"mix")+"-"+Math.floor(v*1024);
 if(key===paintKey)return;
 paintKey=key;
 const g=$("wave").getContext("2d"),w=g.canvas.width,h=g.canvas.height;
 g.clearRect(0,0,w,h);
 for(let i=0;i<shape.length;i++){
    const bar=Math.max(2,shape[i]*.78);
    g.fillStyle=i/shape.length<v?"#ffc352":"#85d5d3";
    g.fillRect(i*w/shape.length,(h-bar)*.5,w/shape.length,bar);
 }
}
function draw(){if(playing)tick();requestAnimationFrame(draw)}
requestAnimationFrame(draw);
function download(blob,name){
 const link=make("a");link.download=name;
 link.href=URL.createObjectURL(blob);link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),40000);
}
function printMix(data,gains){
 const sr=data[0].sampleRate,len=data[0].length;
 const bin=new ArrayBuffer(44+len*4),d=new DataView(bin);
 const text=(at,s)=>[...s].forEach((ch,i)=>d.setUint8(at+i,ch.charCodeAt(0)));
 text(0,"RIFF");d.setUint32(4,36+len*4,true);text(8,"WAVEfmt ");
 d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,2,true);
 d.setUint32(24,sr,true);d.setUint32(28,sr*4,true);d.setUint16(32,4,true);
 d.setUint16(34,16,true);text(36,"data");d.setUint32(40,len*4,true);
 for(let c=0;c<2;c++){
  const src=data.map(b=>b.getChannelData(c));
  for(let i=0;i<len;i++){
   let x=0;
   for(let j=0;j<src.length;j++)x+=src[j][i]*gains[j];
   d.setInt16(44+4*i+c*2,clamp(Math.round(x*32768),-32768,32767),true);
  }
 }
 return new Blob([bin],{type:"audio/wav"});
}
$("save").onclick=async()=>{
 if(now!=="race"){
  const type=now==="album"?"audio/mpeg":"audio/wav";
  download(new Blob([media(chosen)],{type}),chosen.filename);return;
 }
 const current=db.stems.map((_,i)=>gain(i));
 if(!current.some(x=>x>0)){say("All six channels are silent. Unmute a channel or reset the mix.");return}
 $("save").disabled=true;
 say("Preparing your mix…");
 try{
   const pass=new OfflineAudioContext(2,128,48000);
   const buffers=bufs.length===6&&bufs[0].sampleRate===48000?bufs:await Promise.all(db.stems.map(s=>pass.decodeAudioData(media(s).buffer)));
   download(printMix(buffers,current),"Floor It - My race mix.wav");
   say("");
 }catch{say("The file could not be made. Try resetting the mix.")}
 finally{$("save").disabled=false}
};

function strips(){
 $("list").replaceChildren(...db.stems.map((s,i)=>{
  const row=make("div","strip"),name=make("div","channel"),buttons=make("div","buttons");
  const level=make("input");level.type="range";level.min=0;level.max=100;level.step=1;
  level.setAttribute("aria-label",s.name+" level");level.id="level"+i;
  const reading=make("output");reading.setAttribute("for",level.id);
  name.append(make("b",null,s.name),make("span",null,s.detail));
  level.oninput=()=>{mixes[i].gain=Number(level.value)*.01;levels();say("")};
  for(const [text,key] of [["Solo","solo"],["Mute","mute"]]){
   const b=make("button",key,text);b.setAttribute("aria-label",text+" "+s.name);
   b.onclick=()=>{
    mixes[i][key]=!mixes[i][key];
    if(mixes[i][key])mixes[i][key==="solo"?"mute":"solo"]=false;
    levels();say("");
   };
   buttons.append(b);
  }
  row.append(name,level,reading,buttons);return row;
 }));
 levels();
}
$("reset").onclick=()=>{mixes.forEach(m=>Object.assign(m,{gain:1,solo:false,mute:false}));levels();say("")};
function address(){
 const bits=[now];
 if(bank)bits.push(bank);
 if(chosen)bits.push(chosen.id);
 try{history.replaceState(null,"","#"+bits.join("/"))}catch{}
}
function choose(s,listen=false,remember=true){
 seeking=false;pause(0);requests.clear();bufs=[];
 chosen=s;
 parts=s?[s]:db.stems;
 duration=parts[0].sec;
 repeat=s?s.loop||false:true;
 const al=now==="album",race=now==="race",toy=now==="cars";
 const name=race?"Pillow Fort":s.name;
 const item=group(bank);
 const cover=race?"duo":al?s.key:toy?bank:bank==="air"?db.album[db.clips.filter(q=>q.bank==="air").indexOf(s)+1].key:"minutes";
 $("photo").src=db.art[cover];
 $("source").textContent=race?"Button  +  Special Delivery":al?s.where:item[1];
 $("format").textContent=race?"Two players":al?s.bpm+" BPM":s.loop?"Loop":"One shot";
 $("title").textContent=name;
 $("title").style.fontSize=name.length>32?"1.55rem":"";
 $("desc").textContent=race?"Rev on the grid, boost past the books and listen for the cat. The six channels play in sync.":al?s.detail:item[2];
 $("save").textContent=al?"Save MP3":"Save WAV";
 say("");
 document.querySelectorAll(".item").forEach(row=>row.setAttribute("aria-pressed",Number(row.dataset.id)===chosen?.id));
 transport();
 if(remember)address();
 if(listen)start(0);
}
function options(){
 return now==="album"?db.album:db.clips.filter(q=>q.bank===bank);
}
function rows(){
 const box=$("list"),items=options(),term=$("search").value.trim().toLowerCase();
 box.replaceChildren();
 items.forEach((s,i)=>{
  const album=now==="album";
  const detail=album?s.where:((s.extra?s.extra+" · ":"")+(s.loop?"Loop":"One shot"));
  if(![s.name,detail,s.filename].join(" ").toLowerCase().includes(term))return;
  const row=make("button","item");
  const id=String(i+1).padStart(2,"0");
  row.dataset.id=s.id;
  row.setAttribute("aria-pressed",s===chosen);
  const number=make("span","num",id);
  const timing=make("span",null,length(s.sec));timing.dataset.sec="";
  row.append(number);
  if(album){
   const img=make("img");img.src=db.art[s.key];img.alt="";row.append(img);
  }
  const main=make("span");
  main.append(make("b",null,s.name),make("span","detail",detail));
  row.append(main,timing);
  row.onclick=()=>s===chosen?toggle():choose(s,true);
  box.append(row);
 });
 if(!box.children.length){
  const empty=make("div",null,"No sounds match. ");empty.id="empty";
  const clear=make("button",null,"Clear search");clear.onclick=()=>{$("search").value="";rows();$("search").focus()};
  empty.append(clear);box.append(empty);
 }
}
function swap(key,requested){
 bank=key;$("search").value="";
 if(key)$(now==="cars"?"toys":"rooms").value=key;
 const items=options();
 choose(items.find(s=>s.id===requested)||items[0],false,false);
 rows();
}
for(const [ctrl,banks] of [["toys",db.cars],["rooms",db.house]]){
 for(const [key,name] of banks)$(ctrl).add(new Option(name,key));
 $(ctrl).onchange=()=>{
  store.write(now,$(ctrl).value);
  swap($(ctrl).value);address();
 };
}
$("search").oninput=rows;
function show(){
 now=mode();bank="";
 const [_,name,id]=location.hash.slice(1).split("/");
 const race=now==="race",toy=now==="cars",album=now==="album",house=now==="house";
 const menu={
  race:["Pillow Fort   /   01","Mix the race","Listen to one channel with Solo. Add others to hear them together, or use Mute to leave a sound out.","Recorded in Thrum at 48 kHz. Save WAV prints this mix, including the current levels, solos and mutes."],
  cars:["Under the bonnet","Six toys","Pick a car, then play any recording. Repeating sounds keep going until you pause or pick another.","The game blends the four engine speeds as you drive. Each dry recording is available as a WAV."],
  house:["From rug to rapids","The house","Choose a collection and listen for the little things you might miss at full speed.","The room recordings are stereo. The game places the shorter sounds around you."],
  album:["Original soundtrack","Saturday Morning","One tape for the toy box and one for each race. Play a track to listen from there.","The full arrangements play here. The game has shorter edits with a separate rhythm track and melody."]
 }[now];
 document.querySelectorAll("nav a").forEach(a=>a.setAttribute("aria-current",a.hash==="#"+now?"page":"false"));
 ["kicker","heading","instruction","footnote"].forEach((el,i)=>$(el).textContent=menu[i]);
 $("toys").hidden=!toy;$("rooms").hidden=!house;
 $("reset").hidden=!race;$("search").hidden=album||race;
 if(race){
  choose(null,false,false);strips();
 } else {
  const available=toy?db.cars:db.house;
  const selection=[name,store.read(now,null),available[0][0]].find(candidate=>available.some(q=>q[0]===candidate));
  swap(album?"":selection,Number(album?name:id));
 }
}
window.addEventListener("hashchange",show);
show();
})();
