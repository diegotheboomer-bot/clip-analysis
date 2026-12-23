"""Puts the labels on the picture of inside_picture.py. usage: inside_labels.py DIR -> DIR/inside.html, then take a screenshot"""
import sys,json,base64
D=sys.argv[1]+'/';P=json.load(open(D+'inside.json'));IW,IH=1080,1157;q=lambda k,dx=0,dy=0:(P[k][0]*IW+dx,P[k][1]*IH+dy)
svg='';txt=''
def lab(t,sub,x,y,ends):       # text at x,y; ends: (start, point)
    global svg,txt
    txt+=f'<div class="l" style="left:{x}px;top:{y}px"><b>{t}</b><span>{sub}</span></div>'
    for (a,b),(c,d) in ends:svg+=f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/><circle cx="{c}" cy="{d}" r="7"/>'
lab('Camera cables','same length, 28 mm',36,24,[((306,118),q('cabR',0,10)),((308,56),q('cabL',0,4))])
lab('Mic','',36,200,[((127,232),(298,311))]);lab('Mic','',960,200,[((955,232),(787,340))])
lab('2 cameras','',842,24,[((838,58),(688,272))])
lab('Heatsink','fan underneath',36,990,[((110,985),(172,690))])
lab('Battery cable','',830,964,[((890,962),(790,830))])
lab('USB-C, SIM, lights','on the back edge',640,1062,[((690,1057),(596,940))])
bx,by=q('balance')
svg+=f'<line x1="540" y1="455" x2="540" y2="690" stroke-dasharray="7 8" style="opacity:.8"/><circle cx="{bx}" cy="{by}" r="11"/>'
txt+='<div class="l" style="left:232px;top:596px"><b>Balance point</b><span>2 mm from the middle</span></div>'
txt+='<div class="on" style="left:400px;top:724px">Our board</div><div class="on" style="left:728px;top:590px">Battery</div>'
css='''@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf);font-weight:600}@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-Medium.otf);font-weight:500}
*{box-sizing:border-box;margin:0}body{width:1080px;background:#0c0c0d;color:#fff;font:500 26px/1.25 I;padding:52px 0 40px}h1{font:600 64px/1 I;padding:0 40px 36px}
section{position:relative;height:1157px;overflow:hidden}section>*{position:absolute}img,svg{left:0;top:0}img{width:1080px}line{stroke:#fff;stroke-width:2.5}circle{fill:#de5a12;stroke:#fff;stroke-width:2.5}
.l{white-space:nowrap;background:rgba(12,12,13,.84);border-radius:14px;padding:10px 18px 12px}.l b{display:block;font:600 32px/1.2 I}.l span{display:block;color:#c3c6cc}.on{transform:translate(-50%,-50%);font:600 44px/1 I;white-space:nowrap}p{padding:30px 40px 0;color:#8f9299;font-size:27px}'''
open(D+'inside.html','w').write(f'<!doctype html><meta charset=utf8><style>{css}</style><h1>Inside, lid off</h1><section><img src="data:image/png;base64,{base64.b64encode(open(D+"inside.png","rb").read()).decode()}"><svg width="1080" height="1157">{svg}</svg>{txt}</section><p>Front at the top. 3D design, not built yet.</p>')
