'use strict'
// Inspect the actual rigid nodes in the exported GLB. The playing clip owns
// the pose outside the bench. Always restore the captured local transforms
// before handing the model back to the mixer.
window.manualBench=function(view,limits) {
  const {current}=view
  const get=key=>current.getObjectByName(key.replaceAll(' ','_'))
  const fromClip=view.time
  const floor=view.floor.position.y
  function lights(time,label) {
    view.seek(time)
    const head=label==='lamp'
    const fields=[]
    for(const side of ['Left','Right']) {
      const o=get(side+(head?' headlight':' brake')), value=o.intensity
      fields.push(()=>o.intensity=value)
    }
    for(const key of (head?['Headlamps','Raised headlamps']:['Brake lenses'])) {
      const o=get(key)
      if(!o) continue
      const value=o.material.emissive.clone()
      fields.push(()=>o.material.emissive.copy(value))
    }
    const pop=get('Hinged buckets')
    if(head&&pop) {
      const q=pop.quaternion.clone()
      fields.push(()=>pop.quaternion.copy(q))
    }
    return ()=>fields.forEach(f=>f())
  }
  const lamp=[lights(0,'lamp'),lights(limits.lamps,'lamp')]
  const brake=[lights(0,'stop'),lights(limits.lamps,'stop'),lights(limits.brake,'stop')]
  view.seek(0)
  const resetters=[]
  function part(name) {
    const o=get(name)
    if(!o) throw new Error('Part missing '+name)
    const p=o.position.clone(),q=o.quaternion.clone(),s=o.scale.clone()
    resetters.push(()=>{o.position.copy(p);o.quaternion.copy(q);o.scale.copy(s)})
    return {o,p,q,s}
  }
  const xyz=(x,y,z)=>current.position.clone().set(x,y,z)
  const X=xyz(1,0,0),Y=xyz(0,1,0),Z=xyz(0,0,1)
  const joints=limits.joints.map(joint=>({
    ...joint, node:part(joint.name),
    turns:joint.turns.map(t=>({...t,axis:xyz(...t.axis).normalize()}))
  }))
  const wheel=part('Steering wheel')
  const corners=['FL','FR','RL','RR'].map(key=>({
    key, hub:part(key+' hub'), rack:part(key+' knuckle'),
    damper:part(key+' coilover'),arm:part(key+' lower link'),tyre:part(key+' tyre')
  }))
  const wheelbase=corners[2].hub.p.z-corners[0].hub.p.z
  const neutral=()=>{
    for(const reset of resetters) reset()
    view.floor.position.y=floor
    lamp[0]()
    brake[0]()
  }
  function apply(settings) {
    neutral()
    const {steer,roll}=settings
    for(const {node:{o,q},key,ratio,turns} of joints) {
      for(const {axis,start,end,radians} of turns) {
        let t=Math.max(0,Math.min(1,((settings[key]||0)-start)/(end-start)))
        if(turns.length>1) t=t*t*(3-2*t)
        const angle=ratio?roll*2*Math.PI*ratio:t*radians
        o.quaternion.multiply(q.clone().setFromAxisAngle(axis,angle))
      }
    }
    const turn=Math.tan(steer*limits.steer)
    let low=0
    wheel.o.quaternion.copy(wheel.q).multiply(wheel.q.clone().setFromAxisAngle(Z,-1.83*steer))
    const stroke=key=>settings[key]*(settings[key]<0?limits.drop:limits.up)
    for(const {key,hub,rack,damper,arm,tyre} of corners) {
      const move=stroke(key)
      const rise=stroke(key[0]+'R')-stroke(key[0]+'L')
      const lean=limits.camber*Math.atan(rise/(2*Math.abs(hub.p.x)))
      const side=Math.sign(hub.p.x)
      hub.o.position.y=hub.p.y+move
      hub.o.quaternion.setFromAxisAngle(Z,lean)
      const axle=X.clone().applyQuaternion(hub.o.quaternion).multiplyScalar(side)
      const bottom=hub.o.position.clone().addScaledVector(axle,-limits.pin)
      const top=damper.p.clone().addScaledVector(Y,damper.s.y)
      const strut=top.sub(bottom)
      damper.o.position.copy(bottom)
      damper.o.scale.y=strut.length()
      damper.o.quaternion.setFromUnitVectors(Y,strut.normalize())
      const link=bottom.clone().addScaledVector(axle,.017).sub(arm.p)
      arm.o.scale.x=link.length()
      arm.o.quaternion.setFromUnitVectors(X.clone().multiplyScalar(side),link.normalize()).multiply(arm.q)
      low=Math.min(low,move+hub.p.y*(1-Math.cos(lean))-limits.halfWidth*Math.abs(Math.sin(lean)))
      if(key.startsWith('F')){
        const angle=Math.atan2(turn,1+hub.p.x*turn/wheelbase)
        rack.o.quaternion.setFromAxisAngle(Y,angle)
      }
      tyre.o.quaternion.setFromAxisAngle(X,-roll*2*Math.PI*corners[0].hub.p.y/hub.p.y).multiply(tyre.q)
    }
    view.floor.position.y=floor+low*view.pedestal.scale.y
    lamp[Number(settings.lamp)]()
    brake[settings.stop ? 2 : Number(settings.lamp)]()
    view.invalidate()
  }
  // Include swept extents without pulling the lens back and forth during a drag.
  const unframe=view.framePoses([.28,.68,1].map(amount=>()=>{
    const pose={steer:0,roll:0,FL:0,FR:0,RL:0,RR:0,lamp:true,stop:false}
    for(const joint of joints) pose[joint.key]=amount
    apply(pose)
  }))
  function release() {
    unframe()
    neutral()
    view.seek(fromClip)
  }
  return {apply,release}
}
