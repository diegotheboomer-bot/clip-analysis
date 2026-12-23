"""Puts the pictures of back_picture.py on one labelled page. usage: back_labels.py DIR -> DIR/back.html, then take a screenshot"""
import sys,base64
D=sys.argv[1]+'/';img=lambda k:'data:image/png;base64,'+base64.b64encode(open(D+k+'.png','rb').read()).decode()
def lab(t,sub,x,y,a,b):       # text at x,y; line from a to b
    return f'<div class="l" style="left:{x}px;top:{y}px"><b>{t}</b><span>{sub}</span></div>',f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/><circle cx="{b[0]}" cy="{b[1]}" r="7"/>'
def pic(k,h,labels):
    q=[lab(*l) for l in labels];return f'<section style="height:{h}px"><img src="{img(k)}"><svg width="1080" height="{h}">{"".join(b for _,b in q)}</svg>{"".join(a for a,_ in q)}</section>'
CLOSED=[('4 lights','battery and status',110,540,(210,540),(395,368)),('Rubber cover','seals USB-C and SIM',560,540,(680,540),(672,345)),('Fingertip dip','to open it',800,90,(880,180),(850,330))]
OPEN=[('Rubber cover','stays attached',90,540,(220,540),(400,385)),('SIM slot','push to click in and out',560,540,(690,540),(655,405)),('USB-C','charging',800,90,(860,180),(690,305))]
css='''@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf);font-weight:600}@font-face{font-family:I;src:url(file:///usr/share/fonts/opentype/inter/InterDisplay-Medium.otf);font-weight:500}
*{box-sizing:border-box;margin:0}body{width:1080px;background:#0c0c0d;color:#fff;font:500 28px/1.25 I;padding:52px 0 40px}h1{font:600 64px/1 I;padding:0 40px 36px}
h2{font:600 40px/1 I;padding:40px 40px 24px}section{position:relative;overflow:hidden}section>*{position:absolute}img,svg{left:0;top:0}img{width:1080px}line{stroke:#fff;stroke-width:2.5}circle{fill:#de5a12;stroke:#fff;stroke-width:2.5}
.l{white-space:nowrap;background:rgba(12,12,13,.86);border-radius:14px;padding:12px 20px 14px}.l b{display:block;font:600 34px/1.2 I}.l span{display:block;color:#c3c6cc;font-size:26px}p{padding:32px 40px 0;color:#8f9299;font-size:27px}'''
open(D+'back.html','w').write(f'<!doctype html><meta charset=utf8><style>{css}</style><h1>Everything on the back</h1>{pic("case",675,[])}<h2>Cover closed</h2>{pic("closed",694,CLOSED)}<h2>Cover open</h2>{pic("open",694,OPEN)}<p>3D design, not built yet.</p>')
