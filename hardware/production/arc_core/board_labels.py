import json,base64,html
"""Puts the plain-word labels on the pictures of board_picture.py. usage: board_labels.py DIR -> DIR/page.html, then take a screenshot"""
import sys;D=sys.argv[1]+'/';P=json.load(open(D+'points.json'));img=lambda k:'data:image/png;base64,'+base64.b64encode(open(D+k+'.png','rb').read()).decode()
W=1080;IW=620;IH=IW*1560/1240
def panel(k,ix,iy,h,labels,extra=''):
    q=lambda n:(ix+P[k][n][0]*IW,iy+P[k][n][1]*IH);svg='';txt=''
    for t,sub,x,y,al,buy,pts in labels:
        c='#de5a12' if buy else '#fff'
        for n,(sx,sy) in pts:
            a,b=q(n);svg+=f'<line x1="{sx}" y1="{sy}" x2="{a}" y2="{b}" stroke="{c}" stroke-width="2" opacity=".75"/><circle cx="{a}" cy="{b}" r="7" fill="{c}"/>'
        txt+=f'<div class="l {al}" style="{"left" if al!="r" else "right"}:{x}px;top:{y}px"><b style="color:{c}">{t}</b><span>{sub}</span></div>'
    return f'<section style="height:{h}px"><img src="{img(k)}" style="left:{ix}px;top:{iy}px;width:{IW}px">{extra(q) if extra else ""}<svg width="{W}" height="{h}">{svg}</svg>{txt}</section>'
def batt(q):
    p=[q(f'b{i}') for i in range(4)];x0=min(a for a,_ in p);x1=max(a for a,_ in p);y0=min(b for _,b in p);y1=max(b for _,b in p)
    return f'<div class="bat" style="left:{x0+8}px;top:{y0+6}px;width:{min(x1,W-36)-x0-12}px;height:{y1-y0-12}px"><b>Battery</b><span>sits in<br>this gap</span></div>'
L1=[('Power button','on top',505,4,'',0,[('button',(622,96))]),
 ('Camera plug','',60,60,'',0,[('camB',(285,90))]),
 ('Camera plug','',812,60,'',0,[('camA',(800,92))]),
 ('Mic plug','',900,196,'',0,[('mic',(890,222))]),
 ('Small chips','sound, button,<br>movement',40,250,'',0,[('chips',(262,275))]),
 ('Power parts','charge the battery,<br>feed everything',40,800,'',0,[('power',(230,790)),('power2',(330,838))]),
 ('USB-C','charging, back',560,900,'',0,[('usb',(640,892))]),
 ('4 lights','battery and status,<br>back',290,900,'',0,[('lights',(380,892))]),
 ('Battery plug','',800,770,'',0,[('battery',(790,796))])]
L2=[('4G','sends the live picture',40,20,'',1,[('lte',(250,112))]),
 ('Mic plug','',790,30,'',0,[('mic',(840,84))]),
 ('Storage','256 GB, keeps<br>the matches',838,380,'',1,[('storage',(828,405))]),
 ('Computer','runs the cameras,<br>follows play,<br>records',30,400,'',1,[('computer',(215,425))]),
 ('Fan plug','',330,900,'',0,[('fan',(385,892))]),
 ('SIM slot','push to click,<br>back',60,800,'',0,[('sim',(235,825))]),
 ('Wi-Fi','phone and upload',560,900,'',1,[('wifi',(600,892))])]
css='''@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf);font-weight:600}@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-Medium.otf);font-weight:500}
*{box-sizing:border-box;margin:0}body{width:1080px;background:#0c0c0d;color:#fff;font:500 28px/1.25 I;padding:52px 0 44px}
h1{font:600 64px/1 I;padding:0 40px}.key{display:flex;gap:44px;padding:26px 40px 0;color:#c9cbd0;font-size:30px}.key i{display:inline-block;width:18px;height:18px;border-radius:9px;margin-right:14px}
h2{font:600 40px/1 I;margin:44px 24px 0;padding:36px 16px 24px;border-top:2px solid #26272a}section{position:relative}section>*{position:absolute}svg{left:0;top:0}
.l{white-space:nowrap}.l b{display:block;font:600 36px/1.2 I}.l span{display:block;color:#b4b7bd}.bat{border:2px dashed #55585e;border-radius:18px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;color:#8f9299}.bat b{font:600 36px/1.2 I;color:#c9cbd0}
p{padding:34px 40px 0;color:#8f9299;font-size:27px}'''
open(D+'page.html','w').write(f'<!doctype html><meta charset=utf8><style>{css}</style><h1>Our own board</h1><div class="key"><span><i style="background:#de5a12"></i>bought ready-made, clicks on</span><span><i style="background:#fff"></i>built into our board</span></div><h2>Top side</h2>{panel("top",170,96,1000,L1,batt)}<h2>Underneath</h2>{panel("under",220,96,1000,L2)}<p>3D design, not built yet. Chip shapes are examples.</p>')
