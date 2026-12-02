import * as THREE from 'three';
import {GLTFLoader} from './vendor/GLTFLoader.js';
const $=id=>document.getElementById(id);
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let rotate=!reduced,explode=1,selectedPart='camera';
$('rotate').setAttribute('aria-pressed',String(rotate));
$('rotate').onclick=()=>{$('rotate').setAttribute('aria-pressed',String(rotate=!rotate))};
$('explode').oninput=e=>{explode=+e.target.value};
document.querySelectorAll('.component').forEach(button=>button.onclick=()=>{
 selectedPart=button.dataset.component;
 document.querySelectorAll('.component').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button))});
});
const white=new THREE.MeshStandardMaterial({color:0xe9e9e5,roughness:.36,metalness:.08});
const pcb=new THREE.MeshStandardMaterial({color:0x203b34,roughness:.6,metalness:.25});
const black=new THREE.MeshStandardMaterial({color:0x13181c,roughness:.4,metalness:.18});
const gold=new THREE.MeshStandardMaterial({color:0xbba674,metalness:.7,roughness:.25});
const silver=new THREE.MeshStandardMaterial({color:0x77828d,metalness:.7,roughness:.3});
const accent=new THREE.MeshStandardMaterial({color:0xf28c28,roughness:.3,emissive:0xf28c28,emissiveIntensity:.1});
function box(parent,size,pos,material){const mesh=new THREE.Mesh(new THREE.BoxGeometry(...size),material);mesh.position.set(...pos);mesh.castShadow=true;mesh.receiveShadow=true;parent.add(mesh);return mesh}
function electronics(){
 const all=new THREE.Group(),battery=new THREE.Group(),compute=new THREE.Group(),cameras=new THREE.Group();
 battery.name='power';compute.name='compute';cameras.name='camera';all.add(battery,compute,cameras);
 box(battery,[.069,.1065,.0135],[0,-.04895,.01645],black);
 box(battery,[.045,.061,.0004],[0,-.048,.0234],new THREE.MeshStandardMaterial({color:0x2d3237}));
 box(battery,[.009,.003,.003],[.014,-.102,.018],silver);
 box(compute,[.085,.056,.0016],[0,-.04,.0325],pcb);
 box(compute,[.015,.015,.0018],[-.006,-.04,.0343],black);
 for(let i=0;i<5;i++)box(compute,[.0015,.02,.008],[-.012+i*.004,-.04,.040],silver);
 box(compute,[.025,.002,.003],[0,-.063,.035],gold);
 for(let i=0;i<12;i++)box(compute,[.001,.001,.0035],[-.026+i*.004,-.064,.037],gold);
 for(let i=0;i<2;i++)box(compute,[.012,.013,.012],[.035,-.028-i*.016,.039],silver);
 for(const side of [-1,1]){
  const cam=new THREE.Group();cam.position.set(side*.024,.024,.0375);
  cam.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),new THREE.Vector3(side*.707,.707,0));
  box(cam,[.025,.024,.0012],[0,0,0],pcb);
  const lens=new THREE.Mesh(new THREE.CylinderGeometry(.0065,.007,.008,32),black);
  lens.rotation.x=Math.PI/2;lens.position.z=.0045;cam.add(lens);
  const glass=new THREE.Mesh(new THREE.CircleGeometry(.0048,32),new THREE.MeshPhysicalMaterial({color:0x09131f,roughness:.08,metalness:.6,clearcoat:1}));
  glass.position.z=.0086;cam.add(glass);cameras.add(cam);
 }
 all.traverse(o=>{if(o.isMesh)o.material=o.material.clone()});
 return {all,battery,compute,cameras};
}
const viewers=[];
function makeViewer(id,interior){
 const canvas=$(id),renderer=new THREE.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'low-power'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.setClearColor(0,0);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1;
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(interior?35:30,1,.01,100);
 camera.position.set(interior?2.8:2.7,interior?2.0:1.75,interior?3.7:3.8);camera.lookAt(0,interior?.5:0,0);
 scene.add(new THREE.HemisphereLight(0xffffff,0x293345,3));
 for(const [color,power,pos] of [[0xffffff,4,[-3,5,4]],[0xd9e4ff,2,[4,1,-2]],[0xffeee1,2,[-3,0,-3]]]){
  const light=new THREE.DirectionalLight(color,power);light.position.set(...pos);scene.add(light);
 }
 const pivot=new THREE.Group();pivot.rotation.y=interior?-.4:-.35;scene.add(pivot);
 const root=new THREE.Group();root.rotation.x=-Math.PI/2;root.scale.setScalar(interior?8:9);pivot.add(root);
 const content=new THREE.Group();content.position.set(0,.026,-.028);root.add(content);
 const parts=electronics();content.add(parts.all);
 let lid,tray,loaded=false;
 new GLTFLoader().load('assets/hauk.glb',gltf=>{
  gltf.scene.traverse(o=>{if(o.isMesh){o.material=white;o.castShadow=true;o.receiveShadow=true}});
  gltf.scene.rotation.x=Math.PI/2;content.add(gltf.scene);lid=gltf.scene.getObjectByName('lid');tray=gltf.scene.getObjectByName('tray');
  loaded=true;if(!interior)$('load-status').classList.add('loaded');
 },undefined,()=>{
  if(!interior){$('hero-view').classList.add('failed');$('load-status').textContent='3D unavailable · product render shown'}
 });
 let dragging=false,lastX=0,lastY=0,pitch=0,visible=true;
 canvas.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture(e.pointerId)});
 canvas.addEventListener('pointermove',e=>{if(!dragging)return;pivot.rotation.y+=(e.clientX-lastX)*.008;pitch=THREE.MathUtils.clamp(pitch+(e.clientY-lastY)*.005,-.5,.5);pivot.rotation.x=pitch;lastX=e.clientX;lastY=e.clientY});
 canvas.addEventListener('pointerup',()=>dragging=false);canvas.addEventListener('pointercancel',()=>dragging=false);
 new IntersectionObserver(entries=>visible=entries[0].isIntersecting,{rootMargin:'150px'}).observe(canvas);
 function resize(){const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;
  camera.position.z=interior?(w/h<.9?5.3:3.7):(w/h<1?5.1:3.8);camera.updateProjectionMatrix()}
 new ResizeObserver(resize).observe(canvas);resize();
 let amount=interior?1:0;
 viewers.push({render(dt,t){if(!visible)return;
  if(!dragging&&rotate&&!reduced&&!interior)pivot.rotation.y+=dt*.10;
  if(!dragging&&interior&&!reduced)pivot.rotation.y+=dt*.035;
  if(!interior)pivot.position.y=Math.sin(t*.7)*.035;
  amount=THREE.MathUtils.damp(amount,interior?explode:0,5,dt);
  if(lid)lid.position.y=.056+amount*.072;
  if(tray)tray.position.y=.0252+amount*.015;
  parts.compute.position.z=amount*.033;
  parts.cameras.position.z=amount*.013;
  parts.battery.position.z=amount*.002;
  if(interior){
   for(const [name,group] of [['camera',parts.cameras],['compute',parts.compute],['power',parts.battery]]){
    group.traverse(o=>{if(o.isMesh&&o.material.emissive){o.material.emissive.setHex(selectedPart===name?0x080704:0x000000)}});
   }
  }
  renderer.render(scene,camera);
 }});
}
try{makeViewer('product',false);makeViewer('internals',true)}catch(error){
 console.error(error);$('hero-view').classList.add('failed');$('load-status').textContent='Product render · 3D unavailable';
}
const teamA=[[-45,0],[-30,-23],[-33,-8],[-33,8],[-30,23],[-9,-21],[-13,-7],[-13,8],[-9,23],[9,-10],[10,12]];
const teamB=[[45,0],[29,-23],[32,-8],[32,8],[29,23],[11,-21],[14,-7],[14,9],[10,23],[-8,-11],[-8,12]];
let playing=!reduced,time=0,selected=null,layer='boxes',hitVideo=[],hitPitch=[];
const video=$('match'),pitchCanvas=$('pitch'),vctx=video.getContext('2d'),pctx=pitchCanvas.getContext('2d');
function fitCanvas(c){const w=c.clientWidth,h=c.clientHeight,r=Math.min(devicePixelRatio,2);if(c.width!==Math.round(w*r)||c.height!==Math.round(h*r)){c.width=Math.round(w*r);c.height=Math.round(h*r)}const ctx=c.getContext('2d');ctx.setTransform(r,0,0,r,0,0);return [w,h]}
function positions(t){
 return [teamA,teamB].flatMap((team,side)=>team.map(([x,y],i)=>({id:(side?'B':'A')+String(i+1).padStart(2,'0'),side,
  x:x+(i?Math.sin(t*.23+i*.9+side)*2.5:Math.sin(t*.3)*.5),y:y+(i?Math.cos(t*.25+i+side)*1.8:Math.sin(t*.22))})));
}
function project(x,y,w,h){const d=(y+32)/64;return [w/2+x/100*w*(.64+.32*d),h*(.25+.64*d)]}
function path(ctx,points,close=true){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));if(close)ctx.closePath()}
function fieldLines(draw,projector){
 const line=pts=>{path(draw,pts.map(p=>projector(...p)),false);draw.stroke()};
 line([[-50,-32],[50,-32],[50,32],[-50,32],[-50,-32]]);line([[0,-32],[0,32]]);
 for(const s of [-1,1]){
  line([[s*50,-20.16],[s*33.5,-20.16],[s*33.5,20.16],[s*50,20.16]]);
  line([[s*50,-9.16],[s*44.5,-9.16],[s*44.5,9.16],[s*50,9.16]]);
 }
 const circle=[];for(let i=0;i<=64;i++){const a=i/64*Math.PI*2;circle.push([Math.cos(a)*9.15,Math.sin(a)*9.15])}line(circle);
}
function drawVideo(t,players){
 const [w,h]=fitCanvas(video),ctx=vctx;
 const sky=ctx.createLinearGradient(0,0,0,h);sky.addColorStop(0,'#394945');sky.addColorStop(.24,'#52614b');sky.addColorStop(1,'#243c29');ctx.fillStyle=sky;ctx.fillRect(0,0,w,h);
 // A procedural elevated football view. No match footage is implied.
 ctx.fillStyle='#374139';ctx.fillRect(0,h*.10,w,h*.12);
 ctx.strokeStyle='#9aa89950';ctx.lineWidth=.6;
 for(let i=0;i<35;i++){ctx.beginPath();ctx.moveTo(i*w/34,h*.11);ctx.lineTo(i*w/34,h*.22);ctx.stroke()}
 for(let i=0;i<10;i++){
  const a=-50+i*10,b=a+10;
  path(ctx,[project(a,-32,w,h),project(b,-32,w,h),project(b,32,w,h),project(a,32,w,h)]);
  ctx.fillStyle=i%2?'#3f5b39':'#395435';ctx.fill();
 }
 ctx.strokeStyle='#e2e8d294';ctx.lineWidth=1.1;fieldLines(ctx,(x,y)=>project(x,y,w,h));
 hitVideo=[];
 if(layer==='paths')for(const p of players){
  ctx.strokeStyle=p.side?'#f28c2870':'#ffffff65';ctx.lineWidth=1.5;ctx.beginPath();
  for(let n=0;n<15;n++){const q=positions(t-3+n*.2).find(a=>a.id===p.id);const point=project(q.x,q.y,w,h);n?ctx.lineTo(...point):ctx.moveTo(...point)}ctx.stroke();
 }
 for(const p of [...players].sort((a,b)=>a.y-b.y)){
  const [x,y]=project(p.x,p.y,w,h),d=(p.y+32)/64;
  const ph=11+d*8,pw=ph*.4,chosen=selected===p.id;
  ctx.fillStyle='#07130960';ctx.beginPath();ctx.ellipse(x+3,y+1,pw*1.1,2.4,0,0,Math.PI*2);ctx.fill();
  ctx.strokeStyle=p.side?'#1b1b1c':'#262830';ctx.lineWidth=1.8;
  ctx.beginPath();ctx.moveTo(x-1,y-ph*.32);ctx.lineTo(x-2,y);ctx.moveTo(x+1,y-ph*.32);ctx.lineTo(x+3,y);ctx.stroke();
  ctx.fillStyle=p.side?'#19202a':'#e5e6db';ctx.fillRect(x-pw/2,y-ph*.82,pw,ph*.53);
  ctx.strokeStyle=p.side?'#19202a':'#e5e6db';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x-pw*.8,y-ph*.49);ctx.lineTo(x,y-ph*.72);ctx.lineTo(x+pw*.8,y-ph*.49);ctx.stroke();
  ctx.fillStyle='#b49b81';ctx.beginPath();ctx.arc(x,y-ph,ph*.12,0,Math.PI*2);ctx.fill();
  const color=p.side?'#eea65c':'#f4f4e9';ctx.strokeStyle=chosen?'#f28c28':color;ctx.lineWidth=chosen?2:.75;ctx.strokeRect(x-pw-2,y-ph-5,pw*2+4,ph+7);
  ctx.font='9px DM Sans, sans-serif';ctx.fillStyle=chosen?'#f28c28':color;ctx.fillText(p.id,x-pw-2,y-ph-8);
  hitVideo.push({id:p.id,x,y:y-ph*.5,r:Math.max(14,ph)});
 }
 const bp=project(Math.sin(t*.24)*15,-2+Math.cos(t*.28)*10,w,h);ctx.fillStyle='#fff9de';ctx.beginPath();ctx.arc(...bp,2.5,0,Math.PI*2);ctx.fill();
 const shade=ctx.createLinearGradient(0,0,0,h);shade.addColorStop(0,'#07100c40');shade.addColorStop(.65,'#00000000');shade.addColorStop(1,'#040c0877');ctx.fillStyle=shade;ctx.fillRect(0,0,w,h);
}
function drawPitch(t,players){
 const [w,h]=fitCanvas(pitchCanvas),ctx=pctx;
 ctx.clearRect(0,0,w,h);const margin=18,pw=w-margin*2,ph=Math.min(h-36,pw*.64),top=(h-ph)/2;
 const P=(x,y)=>[margin+(x+50)/100*pw,top+(y+32)/64*ph];
 ctx.fillStyle='#e8f1ff04';path(ctx,[P(-50,-32),P(50,-32),P(50,32),P(-50,32)]);ctx.fill();
 ctx.strokeStyle='#cbd7e63b';ctx.lineWidth=1;fieldLines(ctx,P);
 hitPitch=[];
 if(layer==='paths')for(const p of players){ctx.strokeStyle=p.side?'#f28c2860':'#ffffff50';ctx.beginPath();for(let n=0;n<15;n++){const q=positions(t-3+n*.2).find(a=>a.id===p.id),v=P(q.x,q.y);n?ctx.lineTo(...v):ctx.moveTo(...v)}ctx.stroke()}
 for(const p of players){
  const [x,y]=P(p.x,p.y),r=selected===p.id?6:4,chosen=selected===p.id;
  if(chosen){ctx.strokeStyle='#f28c28';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,11,0,Math.PI*2);ctx.stroke()}
  ctx.fillStyle=p.side?'#f2a159':'#e9edf0';ctx.shadowColor=p.side?'#f28c28':'#eff8ff';ctx.shadowBlur=chosen?12:4;
  ctx.beginPath();if(p.side){ctx.moveTo(x,y-r-1);ctx.lineTo(x-r-1,y+r);ctx.lineTo(x+r+1,y+r);ctx.closePath()}else ctx.arc(x,y,r,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
  hitPitch.push({id:p.id,x,y,r:15});
 }
 const [bx,by]=P(Math.sin(t*.24)*15,-2+Math.cos(t*.28)*10);ctx.fillStyle='#faf7dd';ctx.beginPath();ctx.arc(bx,by,2.2,0,Math.PI*2);ctx.fill();
}
function choose(canvas,hits,e){
 const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
 const p=hits.filter(p=>Math.hypot(p.x-x,p.y-y)<p.r).sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y))[0];
 selected=p?.id||null;$('selection-label').textContent=selected?'Following '+selected+' · '+(selected[0]==='A'?'Team A / circle':'Team B / triangle'):'Select a player in either view';
}
video.onclick=e=>choose(video,hitVideo,e);pitchCanvas.onclick=e=>choose(pitchCanvas,hitPitch,e);
function updatePlay(){$('play').classList.toggle('paused',!playing);$('play').setAttribute('aria-pressed',String(playing));$('play').setAttribute('aria-label',playing?'Pause demo':'Play demo')}
$('play').onclick=()=>{playing=!playing;updatePlay()};updatePlay();
$('timeline').oninput=e=>{time=+e.target.value};
document.querySelectorAll('[data-layer]').forEach(button=>button.onclick=()=>{
 layer=button.dataset.layer;document.querySelectorAll('[data-layer]').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button))});
});
let last=performance.now(),elapsed=0;
function animate(now){requestAnimationFrame(animate);const dt=Math.min((now-last)/1000,.05);last=now;if(document.hidden)return;elapsed+=dt;
 if(playing)time=(time+dt)%30;$('timeline').value=time;$('clock').textContent='00:'+String(Math.floor(time)).padStart(2,'0');
 for(const viewer of viewers)viewer.render(dt,elapsed);
 const players=positions(time);drawVideo(time,players);drawPitch(time,players);
}
requestAnimationFrame(animate);
window.haukDemo={positions,get time(){return time},get selected(){return selected}};
