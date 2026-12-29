"""10 second example. Usage: python3 sample.py out.mp4 [voice1.wav voice2.wav]"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from rig import *
from scenery import Background
G=1300
def wall(d,cam,y):
    for r in range(11):
        top=y+r*80
        for c in range(-1,2):
            x=540-90+c*90+(45 if r%2 else 0)
            x0,x1=max(450,x),min(630,x+90)
            if x1>x0: d.rectangle([*cam.p((x0,top)),*cam.p((x1,top+80))],fill=(190,92,70),outline=INK,width=int(7*cam.z*SS))

BG=Background('park')
def draw(t):
    boil(t)
    im=Image.new('RGB',(W*SS,H*SS),PAPER); d=ImageDraw.Draw(im)
    shake=30*(1-seg(t,4.9,5.5)) if t>=4.9 else 0
    if t<5.9: cam=Cam(540,lerp(1000,960,seg(t,0,2)),lerp(1.12,1,seg(t,0,2)),shake,t)
    elif t<8: cam=Cam(260,800,lerp(1.5,2.1,seg(t,5.9,8)))       # close-up, hard cut
    else: cam=Cam(lerp(820,540,seg(t,8.6,9.8)),lerp(850,960,seg(t,8.6,9.8)),lerp(1.7,1,seg(t,8.6,9.8)))
    BG.draw(d,cam,t,seg(t,0,1.6))
    # reacher
    ax=lerp(90,290,seg(t,.2,1.8)); walking=.2<t<1.8
    reach=seg(t,1.3,1.9)*(1-seg(t,5.4,6))
    hands=None
    if reach>0: hands=(lp((-90,170),(-80,150),reach),lp((90,170),(190,20),reach))
    face='happy' if t<2.8 else 'shock' if t<5.9 else 'sad'
    jump=math.sin(math.pi*clamp((t-4.9)/.45))*90
    head,neck=figure(d,cam,ax-seg(t,4.9,5.3)*40,G,face,1,lean=reach*30,walk=t*11 if walking else None,hands=hands,t=t,jump=jump,droop=seg(t,6.2,7.2)*35)
    # the one who detaches
    leaving=2.9<t<4.4
    bx=lerp(720,880,seg(t,2.9,4.4))
    bface='happy' if t<2.3 else 'flat' if t<8.6 else 'sad'
    blook=-1 if t<2.6 or t>8.8 else 1
    figure(d,cam,bx,G,bface,blook,walk=t*9 if leaving else None,t=t+1,droop=seg(t,8.8,9.6)*30)
    heart(d,cam,(505,640+math.sin(t*4)*10),75*pop(t,1.8)*(1 if t<5 else 0),split=seg(t,3.2,3.8)*45)
    if 4.55<=t:
        y=lerp(-900,G-880,clamp((t-4.55)/.35)**3); wall(d,cam,y)
        if 4.9<t<5.6:
            u=(t-4.9)/.7
            for i in range(10):
                s=-1 if i%2 else 1
                circle(d,cam,(540+s*(100+u*(80+i*25)),G-20-i*7*u),28*(1-u),fill=(205,198,185),outline=None)
    if 6.6<t<8:
        u=((t-6.6)*1.3)%1
        circle(d,cam,(head[0]+52,head[1]+5+u*95),13*(1-u*.4),fill=BLUE,outline=None)
    if im.size != (W, H):
    im = im.resize((W, H), Image.Resampling.BILINEAR)
    for a,b,s,c in ((.2,2.5,'You reach out.',INK),(2.6,4.5,'They pull away.',INK),(4.9,5.9,'SLAM.',RED),(6.0,8.0,'It hurts.',INK),(8.3,10,'Maybe for both.',RED)):
        if a<=t<b: caption(im,s,t-a,color=c)
    return im

sounds=[(x,'step') for x in (.35,.64,.92,1.21,1.5,3.0,3.35,3.7,4.05)]+[(1.8,'pop'),(2.6,'whoosh'),(3.25,'pop'),(4.55,'whoosh'),(4.9,'slam'),(5.9,'whoosh'),(6.7,'sad')]
voices=list(zip((.4,8.1),sys.argv[2:4]))
render(sys.argv[1],10,draw,sounds,voices)
