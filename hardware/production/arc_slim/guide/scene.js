{
const $=i=>document.getElementById(i),T=THREE,calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const V=(x,y,z)=>new T.Vector3(x,z,-y);                       // our mm (x right, y away, z up) to three.js
const col=c=>new T.Color(c).convertSRGBToLinear();
const cv=$('c'),R=new T.WebGLRenderer({canvas:cv,antialias:true});
R.setPixelRatio(Math.min(devicePixelRatio,2));R.outputEncoding=T.sRGBEncoding;R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;
const S=new T.Scene(),cam=new T.PerspectiveCamera(34,1,1,4000),ctl=new T.OrbitControls(cam,cv);
ctl.enableDamping=!calm;ctl.dampingFactor=.1;ctl.enablePan=true;ctl.minDistance=20;ctl.maxDistance=1100;
S.background=col('#101214');
{const e=new T.Scene(),b=(c,w,h,x,y,z)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c,c,c),side:2}));m.position.set(x,y,z);m.lookAt(0,0,0);e.add(m)};
 e.background=new T.Color(.07,.07,.075);b(.95,6,6,0,7,1);b(1.2,3,6,-7,2,3);b(.6,3,6,7,2,2);b(.5,6,2,0,2,-7);b(.05,14,14,0,-6,0);const p=new T.PMREMGenerator(R);S.environment=p.fromScene(e,.05).texture;p.dispose()}
const sun=new T.DirectionalLight(0xfffaf2,.95);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.radius=4;S.add(sun,sun.target);
const M=(c,o={})=>new T.MeshStandardMaterial({color:col(c),roughness:.6,envMapIntensity:o.metalness?1:.42,...o});
const put=(g,m,p,by)=>{const o=new T.Mesh(g,m);if(p)o.position.copy(p);o.castShadow=o.receiveShadow=true;if(by)by.add(o);return o};
const box=(x,y,z,w,d,h,m,by)=>put(new T.BoxGeometry(w,h,d),m,V(x,y,z),by);
const cyl=(x,y,z,r,h,m,by,r2=r)=>put(new T.CylinderGeometry(r2,r,h,24),m,V(x,y,z),by);
const tin=M('#d5d9dc',{metalness:.9,roughness:.22}),copper=M('#c77b45',{metalness:.85,roughness:.35}),black=M('#1b1d20'),steel=M('#9aa1a7',{metalness:.8,roughness:.4}),green=M('#175c3c',{roughness:.5});
const RED='#d02a2a',BLK='#24272b',GRN='#2f9e60';
const solder=new T.Group(),table=new T.Group(),build=new T.Group();S.add(solder,table,build);
const mat=(g,w,d,x,y)=>{const m=put(new T.PlaneGeometry(w,d),M('#5b6167',{roughness:1}),V(x,y,0),g);m.rotation.x=-Math.PI/2;m.castShadow=false};
mat(solder,2600,2600,0,0);mat(table,2600,2600,0,0);
const rope=(pts,r,m,by,seg=60)=>put(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p=>V(...p)),false,'centripetal'),seg,r,10),m,null,by);

const coneG=(()=>{const p=[];for(let i=0;i<=14;i++){const t=i/14;p.push(new T.Vector2(.44+.5*Math.pow(1-t,2.3),t*1.25))}p.push(new T.Vector2(.38,1.33),new T.Vector2(0,1.36));return new T.LatheGeometry(p,32)})();

/* scene 1: soldering. The button stands on its head, tabs up; the microphone wires lie beside it */
const TOP=24;{const g=new T.Group();solder.add(g);const white=M('#f4f6f7',{roughness:.4});
 put(new T.CylinderGeometry(9,9,1.5,48),steel,V(0,0,.75),g);put(new T.TorusGeometry(9.1,.35,10,48),white,V(0,0,.5),g).rotation.x=Math.PI/2;
 put(new T.CylinderGeometry(7.9,7.9,16,48),steel,V(0,0,9.5),g);for(let i=0;i<9;i++){const t=put(new T.TorusGeometry(7.9,.32,8,48),steel,V(0,0,3+i*1.5),g);t.rotation.x=Math.PI/2}
 put(new T.CylinderGeometry(7.2,7.2,6,48),black,V(0,0,20.5),g)}
const TAB={plus:[-5.6,0,'+'],minus:[5.6,0,'−'],nc:[-2.2,3.2,'NC'],no:[2.2,3.2,'NO'],c:[0,-3.6,'C']};
for(const k in TAB)box(TAB[k][0],TAB[k][1],TOP+2.2,1.7,.4,5.4,tin,solder);
const tab=k=>[TAB[k][0],TAB[k][1]-.45,TOP+3];
// number, place, wire colour, side the wire leaves to
const JOINTS={1:[tab('c'),RED,[-10,-26]],2:[tab('no'),RED,[24,18]],3:[tab('plus'),RED,[-27,6]],4:[tab('minus'),BLK,[27,-8]],5:[[100,1.9,3],RED],6:[[100,-1.9,3],BLK],7:[[200,14.2,2.2],RED,[226,22]],8:[[200,-14.2,2.2],BLK,[226,-22]]};{const g=new T.Group();solder.add(g);box(178.2,0,1,48,33.9,1.6,M('#4b2a6b',{roughness:.5}),g);box(158,0,3.4,8.4,9,3.2,tin,g);box(180,2,2.6,26,20,1.6,black,g);for(const y of[-14.2,14.2])cyl(200,y,1.9,1.9,.25,copper,g)}
for(const n in JOINTS){const [p,c,to]=JOINTS[n],g=new T.Group(),J=JOINTS[n].g=g;solder.add(g);
 if(to){const w=new T.Group();g.add(w);const d=[to[0]-p[0],to[1]-p[1]],l=Math.hypot(...d),u=d.map(v=>v/l);cyl(p[0],p[1],p[2]-.1,.36,3.2,copper,w);
  rope([[p[0],p[1],p[2]+1.3],[p[0],p[1],p[2]+4],[p[0]+u[0]*4,p[1]+u[1]*4,p[2]+7.5],[p[0]+u[0]*13,p[1]+u[1]*13,14],[to[0],to[1],.9]],.8,M(c),w);J.w=w;
  J.s=put(new T.SphereGeometry(1,24,16),tin,V(...p),g);J.sc=[.95,1.5,.72];J.s.scale.set(...J.sc);J.tube=put(new T.CylinderGeometry(1.35,1.35,6.4,20),M('#1b1d20',{transparent:true,opacity:.93}),V(...p),g)}
 else{const w=new T.Group();g.add(w);rope([[100.4+2.6,p[1],p[2]],[112,p[1],p[2]-.6],[126,p[1]*.8,3]],.55,M(c),w);rope([[100-2.6,p[1],p[2]],[88,p[1],p[2]-1],[76,p[1]*.35,1.5]],.35,M(c),g);
  for(const s of[-1,1]){const q=put(new T.CylinderGeometry(.22,.22,4,12),copper,V(100+s*1.2,p[1],p[2]),s>0?w:g);q.rotation.z=Math.PI/2}J.w=w;
  J.s=put(new T.SphereGeometry(1,24,16),tin,V(...p),g);J.sc=[2.3,.62,.62];J.s.scale.set(...J.sc);J.flat=1;J.tube=put(new T.CylinderGeometry(.95,.95,9,20),black,V(...p),g);J.tube.rotation.z=Math.PI/2}}
cyl(73,0,1.2,2,1.6,steel,solder);cyl(73,0,2.05,1.7,.1,black,solder);box(130,0,2.6,8,6,4.6,M('#eceff1'),solder);
const iron=new T.Group();{const a=(h,r,r2,y,m)=>{const o=put(new T.CylinderGeometry(r2,r,h,24),m,new T.Vector3(0,y,0),iron)};a(7,.22,1.5,3.5,tin);a(26,2.1,2.1,20,steel);a(3,4.4,4.4,34.5,black);a(70,5,4.2,71,M('#2a2d31',{roughness:.8}))}
const feed=new T.Group();{const o=put(new T.CylinderGeometry(.4,.4,60,12),tin,new T.Vector3(0,30,0),feed)}solder.add(iron,feed);
const lean=(o,az,el)=>o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),V(Math.cos(az)*Math.cos(el),Math.sin(az)*Math.cos(el),Math.sin(el)));
const qual=new T.Group();solder.add(qual);{const q=new T.Group();qual.add(q);box(-60,30,2,32,12,4,black,q);
 for(const x of[-70,-60,-51,-47]){box(x,30,6.4,1.7,.4,5.4,tin,q);cyl(x,29.6,7.6,.36,4.6,copper,q);rope([[x,29.6,9.6],[x,29.6,12],[x-.6,27,15],[x-1.4,20,16.5]],.8,M(x==-47?BLK:RED),q)}
 const a=put(new T.SphereGeometry(1,24,16),tin,V(-70,29.6,7),q);a.scale.set(.95,1.6,.75);put(new T.SphereGeometry(1.25,24,18),M('#b9bec2',{metalness:.7,roughness:.55}),V(-60,28.7,8.2),q);
 for(const x of[-51,-47]){const o=put(new T.SphereGeometry(1,24,16),tin,V(x,29.6,7),q);o.scale.set(.95,1.6,.75)}const br=put(new T.SphereGeometry(1,28,18),tin,V(-49,29.6,7),q);br.scale.set(2.4,.7,.7)}

/* the real parts */
const PC={};let have=false;const raw=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer;
function unpack(d){for(const r of d.parts){const v=new Uint16Array(raw(r.v)),n=new Int8Array(raw(r.n)),N=v.length/3,P=new Float32Array(N*3),Q=new Int8Array(N*3);
  for(let i=0;i<N;i++){const a=i*3;P[a]=d.lo[0]+v[a]*d.step;P[a+1]=d.lo[2]+v[a+2]*d.step;P[a+2]=-(d.lo[1]+v[a+1]*d.step);Q[a]=n[a];Q[a+1]=n[a+2];Q[a+2]=-n[a+1]}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('normal',new T.BufferAttribute(Q,3,true));g.setIndex(new T.BufferAttribute(r.w?new Uint32Array(raw(r.i)):new Uint16Array(raw(r.i)),1));g.computeBoundingBox();
  const wh=r.c=='#edf0ef',wago=/^Splice/.test(r.g),c=wago?'#c9ced2':r.c,m=new T.MeshStandardMaterial({color:col(c),roughness:r.k=='glass'?.05:r.k=='metal'?.4:.62,metalness:r.k=='metal'?.65:0,envMapIntensity:r.k=='metal'?1:wh?.44:.6,side:wh?2:0,shadowSide:1});
  if(r.k=='glass'){m.transparent=true;m.opacity=.35;m.depthWrite=false}
  const o=new T.Mesh(g,m);o.castShadow=r.k!='glass';o.receiveShadow=true;o.name=r.g;(PC[r.g]=PC[r.g]||[]).push(o);const h=new T.Group();h.add(o);h.name=r.g;build.add(h);
  if(wago){const b=g.boundingBox,s=b.getSize(new T.Vector3()),n=Math.round((Math.max(s.x,s.y>10?0:s.x)-2)/5.6),k=s.x/n;for(let i=0;i<n;i++){const l=new T.Mesh(new T.BoxGeometry(k*.78,s.y>10?s.y*.55:1.2,s.y>10?1.2:s.z*.55),M('#e8842a'));l.position.set(b.min.x+k*(i+.5),s.y>10?b.max.y-s.y*.32:b.max.y+.3,s.y>10?b.max.z+.3:b.max.z-s.z*.32);h.add(l)}}}}
const pick=re=>{const r=new RegExp('^('+re+')$');return build.children.filter(o=>r.test(o.name))};
const mid=re=>{const b=new T.Box3();pick(re).forEach(h=>b.union(h.children[0].geometry.boundingBox));return b};

/* scene 2: everything on the table */
const IT={},PORT={};
function wago(k,n,x,y){const g=new T.Group(),w={2:13.1,3:18.7,5:30}[n],s=w/n;table.add(g);IT[k]=g;g.position.copy(V(x,y,0));
 put(new T.BoxGeometry(w,8.4,18.6),M('#cfd4d8',{transparent:true,opacity:.62,roughness:.25}),V(0,0,4.2),g);g.lev=[];
 for(let i=0;i<n;i++){const X=-w/2+s*(i+.5),h=new T.Group();h.position.copy(V(X,6,8.6));put(new T.BoxGeometry(s*.76,1.3,12),M('#e8842a',{roughness:.45}),new T.Vector3(0,0,6),h);g.add(h);g.lev.push(h);box(X,1,4,s*.5,12,2.2,steel,g);PORT[k+i]=[[x+X,y-9.3,3.6],[0,-1]]}g.top=[x,y+19,2]}
function model(k,re,x,y,rot=0,z=0){const g=new T.Group(),q=new T.Group(),b=mid(re),c=b.getCenter(new T.Vector3());for(const h of pick(re)){const u=h.clone();u.position.set(-c.x,-b.min.y,-c.z);q.add(u)}q.rotation.y=rot;g.add(q);g.position.copy(V(x,y,z));table.add(g);IT[k]=g;g.top=[x,y+(b.max.z-b.min.z)/2+8,2];return g}
const WIRES={};
function wire(k,a,b,c,r,via=[]){const f=q=>typeof q=='string'?PORT[q]:q,[p,d]=f(a),[q,e]=f(b),h=3+Object.keys(WIRES).length%4*1.6,D=14;
 const o=rope([p,[p[0]+d[0]*D,p[1]+d[1]*D,h],...via.map(v=>[v[0],v[1],v[2]||h]),[q[0]+e[0]*D,q[1]+e[1]*D,h],q],r,M(c,{roughness:.5}),table,120);o.name=k;WIRES[k]=o;o.max=o.geometry.index.count}
function layout(){
 model('batt','Battery',-122,12);PORT.bp=[[-157.5,24,22],[-1,.3]];PORT.bm=[[-86.5,-4,22],[1,0]];
 wago('P1',2,-160,95);model('fuse','Fuse',-108,95);PORT.f1=[[-136,95,6],[-1,-.3]];PORT.f2=[[-80,95,6],[1,-.3]];wago('P2',2,-52,95);
 model('cut','ThermalCut',-14,95,0);IT.cut.top=[-14,76,2];PORT.c1=[[-24,95,3],[-1,-.5]];PORT.c2=[[-4,95,3],[1,-.5]];wago('LIVE',3,22,95);
 model('chg','ChargeBoard',10,150);PORT.s1=[[31.7,141,6],[.3,-1]];PORT.s2=[[31.7,141,31],[1,-.3]];model('socket','Charge|ChargeNut|Cap',-70,175,Math.PI);PORT.u1=[[-70,157,9],[0,-1]];PORT.u2=[[-15,146.6,17],[-1,0]];
 wago('G',3,0,28);
 const k=model('key','Key|KeyRing|KeyNut',105,8,0,0);k.children[0].rotation.x=Math.PI/2;k.children[0].position.set(0,11,-18);k.top=[105,-22,2];
 [['kp',-6],['kno',-3],['knc',0],['kc',3],['km',6]].forEach(([n,x])=>{PORT[n]=[[105+x,29,11],[0,1]];box(105+x,26,11,1.6,8,.8,copper,IT.key)});
 IT.key.children.slice(1).forEach(o=>o.position.sub(IT.key.position));
 wago('ON',3,150,95);wago('FIVE',2,205,-30);wago('FG',3,165,-30);
 model('fan','Fan',85,-120);PORT.fr=[[99,-90,8],[.1,1]];PORT.fb=[[94,-90,8],[-.1,1]];
 model('t6','T6|RK|LAN.|HDMI.|USB.|DC|TypeC|SD|CSI.|GPIO|Wifi|WifiSlot|SSDSlot|Heatsink|SinkBolt|GapPad|GpioPlug',292,62);const p=model('plug','DCPlug',222,109,0,10);p.top=[222,124,4];PORT.pp=[[199,111,15],[-1,.25]];PORT.pm=[[199,107,15],[-1,-.25]];
 PORT.r2=[[333,20,12],[.6,-1]];PORT.r6=[[333,14,12],[.4,-1]];IT.pins=new T.Group();IT.pins.top=[333,34,26];table.add(IT.pins);
 const w=1.25,t=.7;
 wire('a1','P11','f1',RED,w);wire('a2','f2','P20',RED,w);wire('a3','P21','c1',RED,w);wire('a4','c2','LIVE0',RED,w,[[8,78]]);
 wire('b0','u1','u2',BLK,2.4);wire('b1','s2','LIVE2',RED,w,[[50,116],[46,84]]);wire('b2','s1','G0',BLK,w,[[4,120],[-24,60],[-26,16]]);
 wire('c1','LIVE1','kc',RED,w,[[24,66],[60,58],[96,58]]);wire('c2','kno','ON0',RED,w,[[104,66],[130,68]]);
 wire('f1','bm','G1',BLK,w,[[-50,-6],[-16,0]]);wire('f2','bp','P10',RED,w,[[-182,50],[-176,72]]);
 wire('g1','pp','ON2',RED,w,[[178,122],[172,84]]);wire('g2','pm','G2',BLK,w,[[184,92],[176,62],[140,52],[60,46],[34,30],[26,4]]);
 wire('h1','r2','FIVE1',RED,t,[[330,-24],[270,-62],[226,-62]]);wire('h2','r6','FG2',BLK,t,[[322,-52],[262,-78],[190,-72]]);
 wire('e1','fr','ON1',RED,t,[[118,-60],[124,-20],[128,30],[148,62]]);wire('e2','fb','FG0',BLK,t,[[100,-58],[140,-56]]);wire('e5','kp','FIVE0',RED,t,[[99,48],[132,46],[186,20],[188,-34]]);wire('e6','km','FG1',BLK,t,[[126,42],[146,10],[146,-40]]);
 wago('demo',3,-60,-90);wire('w0',[[-105,-150,3],[1,.6]],'demo1',RED,w)}

/* scene 3: into the case */
const where={};                                                           // piece -> step in which it arrives
STEPS.build.forEach((s,i)=>{for(const re in s.add)s.add[re]={off:s.add[re]||[0,0,0],i}});
function arrive(){for(const h of build.children){h.steps=[];STEPS.build.forEach((s,i)=>{for(const re in s.add)if(new RegExp('^('+re+')$').test(h.name))h.steps.push([i,s.add[re].off])})}}
// where each piece floats in the parts list
const APART=[['Lid|Brand|Stud',[0,0,250]],['Key.*',[0,0,310]],['Cord',[0,0,222]],['LidFoam',[0,0,205]],['Heatsink|SinkBolt',[0,0,165]],['T6|RK|LAN.|HDMI.|USB.|DC|TypeC|SD|CSI.|GPIO|GpioPlug|BoardBolt|GapPad',[0,0,135]],['Wifi|WifiSlot|SSDSlot',[0,0,100]],['DuctFoam',[0,0,85]],['Fan|FanScrew',[0,0,62]],['Battery|ThermalCut',[-50,0,95]],['Camera.|Lens.|Shade.|Fix.|Cable.|Bracket|Anchor',[0,-65,95]],['Mic|WireMic|MicPlug',[-20,-60,60]],['Visor|Ring.',[0,-100,0]],['Glass.|WindowSeal.|Frame.',[0,-60,0]],['Fuse|Splice.*|DCPlug',[-60,50,70]],['Wire.*|Coax.',[0,20,118]],['Aerial.*',[0,0,75]],['Charge|ChargeSeal|ChargeNut|Cap|CableUsb',[0,85,0]],['ChargeBoard|ChargePlug',[0,70,60]],['FanGuard',[0,0,-50]],['Foot',[0,0,-62]],['Bolt',[0,0,-110]]];

/* steps */
let ch='solder',n=0,t0=0,dirty=true,anim=null,sel='';const tags=[];
const st=()=>STEPS[ch][n],esc=s=>s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)},ramp=(t,a,b)=>ease((t-a)/(b-a));
function tag(txt,pos,cls=''){const e=document.createElement('div');e.className='tag '+cls;e.textContent=txt;$('tags').append(e);tags.push([e,pos])}
let fly=null;
function aim(c){const [x,y,z,d,az,el]=c,a=az*Math.PI/180,b=el*Math.PI/180,k=Math.max(1,1.12/cam.aspect),q=V(x,y,z),p=V(x+Math.sin(a)*Math.cos(b)*d*k,y-Math.cos(a)*Math.cos(b)*d*k,z+Math.sin(b)*d*k);
 sun.intensity=ch=='build'||ch=='parts'?.62:.95;sun.target.position.copy(q);sun.position.copy(V(x-d*.5,y-d*.55,z+d*(el<0?-1:1.1)));const u=d*.62;Object.assign(sun.shadow.camera,{left:-u,right:u,top:u,bottom:-u,near:1,far:d*4});sun.shadow.camera.updateProjectionMatrix();sun.shadow.bias=-.0006;sun.shadow.normalBias=d*.0012;
 if(calm||!fly&&!cam.moved){cam.position.copy(p);ctl.target.copy(q);cam.moved=1;ctl.update();return}
 fly={p0:cam.position.clone(),q0:ctl.target.clone(),p,q,t:performance.now()}}
function show(){
 const s=st(),parts=ch=='parts';solder.visible=ch=='solder';table.visible=ch=='wire'&&have;build.visible=(ch=='build'||parts)&&have;
 S.background=col(ch=='solder'||ch=='wire'?'#33373b':'#101214');
 for(const b of $('tabs').children)b.setAttribute('aria-selected',b.dataset.k==ch);
 $('nav').hidden=parts;$('tags').textContent='';tags.length=0;$('cap').textContent='';t0=performance.now();anim=null;
 if(parts)listParts();else{
  const L=STEPS[ch],num=s.j?'':`Step ${n+1} of ${L.length}`,sub=s.j?`Joint ${s.j} of 8${s.wire?' · '+s.wire:''}${s.len?' · '+s.len:''}${s.to?' · goes to '+s.to:''}`:num;
  $('text').innerHTML=`<p class="k">${esc(sub)}</p><h2>${esc(s.t)}</h2><ol>${s.d.map(x=>`<li>${esc(x)}</li>`).join('')}</ol>${s.stop?`<p class="stop">${esc(s.stop)}</p>`:''}<p class="why"><b>Why</b>${esc(s.why)}</p>`;
  $('text').scrollTop=0;$('bar').innerHTML=L.map((_,i)=>`<i class="${i<=n?'on':''}"></i>`).join('');
  const last=ch=='build'&&n==L.length-1;$('back').disabled=ch=='solder'&&!n;$('next').textContent=n<L.length-1?'Next':ch=='solder'?'Go to wiring':ch=='wire'?'Go to building':'See the parts'}
 $('again').hidden=ch!='build'&&ch!='wire';
 if(ch=='solder')solderStep(s);if(have&&ch=='wire')wireStep(s);if(have&&(ch=='build'||parts))buildStep(s,parts);
 try{localStorage.setItem('hauk.guide',ch+'-'+n)}catch(e){}
 if(location.hash!='#'+ch+(parts?'':'-'+(n+1)))history.replaceState(null,'','#'+ch+(parts?'':'-'+(n+1)));dirty=true}
const grp=k=>k<5?0:k<7?1:2;                                              // button, microphone, charging board
function solderStep(s){
 qual.visible=s.show=='quality';iron.visible=feed.visible=!!s.j;
 for(const k in JOINTS){const j=JOINTS[k].g,done=s.j?+k<s.j:n>9,me=+k==s.j,at=JOINTS[k][0];j.visible=done||me||(JOINTS[k][2]==null);j.s.visible=done||me;j.w.position.set(0,0,0);j.s.scale.set(...j.sc);j.tube.visible=+k<7&&(j.flat||done||me);j.tube.position.copy(j.flat?V(at[0]+(done?0:14),at[1],at[2]):V(at[0],at[1],at[2]+(done?0:9)));
  if(s.j&&(done||me)&&grp(+k)==grp(s.j))tag(k,+k>6?[at[0]+4,at[1],at[2]+3]:j.flat?[at[0],at[1]+(k==5?4:-4),at[2]+1]:[at[0]+(JOINTS[k][2][0]>at[0]?3:-3),at[1],at[2]+3],'n'+(done?' old':''))}
 for(const [x,...p] of s.tags||[])tag(x,p);
 if(s.j){const [p,,to]=JOINTS[s.j],f=!to,side=p[0]>.1||s.j==2?1:-1;aim(s.j>6?[192,0,3,105,0,48]:f?[100,0,3,64,0,46]:[0,0,TOP+3,60,[0,0,14,-14,14][s.j],38]);
  if(s.j<5)for(const k in TAB)if(k!={1:'c',2:'no',3:'plus',4:'minus'}[s.j])tag(TAB[k][2],[TAB[k][0],TAB[k][1],TOP-3.5],'dim');
  const az=f?-.9:-Math.PI/2+side*-.75,az2=f?1.2:-Math.PI/2+side*.7;
  lean(iron,az,f?.72:.45);lean(feed,az2,f?.62:.4);const J=JOINTS[s.j].g;
  anim=t=>{t=calm?5:t%9.5;const up=ramp(t,0,1),i=ramp(t,1.1,1.9)-ramp(t,5.9,6.6),g=ramp(t,3.1,3.5)-ramp(t,4.9,5.4),c=ramp(t,3.5,4.9);
   if(f)J.w.position.set((1-up)*4,0,0);else J.w.position.set(0,(1-up)*5,0);J.s.visible=c>0;const e=Math.max(.02,c);J.s.scale.set(...J.sc.map(v=>v*e));
   const a=V(p[0],p[1]-(f?0:.5),p[2]+(f?.4:0)),di=new T.Vector3(0,1,0).applyQuaternion(iron.quaternion),df=new T.Vector3(0,1,0).applyQuaternion(feed.quaternion);
   iron.position.copy(a).addScaledVector(di,.7+(1-i)*22);feed.position.copy(a).addScaledVector(df,.6+(1-g)*16-c*g*.3);
   const k=1-ramp(t,7,7.9);J.tube.position.copy(f?V(p[0]+14*k,p[1],p[2]):V(p[0],p[1],p[2]+9*k+(1-up)*5));
   $('cap').textContent=t<1.1?(s.j>6?'Wire through the hole from above':f?'Tube on first, then twist the ends':'Tube on the wire first, wire flat against the pin'):t<3.1?(s.j>6?'Iron on ring and wire together: count to three':f?'Iron on both wires: count to two':'Iron on pin and wire together: count to two'):t<4.9?'Feed solder into the joint, not onto the iron':t<5.9?'Solder away first':t<6.7||s.j>6?'Then the iron':'Slide the tube over and warm it';return true}}
 else aim(s.cam)}
const upTo=(L,i,k)=>new Set(L.slice(0,i+1).flatMap(s=>s[k]||[]));
function wireStep(s){
 const L=STEPS.wire,on=upTo(L,n,'on'),w=upTo(L,n,'wires'),demo=s.show=='demo';for(const k in IT)IT[k].visible=k=='demo'?demo:!demo&&(on.has(k)||k=='pins');for(const k in WIRES)WIRES[k].visible=k=='w0'?demo:!demo&&w.has(k);
 const names=s.wires||(demo?['w0']:[]);for(const [x,k] of s.tags||[])tag(x,IT[k].top);
 aim(s.cam);const lev=IT.demo.lev[1];
 anim=t=>{const T0=.5,D=.9;let busy=false;names.forEach((k,i)=>{const o=WIRES[k],p=calm?1:ramp(t,T0+i*D*.8+(demo?.6:0),T0+i*D*.8+D+(demo?.8:0));if(p<1)busy=true;o.geometry.setDrawRange(0,Math.floor(o.max/60*Math.round(p*60)/1));o.visible=p>0});
  if(demo){lev.rotation.x=-1.35*(calm?0:ramp(t,0,.7)-ramp(t,2.5,3.1));if(t<3.2)busy=true}return busy}}
function buildStep(s,parts){
 for(const h of build.children){const a=h.steps,first=a.length?a[0][0]:/^Coax/.test(h.name)?6:/^Splice/.test(h.name)?9:-1;h.visible=parts||a.length&&first<=n;h.go=null;h.position.set(0,0,0);
  const lid=/^(Lid|Brand|Stud)$/.test(h.name);if(!parts&&lid&&n>0&&n<11)h.visible=false;
  if(/^Coax/.test(h.name))h.visible=parts||n>=6;if(h.name=='GpioPlug')h.visible=parts||n>=9;if(/^(Converter|PowerSwitch|WirePress|KeyPlugs)$/.test(h.name)){h.visible=false;continue}   // left out of the simple version; the drawing keeps their place
  if(parts){const o=APART.find(([re])=>new RegExp('^('+re+')$').test(h.name));if(o)h.position.copy(V(...o[1]))}
  else{const q=a.find(x=>x[0]==n);if(q)h.go=q[1]}}
 if(parts){aim([0,-20,62,1090,-32,16]);light();return}
 light();const stay=n==0,hold=s.hold||0;
 // a label sits on top of its part, or on the exact spot given after the name, and moves with the part
 for(const [x,re,...at] of s.tags||[]){const b=mid(re),c=b.getCenter(new T.Vector3()),h=pick(re)[0],q=at.length?V(...at):new T.Vector3(c.x,b.max.y+5,c.z);tag(x,()=>{const w=q.clone().applyEuler(h.rotation).add(h.position);return[w.x,-w.z,w.y]})}
 // first step: the lid stands open behind the body, so both kinds of thread show
 for(const h of build.children){const up=stay&&/^(Lid|Brand|Stud)$/.test(h.name),P=new T.Vector3(0,57,-69);h.rotation.x=up?-1.95:0;h.children[0].position.y=0;if(up){h.go=null;h.position.copy(P.clone().sub(P.clone().applyEuler(h.rotation)).add(new T.Vector3(0,14,-34)))}}
 aim(s.cam);
 anim=t=>{const p=calm?1:ramp(t,.5,2.4);for(const h of build.children){if(h.go){const k=1-p*(1-hold);h.position.copy(V(h.go[0]*k,h.go[1]*k,h.go[2]*k))}if(stay&&h.name=='Stud')h.children[0].position.y=-(1-p)*45}return p<1}}
function light(){const re=ch=='parts'&&sel?new RegExp('^('+sel+')$'):null;for(const h of build.children)for(const o of h.children){const m=o.material;if(!m.emissive)continue;const hit=re&&re.test(h.name);m.emissive.copy(col(hit?'#e25a1f':'#000'));m.emissiveIntensity=hit?.75:0;if(m.u===undefined)m.u=[m.opacity,m.transparent,m.depthWrite];const gh=re&&!hit;m.opacity=gh?.16:m.u[0];m.transparent=gh||m.u[1];m.depthWrite=gh?false:m.u[2];m.needsUpdate=true;o.castShadow=!gh&&m.u[0]==1}dirty=true}
function listParts(){$('text').innerHTML='<h2>What each part is for</h2><p class="k">About €, with tax. Tap one to see where it sits.</p>'+PARTS.map(([h,l])=>`<h3>${esc(h)}</h3>${l.map(([a,b,c,re])=>`<button class="part" data-re="${re}" aria-pressed="false"><b>${esc(a)}</b><span>${esc(b)}</span><em>${c?'€'+c:''}</em></button>`).join('')}`).join('');sel=''}
$('text').onclick=e=>{const b=e.target.closest('.part');if(!b)return;const on=b.getAttribute('aria-pressed')=='true';for(const x of document.querySelectorAll('.part'))x.setAttribute('aria-pressed',x==b&&!on);sel=on?'':b.dataset.re;if(have)light()};
function go(c,i){ch=c;n=i;sel='';show()}
const order=['solder','wire','build','parts'];
$('next').onclick=()=>n<STEPS[ch].length-1?go(ch,n+1):go(order[order.indexOf(ch)+1],0);
$('back').onclick=()=>{if(n)go(ch,n-1);else{const c=order[order.indexOf(ch)-1];if(c)go(c,STEPS[c].length-1)}};
$('again').onclick=()=>{t0=performance.now();dirty=true};
$('tabs').innerHTML=[['solder','Solder'],['wire','Wire'],['build','Build'],['parts','Parts']].map(([k,t])=>`<button role="tab" data-k="${k}">${t}</button>`).join('');
$('tabs').onclick=e=>{const k=e.target.dataset.k;if(k)go(k,0)};
addEventListener('keydown',e=>{if(ch!='parts'&&e.key=='ArrowRight')$('next').click();if(ch!='parts'&&e.key=='ArrowLeft'&&!$('back').disabled)$('back').click()});
const read=h=>{const [c,i]=(h||'').replace('#','').split('-');return STEPS[c]?[c,Math.max(0,Math.min(Math.max(0,STEPS[c].length-1),(+i||1)-1))]:null};
addEventListener('hashchange',()=>{const r=read(location.hash);if(r&&(r[0]!=ch||r[1]!=n))go(...r)});
const size=()=>{const r=$('stage').getBoundingClientRect();if(!r.width||!r.height)return;R.setSize(r.width,r.height,false);cam.aspect=r.width/r.height;cam.updateProjectionMatrix();dirty=true};
const watch=new ResizeObserver(()=>{const a=cam.aspect;size();if(Math.abs(a-cam.aspect)>.05){cam.moved=0;fly=null;const s=st();if(ch=='parts')aim([0,-20,62,1090,-32,16]);else if(s.cam)aim(s.cam)}});
ctl.addEventListener('change',()=>dirty=true);ctl.addEventListener('start',()=>fly=null);
const v=new T.Vector3();
function frame(now){requestAnimationFrame(frame);
 if(fly){const k=ease((now-fly.t)/900);cam.position.lerpVectors(fly.p0,fly.p,k);ctl.target.lerpVectors(fly.q0,fly.q,k);dirty=true;if(k>=1)fly=null}
 ctl.update();if(anim){const more=anim((now-t0)/1000);dirty=true;if(!more&&now-t0>400)anim.done=1;if(anim.done&&!more&&!fly&&now-t0>3000&&!anim.last){anim.last=1}else if(anim.last&&!more)dirty=dirty&&!!fly}
 if(!dirty)return;dirty=false;R.render(S,cam);const w=$('stage').clientWidth,h=$('stage').clientHeight;
 for(const [e,p] of tags){v.copy(V(...(typeof p=='function'?p():p))).project(cam);const c=e.classList.contains('n')?13:e.offsetHeight/2,x=Math.max(4,Math.min(w-e.offsetWidth-4,(v.x+1)/2*w-e.offsetWidth/2));e.style.transform=`translate(${x}px,${(1-v.y)/2*h-c}px)`;e.style.visibility=v.z<1?'':'hidden'}}
{let r=read(location.hash);if(!r)try{const q=(localStorage.getItem('hauk.guide')||'').split('-');if(STEPS[q[0]])r=[q[0],Math.min(+q[1]||0,Math.max(0,STEPS[q[0]].length-1))]}catch(e){}if(r)[ch,n]=r}
size();show();watch.observe($('stage'));requestAnimationFrame(frame);
$('load').hidden=ch=='solder';
(async()=>{try{const r=await fetch('parts.json');if(!r.ok)throw 0;const all=4246342,rd=r.body.getReader(),bits=[];let got=0;for(;;){const {done,value}=await rd.read();if(done)break;bits.push(value);got+=value.length;$('lb').style.width=Math.min(100,got/all*100)+'%'}
 unpack(JSON.parse(await new Blob(bits).text()));arrive();layout();have=true;$('load').hidden=true;show()}catch(e){console.error(e);$('load').hidden=false;$('load').textContent='The 3D parts did not load. Reload the page.'}})();
document.fonts&&document.fonts.ready.then(()=>dirty=true);
window.guide={go,get ready(){return have},pc:PC};
}
