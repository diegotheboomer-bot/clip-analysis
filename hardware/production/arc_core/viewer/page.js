/* Three views of the same parts: the 3D camera, the flat board plan and the list of issues.
   Facts and issues live in parts.json, shapes in model.json and board.json (made by export.py). */
const $=q=>document.querySelector(q),E=t=>String(t??"").replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");
const S={tab:"parts",part:null,issue:null,state:"closed",see:false,plan:"top"};
let D,B,T=null;
const part=id=>D.parts.find(p=>p.id===id),issues=id=>D.issues.filter(i=>i.p===id);
const dot=id=>{const l=issues(id);return l.length?`<i class="${l.some(i=>i.k==="fix")?"fix":"test"}" title="${l.some(i=>i.k==="fix")?"To fix":"To test"}"></i>`:""};
const row=(go,name,fact,mark="",sub="")=>`<button class="row" ${go}><b>${E(name)}${mark}${sub?`<small>${E(sub)}</small>`:""}</b><span>${E(fact)}</span></button>`;
const line=(a,b)=>`<div class="row"><b>${E(a)}</b><span>${E(b)}</span></div>`;
const box=i=>`<div class="iss ${i.k}"><em>${i.k==="fix"?"To fix":"To test"}</em><h4>${E(i.t)}</h4><p>${E(i.x)}</p><p>${E(i.n)}</p></div>`;
const NAMES={top:"Top side",under:"Underside",size:"Measures",links:"Connections"},onBoard=id=>B.shapes.filter(s=>s.p===id);

function panel() {
  const el=$("#panel"),p=S.part&&part(S.part);let h="";
  if(p) {
    const links=D.links.filter(l=>l.includes(p.id)&&l.indexOf(p.id)<2),up=onBoard(p.id);
    h=`<div class="top"><button class="btn" data-back>${S.tab==="issues"?"All issues":S.tab==="board"?"Whole board":"All parts"}</button><button class="btn sq" data-step="-1" aria-label="Previous part"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4 6 9l5 5"/></svg></button><button class="btn sq" data-step="1" aria-label="Next part"><svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 4 5 5-5 5"/></svg></button></div>
    <h2>${E(p.name)}</h2><p class="lead">${E(p.x)}</p>${S.tab==="issues"?issues(p.id).map(box).join("")+"<h3>Facts</h3>":""}${p.s.map(s=>line(s[0],s[1])).join("")}
    ${S.tab==="issues"?"":issues(p.id).map(box).join("")||`<p class="note">No known issue.</p>`}
    ${links.length?`<h3>Connected to</h3>${links.map(l=>{const o=l[0]===p.id?l[1]:l[0];return row(`data-part="${o}"`,part(o).name,l[2])}).join("")}`:""}
    ${S.tab==="board"?`<button class="btn go" data-tab="parts">Show in 3D</button>`:up.length||p.id==="board"?`<button class="btn go" data-tab="board">Show on the board plan</button>`:""}
    ${p.u?`<a href="${E(p.u[0])}" target="_blank" rel="noopener">${E(p.u[1])}</a>`:""}`;
  } else if(S.tab==="issues") {
    h=[["fix","To fix before we build it"],["test","To test or decide"]].map(([k,t])=>`<h3>${t}</h3>${D.issues.map((i,n)=>i.k===k?row(`data-issue="${n}"`,i.t,"",k==="fix"?`<i class="fix"></i>`:"",part(i.p).name):"").join("")}`).join("")+`<p class="note">All temperatures come from a simulation of the worst case: 40 °C, full sun, filming and live.</p>`;
  } else if(S.tab==="board") {
    h=`<h2>Our board</h2><p class="lead">One board, cut to the shape of the case. Everything clicks or plugs into it.</p>
    ${line("Size","94.5 x 163.9 mm")}${line("Thickness","1.6 mm")}${line("Area","113 cm²")}${line("Screw holes","10, each 2.7 mm")}${line("Highest part on top","6.0 mm")}${line("Deepest part below","6.6 mm")}
    <h3>Top side</h3>${list(false)}<h3>Underside</h3>${list(true)}
    <p class="note">This is the placement plan: true sizes and places. It is not a circuit. Charger, converters and small chips are placeholders until an electronics engineer has drawn it.</p>`;
  } else {
    h=D.areas.map((a,n)=>`<h3>${a}</h3>${D.parts.filter(q=>q.area===n).map(q=>row(`data-part="${q.id}"`,q.name,q.fact,dot(q.id))).join("")}`).join("")+
    `<p class="note"><b>Filled dot:</b> to fix. <b>Open dot:</b> to test.</p><p class="note">The bought parts with a known price add up to US$302.80 plus EUR 178.73, one of each camera. Not in it: our board, heatsink, case, aerials, small parts, assembly and approval.</p><p class="note">3D design only. Nothing of this version is built or measured yet.</p>`;
  }
  el.innerHTML=h;
}
const list=u=>[...new Set(B.shapes.filter(s=>s.u===u).map(s=>s.p))].map(id=>{const m=size(id,u);return row(`data-part="${id}"`,part(id).name,m,dot(id))}).join("");
function size(id,u) {
  const l=B.shapes.filter(s=>s.p===id&&s.u===u);if(id==="module")return "55 x 65 mm";if(l.length>1&&id!=="ribbon")return l.length+(id==="lights"?" lights":id==="sockets"?" sockets":" places");
  if(id==="ribbon")return "2 x 20 x 4.6 mm";const o=l[0].o,x=o.map(p=>p[0]),y=o.map(p=>p[1]),r=v=>+(Math.max(...v)-Math.min(...v)).toFixed(1);return `${r(x)} x ${r(y)} mm`;
}

/* ---------- the flat plan ---------- */
const NS="http://www.w3.org/2000/svg",svg=$("#plan");
const SHORT={ribbon:"Camera cable",key:"Power button",logic:"Small chips",power:"Charger, converters",lead:"Battery plug",mics:"Microphone plug",lights:"4 lights",usb:"USB-C",module:"Computer",sockets:"Card sockets",lte:"4G card",wifi:"Wi-Fi card",sim:"SIM slot",fan:"Fan plug"};
const TINY={ribbon:"Camera",key:"Button",logic:"Chips",power:"Power",lead:"Battery",mics:"Mic",lights:"Lights",sockets:"Sockets",fan:"Fan"};
function plan() {
  const phone=innerWidth<=860,host=$("#stage");let W=host.clientWidth,H=phone?(S.plan==="links"?500:Math.round((W-168)/94.5*163.9+104)):host.clientHeight;
  svg.setAttribute("viewBox",`0 0 ${W} ${H}`);svg.style.height=phone?H+"px":"";
  svg.innerHTML=S.plan==="links"?wires(W,H,phone):drawing(W,H,phone);
}
function drawing(W,H,phone) {
  const under=S.plan==="under",m=under?1:-1,X=B.outline.map(p=>p[0]),Y=B.outline.map(p=>p[1]),x0=Math.min(...X),x1=Math.max(...X),y0=Math.min(...Y),y1=Math.max(...Y);
  const lab=phone?84:150,k=Math.min((H-104)/(y1-y0),(W-2*lab-(phone?0:60))/(x1-x0)),cx=W/2,cy=H/2-4;
  const P=([x,y])=>[cx+m*(x-(x0+x1)/2)*k,cy+(y-(y0+y1)/2)*k],path=o=>"M"+o.map(p=>P(p).map(v=>v.toFixed(1)).join(" ")).join("L")+"Z";
  const L=P([m>0?x0:x1,y0]),R=P([m>0?x1:x0,y1]),on=id=>S.part===id?" on":"";
  let h=`<path class="edge" fill-rule="evenodd" d="${path(B.outline)}${B.cut.map(path).join("")}"/>`,items=[];
  const shapes=B.shapes.filter(s=>S.plan==="size"?!s.u:s.u===under);
  h+=shapes.sort((a,b)=>b.z[1]-b.z[0]&&0||area(b.o)-area(a.o)).map(s=>`<path class="p${area(s.o)>600?" big":""}${on(s.p)}" data-p="${s.p}" d="${path(s.o)}"/>`).join("");
  h+=B.holes.map(q=>{const [x,y]=P(q);return `<circle class="hole" cx="${x}" cy="${y}" r="${1.35*k}"/>`}).join("");
  if(S.plan==="size") {
    const f=v=>v.toFixed(1);B.holes.forEach(q=>items.push({at:P(q),t:`${f(x1-q[0])} / ${f(q[1]-y0)}`,s:phone?"":"hole"}));
    const mid=(id,n,s)=>{const o=B.shapes.filter(q=>q.p===id&&!q.u);const c=o.length?mean(o.flatMap(q=>q.o)):null;if(c)items.push({at:P(c),t:`${f(x1-c[0])} / ${f(c[1]-y0)}`,s:n,p:id})};
    mid("usb","USB-C");mid("key","button");mid("lead","battery plug");
  } else {
    const seen={};shapes.forEach(s=>{const id=s.p==="ribbon"?s.n:s.p;(seen[id]??={p:s.p,o:[]}).o.push(s.o)});
    for(const v of Object.values(seen)) {
      let at=mean(v.o.flat());if(v.o.length>1&&v.p!=="lights"){const near=v.o.map(mean).sort((a,b)=>Math.abs(P(b)[0]-cx)-Math.abs(P(a)[0]-cx));at=near[0]}
      if(v.p==="module")at=[x1*.33+3,-9];
      items.push({at:P(at),t:phone&&TINY[v.p]||SHORT[v.p],s:v.p==="lights"?"":size1(v.o,v.p),p:v.p});
    }
  }
  /* names go left or right of the board, spread so that they never touch */
  [items.filter(i=>i.at[0]<cx),items.filter(i=>i.at[0]>=cx)].forEach((l,side)=>{
    l.sort((a,b)=>a.at[1]-b.at[1]);const g=(a,b)=>phone?(a.s||b.s?36:26):40,top=L[1]+8,bot=R[1]-14;l.forEach(i=>i.y=i.at[1]);
    for(let n=0;n<60;n++)l.forEach((i,j)=>{if(j&&i.y-l[j-1].y<g(l[j-1],i)){const d=(g(l[j-1],i)-(i.y-l[j-1].y))/2;i.y+=d;l[j-1].y-=d}});
    if(l.length&&l[0].y<top){l[0].y=top;l.forEach((i,j)=>{if(j)i.y=Math.max(i.y,l[j-1].y+g(l[j-1],i))})}
    if(l.length&&l.at(-1).y>bot){l.at(-1).y=bot;for(let j=l.length-2;j>=0;j--)l[j].y=Math.min(l[j].y,l[j+1].y-g(l[j],l[j+1]))}
    const tx=side?R[0]+(phone?10:44):L[0]-(phone?10:44),end=side?"start":"end";
    l.forEach(i=>{const o=i.p?on(i.p):"",rows=i.s?[i.t,i.s]:[i.t],y=i.y-(rows.length-1)*8+4;
      h+=`<g ${i.p?`data-p="${i.p}"`:""}><path class="lead${o}" d="M${i.at[0].toFixed(1)} ${i.at[1].toFixed(1)}L${(side?R[0]+(phone?2:18):L[0]-(phone?2:18)).toFixed(1)} ${i.y.toFixed(1)}H${(tx-(side?5:-5)).toFixed(1)}"/><circle class="dot${o}" cx="${i.at[0]}" cy="${i.at[1]}" r="2.6"/><text class="${o}" text-anchor="${end}">${rows.map((w,n)=>`<tspan ${i.s&&n===rows.length-1?`class="s"`:""} x="${tx.toFixed(1)}" y="${(y+n*16).toFixed(1)}">${E(w)}</tspan>`).join("")}</text></g>`});
  });
  const yb=R[1]+20,mark=(a,b)=>`M${a} ${b-5}v10`;
  h+=`<path class="dim" d="M${L[0]} ${yb}H${R[0]}${mark(L[0],yb)}${mark(R[0],yb)}"/><text text-anchor="middle" x="${cx}" y="${yb+18}">94.5 mm wide, 163.9 mm long</text>`;
  h+=`<text text-anchor="middle" x="${cx}" y="${Math.max(20,L[1]-16)}"><tspan class="s">${S.plan==="size"?"From the left edge / from the front tip, in mm":under?"Seen from below, front up":"Seen from above, front up"}</tspan></text>`;
  return h;
}
const mean=o=>[(Math.min(...o.map(p=>p[0]))+Math.max(...o.map(p=>p[0])))/2,(Math.min(...o.map(p=>p[1]))+Math.max(...o.map(p=>p[1])))/2];
const area=o=>Math.abs(o.reduce((s,p,i)=>{const q=o[(i+1)%o.length];return s+p[0]*q[1]-q[0]*p[1]},0)/2);
const size1=(o,id)=>id==="ribbon"?"20 x 4.6":id==="module"?"55 x 65":o.length>1?o.length+" parts":mean2(o[0]);
const mean2=o=>["0","1"].map(i=>+(Math.max(...o.map(p=>p[i]))-Math.min(...o.map(p=>p[i]))).toFixed(1)).join(" x ");
function wires(W,H,phone) {
  /* column, row, height in rows, id, what runs over the line */
  const N=[[0,0,1,"cams","Video"],[0,1,1,"mics","Sound"],[0,2,1,"key","On and off"],[0,3,1,"lights","4 lights"],[1,0,2,"module",""],[1,2,1,"logic",""],[1,3,2,"power",""],[2,0,1,"wifi","PCIe + USB"],[2,1,1,"lte","USB"],[2,2,1,"sim","SIM lines"],[2,3,1,"usb","Charging"],[2,4,1,"battery","14.4 V"],[0,4,1,"fan","12 V"]];
  const LK=[["cams","module"],["mics","logic"],["key","logic"],["lights","logic"],["logic","module"],["wifi","module"],["lte","module"],["sim","lte"],["usb","power"],["battery","power"],["fan","power"],["power","module"]];
  const w=Math.min(W-(phone?28:80),1000),x0=(W-w)/2,gx=phone?26:Math.min(130,w*.13),cw=(w-2*gx)/3,h0=Math.min(H-(phone?24:70),phone?460:640),gy=phone?16:22,rh=(h0-4*gy)/5,y0=(H-h0)/2;
  const R={};N.forEach(([c,r,s,id])=>{R[id]={x:x0+c*(cw+gx),y:y0+r*(rh+gy),w:id==="logic"?cw*.72:cw,h:s*rh+(s-1)*gy}});
  const on=(a,b)=>S.part&&(S.part===a||S.part===b)?" on":"";let h="";
  LK.forEach(([a,b])=>{const A=R[a],C=R[b];let d;
    if(a==="power")d=`M${A.x+cw*.87} ${A.y}V${C.y+C.h}`;else if(a==="logic")d=`M${A.x+cw*.36} ${A.y}V${C.y+C.h}`;else if(a==="sim")d=`M${A.x+cw/2} ${A.y}V${C.y+C.h}`;
    else {const left=A.x<C.x,sx=left?A.x+A.w:A.x,ex=left?C.x:C.x+C.w,sy=A.y+A.h/2,ey=a==="lights"?C.y+C.h*.8:a==="mics"?C.y+C.h*.2:Math.min(Math.max(sy,C.y+10),C.y+C.h-10),mx=(sx+ex)/2;d=Math.abs(sy-ey)<1?`M${sx} ${sy}H${ex}`:`M${sx} ${sy}H${mx}V${ey}H${ex}`}
    h+=`<path class="wire${on(a,b)}" d="${d}"/>`});
  h+=N.map(([c,r,s,id,t])=>{const q=R[id],n={cams:"Cameras",module:"Computer",power:phone?"Power":"Power parts",mics:phone?"Mics":"Microphones",key:"Button",logic:phone?"Chips":"Small chips"}[id]||part(id).name,sub=t||{module:"runs all of it",logic:"",power:phone?"for all parts":"3.3, 5 and 12 V for all parts"}[id],my=q.y+q.h/2;
    return `<g data-p="${id}"><rect class="node${S.part===id?" on":""}" x="${q.x}" y="${q.y}" width="${q.w}" height="${q.h}" rx="14"/><text text-anchor="middle"><tspan x="${q.x+q.w/2}" y="${my+(sub?-3:5)}">${E(n)}</tspan>${sub?`<tspan class="s" x="${q.x+q.w/2}" y="${my+15}">${E(sub)}</tspan>`:""}</text></g>`}).join("");
  return h;
}

/* ---------- the 3D camera ---------- */
const GHOST={shell:.11,front:.14,board:.1,sink:.07,battery:.09,lid:0},OFF=new Set(["lid","foam","cord","key"]),VIEW={back:[-.45,1,.5],low:[-.4,-.7,-.75],front:[-.5,-1,.35],in:[-.3,-.75,.95],home:[-.62,-1,.72],apart:[-.62,-1,.44]};
const FROM={sim:"back",usb:"back",lights:"back",cover:"back",shell:"low",bolts:"low",tripod:"low",fan:"low",cams:"front",lens:"front",windows:"front",front:"front",mics:"front",lid:"home"};
function start3d(M) {
  const canvas=$("#gl"),R=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});R.setPixelRatio(Math.max(1.5,Math.min(devicePixelRatio,2)));R.outputEncoding=THREE.sRGBEncoding;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.86;
  const sc=new THREE.Scene(),cam=new THREE.PerspectiveCamera(28,1,10,4000);cam.up.set(0,0,1);
  const room=new THREE.Scene(),wall=new THREE.Mesh(new THREE.BoxGeometry(20,20,20),new THREE.MeshBasicMaterial({color:0x1c1d20,side:THREE.BackSide}));room.add(wall);
  [[0,2,9,9,8,.2,1.5],[-9,-3,3,.2,9,8,1.1],[9,4,2,.2,8,7,.6],[0,-9,1,9,.2,5,.55]].forEach(([x,y,z,a,b,c,i])=>{const q=new THREE.Mesh(new THREE.BoxGeometry(a,b,c),new THREE.MeshBasicMaterial({color:new THREE.Color(i,i,i)}));q.position.set(x,y,z);room.add(q)});
  const pm=new THREE.PMREMGenerator(R);sc.environment=pm.fromScene(room,.04).texture;
  const key=new THREE.DirectionalLight(0xffffff,.8);key.position.set(-420,-260,420);sc.add(key);const low=new THREE.DirectionalLight(0xffffff,.35);low.position.set(200,300,-500);sc.add(low);
  const un=(s,A)=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new A(u.buffer)};
  const G={};D.parts.forEach(p=>{const g=new THREE.Group();g.userData={id:p.id,mv:new THREE.Vector3(...p.mv),a:1,want:1};G[p.id]=g;sc.add(g)});
  M.parts.forEach(q=>{const v=un(q.v,Uint16Array),n=un(q.n,Int8Array),pos=new Float32Array(v.length);for(let i=0;i<v.length;i++)pos[i]=M.lo[i%3]+v[i]*M.step;
    const geo=new THREE.BufferGeometry();geo.setAttribute("position",new THREE.BufferAttribute(pos,3));geo.setAttribute("normal",new THREE.BufferAttribute(n,3,true));geo.setIndex(new THREE.BufferAttribute(un(q.i,q.w?Uint32Array:Uint16Array),1));
    const c=new THREE.Color(q.c).convertSRGBToLinear(),mt=new THREE.MeshStandardMaterial({color:c,roughness:q.k==="metal"?.38:q.k==="glass"?.05:.62,metalness:q.k==="metal"?.85:0,side:THREE.DoubleSide});const pale=.3*c.r+.59*c.g+.11*c.b<.09;mt.userData={base:q.k==="glass"?.35:1,own:c.clone(),shown:pale?new THREE.Color(.2,.21,.23):c.clone()};G[q.g].add(new THREE.Mesh(geo,mt))});
  const ctl=new THREE.OrbitControls(cam,canvas);ctl.enableDamping=true;ctl.dampingFactor=.12;ctl.minDistance=90;ctl.maxDistance=2200;ctl.enablePan=true;
  const calm=matchMedia("(prefers-reduced-motion:reduce)").matches;let apart=0,fly=null,dirty=4;const off=new THREE.Vector3(),box=new THREE.Box3();
  const place=()=>D.parts.forEach(p=>G[p.id].position.copy(G[p.id].userData.mv).multiplyScalar(apart));
  const goal=()=>S.state==="apart"?1:0;
  function look(name,ids) {
    const keep=apart;apart=goal();place();box.makeEmpty();ids.forEach(id=>{G[id].updateMatrixWorld(true);box.expandByObject(G[id])});apart=keep;place();
    const c=box.getCenter(new THREE.Vector3());if(S.part&&S.state!=="apart")c.lerp(new THREE.Vector3(0,-22,30),.45);const r=S.part?Math.max(box.getSize(off).length()/2*1.5,S.state==="apart"?150:cam.aspect<1.2?132:118):box.getSize(off).length()/2*(S.state==="apart"?.8:cam.aspect<1.2?.92:.74),asp=cam.aspect,f=Math.tan(cam.fov/2*Math.PI/180)*Math.min(1,asp),dist=r/f*(name==="low"&&S.part?1.2:1);
    const dir=new THREE.Vector3(...VIEW[name]).normalize();fly={p:c.clone().addScaledVector(dir,dist),t:c,n:0,p0:cam.position.clone(),t0:ctl.target.clone()};if(calm){cam.position.copy(fly.p);ctl.target.copy(fly.t);fly=null}dirty=4;
  }
  function update(move=true) {
    D.parts.forEach(p=>{const u=G[p.id].userData;u.want=S.part?(p.id===S.part?1:S.part==="bolts"||OFF.has(S.part)?(p.id==="lid"?.1:GHOST[p.id]||0):GHOST[p.id]||0):S.state==="open"&&OFF.has(p.id)?0:S.see&&["shell","lid","front","foam"].includes(p.id)?.12:1});
    if(move)look(S.part?FROM[S.part]||"in":S.state==="apart"?"apart":S.state==="closed"&&!S.see?"home":"in",S.part?[S.part]:D.parts.map(p=>p.id).filter(id=>!(S.state==="open"&&OFF.has(id))));
    dirty=4;
  }
  function size3() {const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();dirty=4}
  function frame() {
    requestAnimationFrame(frame);if(S.tab==="board")return;let busy=false;const g=goal();
    if(Math.abs(apart-g)>.001){apart+=(g-apart)*(calm?1:.12);busy=true}else apart=g;place();
    D.parts.forEach(p=>{const o=G[p.id],u=o.userData;if(Math.abs(u.a-u.want)>.004){u.a+=(u.want-u.a)*(calm?1:.18);busy=true}else u.a=u.want;o.visible=u.a>.01;
      o.children.forEach(m=>{const a=u.a*m.material.userData.base,t=a<.995;m.material.opacity=a;m.material.color.copy(S.part===p.id?m.material.userData.shown:m.material.userData.own);if(m.material.transparent!==t){m.material.transparent=t;m.material.needsUpdate=true}m.material.depthWrite=a>.5;m.renderOrder=t?2:1})});
    if(fly){fly.n=Math.min(1,fly.n+.035);const e=1-Math.pow(1-fly.n,3);cam.position.lerpVectors(fly.p0,fly.p,e);ctl.target.lerpVectors(fly.t0,fly.t,e);busy=fly.n<1||busy;if(fly.n>=1)fly=null}
    if(ctl.update())busy=true;if(busy)dirty=2;if(dirty>0){dirty--;R.render(sc,cam)}
  }
  const ray=new THREE.Raycaster(),hit=e=>{const b=canvas.getBoundingClientRect();ray.setFromCamera(new THREE.Vector2((e.clientX-b.left)/b.width*2-1,1-(e.clientY-b.top)/b.height*2),cam);const o=ray.intersectObjects(D.parts.map(p=>G[p.id]).filter(q=>q.visible&&q.userData.want>.5).flatMap(q=>q.children))[0];return o?o.object.parent.userData.id:null};
  let down=null;canvas.addEventListener("pointerdown",e=>{down=[e.clientX,e.clientY];fly=null;$("#tip").hidden=true});
  canvas.addEventListener("pointerup",e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<6){const id=hit(e);pick(id===S.part?null:id)}down=null});
  canvas.addEventListener("pointermove",e=>{if(e.pointerType!=="mouse"||e.buttons)return;const id=hit(e),t=$("#tip");t.hidden=!id;canvas.style.cursor=id?"pointer":"grab";if(id){const b=canvas.getBoundingClientRect();t.textContent=part(id).name;t.style.transform=`translate(${Math.min(e.clientX-b.left+14,b.width-t.offsetWidth-8)}px,${Math.max(8,e.clientY-b.top-34)}px)`}});
  canvas.addEventListener("pointerleave",()=>$("#tip").hidden=true);
  new ResizeObserver(size3).observe(canvas);size3();const v=new THREE.Vector3(...VIEW.home).normalize().multiplyScalar(900);cam.position.copy(v);place();update();if(fly){cam.position.copy(fly.p);ctl.target.copy(fly.t);fly=null}frame();
  T={update,ready:()=>!fly&&dirty<=0};
}

/* ---------- one state for all three views ---------- */
function draw(move=true) {
  const board=S.tab==="board";document.body.className=board?"board":"";
  document.querySelectorAll(".tabs [data-tab]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.tab===S.tab));
  $("#gl").style.display=board?"none":"block";svg.style.display=board?"block":"none";$("#tip").hidden=true;
  $(".bar").innerHTML=board?`<div class="seg">${Object.entries(NAMES).map(([k,n])=>`<button data-plan="${k}" aria-pressed="${S.plan===k}">${n}</button>`).join("")}</div>`
    :`<div class="seg">${[["closed","Closed"],["open","Lid off"],["apart","Apart"]].map(([k,n])=>`<button data-state="${k}" aria-pressed="${S.state===k}">${n}</button>`).join("")}</div><button class="btn" data-see aria-pressed="${S.see}">See through</button>`;
  panel();if(board)plan();else T?.update(move);
}
function pick(id) {
  S.part=id;if(id&&S.tab==="board"&&S.plan!=="links"&&id!=="board"){const o=onBoard(id);if(o.length&&!o.some(s=>s.u===(S.plan==="under")))S.plan=o[0].u?"under":"top"}
  draw();const p=$("#panel");p.scrollTop=0;if(id&&innerWidth<=860&&S.tab!=="board")p.scrollIntoView({block:"start",behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});
}
document.addEventListener("click",e=>{
  const b=e.target.closest("button,[data-p]");if(!b)return;const d=b.dataset;
  if(d.tab){if(d.tab===S.tab||d.tab==="issues"||S.tab==="issues"&&d.tab==="parts")S.part=null;S.tab=d.tab;if(S.tab==="board"&&S.part&&S.part!=="board"){const o=onBoard(S.part);if(o.length)S.plan=o[0].u?"under":"top";else S.part=null}history.replaceState(null,"","#"+S.tab);draw();$("#panel").scrollTop=0}
  else if(d.part)pick(d.part);else if(d.p)pick(d.p===S.part?null:d.p);else if("back" in d)pick(null);
  else if(d.issue)pick(D.issues[d.issue].p);
  else if(d.step){const l=S.tab==="issues"?[...new Set(D.issues.map(i=>i.p))]:S.tab==="board"?[...new Set(B.shapes.map(s=>s.p))]:D.parts.map(p=>p.id);pick(l[(l.indexOf(S.part)+ +d.step+l.length)%l.length])}
  else if(d.state){S.state=d.state;draw()}else if("see" in d){S.see=!S.see;draw()}else if(d.plan){S.plan=d.plan;draw()}
});
addEventListener("keydown",e=>{if(e.key==="Escape"&&S.part)pick(null)});
let old=0;new ResizeObserver(()=>{const w=$("#stage").clientWidth+"x"+innerHeight;if(S.tab==="board"&&w!==old){old=w;plan()}}).observe($("#stage"));
(async()=>{
  const get=u=>fetch(u).then(r=>{if(!r.ok)throw Error(u);return r.json()});
  [D,B]=await Promise.all([get("parts.json"),get("board.json")]);$("#count").textContent=D.issues.length;
  const h=location.hash.slice(1);if(["parts","board","issues"].includes(h))S.tab=h;draw();
  const r=await fetch("model.json");let got=0;const bits=[],rd=r.body.getReader();for(;;){const {done,value}=await rd.read();if(done)break;bits.push(value);got+=value.length;$("#load").textContent=`Loading the camera, ${(got/1e6).toFixed(1)} MB`}
  start3d(JSON.parse(await new Blob(bits).text()));$("#load").hidden=true;
})().catch(e=>{$("#load").textContent="The 3D view could not load. Please open the page again.";console.error(e)});
