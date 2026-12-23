"""Puts the labels on the picture from below. usage: bottom_labels.py DIR OUT.jpg (needs DIR/bottom.png and bottom.json from inside_picture.py)"""
import sys,json
from PIL import Image,ImageDraw,ImageFont
D,out=sys.argv[1]+'/',sys.argv[2];i=Image.open(D+'bottom.png').convert('RGB');P=json.load(open(D+'bottom.json'));W,H=i.size;d=ImageDraw.Draw(i)
f=lambda s,w='SemiBold':ImageFont.truetype(f'/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf',s);p=lambda k:(P[k][0]*W,P[k][1]*H)
def lab(x,y,t,sub,end):
    w=max(d.textlength(t,f(40)),d.textlength(sub,f(31,'Medium')));cx=x+w/2;d.line([(cx,y+(-14 if end[1]<y else 104)),end],fill='#ffffff',width=4) if end else 0
    d.rounded_rectangle((x-20,y-14,x+w+20,y+104 if sub else y+62),8,fill='#0c0c0d');d.text((x,y),t,font=f(40),fill='#ffffff');d.text((x,y+52),sub,font=f(31,'Medium'),fill='#c3c6cc')
sx,sy=p('screw');ox,oy=p('old')
lab(300,870,'Tripod screw','now at the balance point',(sx-6,sy+4));d.ellipse((sx-22,sy-22,sx+22,sy+22),outline='#de5a12',width=7)
lab(870,560,'Before','29 mm further forward',(ox+18,oy+2));d.ellipse((ox-15,oy-15,ox+15,oy+15),outline='#0c0c0d',width=5)
lab(1010,1260,'Fan','air goes in here',(960,1060));d.text((60,56),'Camera from below',font=f(62),fill='#ffffff');d.multiline_text((60,132),'Front at the top.\n3D design, nothing built yet.',font=f(31,'Medium'),fill='#a5a8ae',spacing=8)
i.crop((0,0,W,1420)).save(out,quality=90)
