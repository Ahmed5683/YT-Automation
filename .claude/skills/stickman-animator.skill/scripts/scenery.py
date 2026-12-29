"""Hand-drawn coloured backgrounds that sketch themselves in.
Background(kind).draw(d, cam, t, p): p from 0 to 1 is how much has been drawn.
kind: park, rain, sunset, night, autumn, lake, garden, room. Ground is at y=1300."""
import math,random
from rig import INK,SS,rough,stroke
G=1300
PENCIL=(80,72,66)
def mix(a,b,u): return tuple(int(x+(y-x)*u) for x,y in zip(a,b))
def blob(cx,cy,rx,ry,bumps=9,n=40):
    return [(cx+rx*(1+.09*math.sin(a*bumps))*math.cos(a),cy+ry*(1+.09*math.sin(a*bumps))*math.sin(a)) for a in (i*2*math.pi/n for i in range(n+1))]
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]

class Background:
    SKY=dict(park=(205,232,247),rain=(184,194,206),sunset=(252,206,160),night=(122,134,182),
             autumn=(244,226,196),lake=(214,236,244),garden=(222,240,250),room=(238,222,196))
    def __init__(s,kind='park',seed=3):
        s.kind=kind; s.items=[]; r=random.Random(seed); s.sky=s.SKY[kind]
        add=lambda pts,fill=None,w=6,c=PENCIL: s.items.append((pts,fill,w,c))
        if kind=='room':
            add(rect(-400,G,1500,2300),(196,154,112))
            for x in range(-300,1500,220): add([(x,G),(x-140,2000)],w=4)
            add(rect(90,480,420,840),(140,158,204),9)
            add([(255,480),(255,840)],w=7); add([(90,660),(420,660)],w=7)
            add(blob(340,560,34,34,0),(255,240,180))
            add(rect(720,520,960,700),(255,250,240),8); add([(740,680),(810,600),(850,650),(900,570),(940,680)],(150,184,140))
            add([(940,G),(940,1080)],w=9); add([(870,1080),(1010,1080),(980,990),(900,990),(870,1080)],(242,196,96))
            add(rect(60,1190,180,G),(184,112,84))
            for dx in (-60,0,60): add([(120,1190),(120+dx*.6,1100),(120+dx,1050)],w=7,c=(70,128,70))
            return
        grass=dict(autumn=(214,170,92),night=(78,112,98),rain=(130,158,120),sunset=(150,156,92)).get(kind,(152,196,112))
        far=mix(grass,s.sky,.45); leaf=dict(autumn=(222,126,52),night=(70,104,100),sunset=(122,124,72),rain=(102,136,104),garden=(244,170,190)).get(kind,(104,164,92))
        if kind=='night':
            add(blob(850,420,80,80,0),(250,244,205))
            for _ in range(22):
                x,y=r.uniform(-100,1180),r.uniform(150,800); add([(x-12,y),(x+12,y)],w=4,c=(255,250,215)); add([(x,y-12),(x,y+12)],w=4,c=(255,250,215))
        elif kind!='rain':
            sy=900 if kind=='sunset' else 420
            add(blob(860,sy,85,85,0),(255,150,80) if kind=='sunset' else (255,214,90))
            if kind!='sunset':
                for i in range(10):
                    a=i*math.pi/5; add([(860+115*math.cos(a),sy+115*math.sin(a)),(860+160*math.cos(a),sy+160*math.sin(a))],w=6,c=(232,166,40))
        cloud=(150,160,176) if kind=='rain' else (170,178,214) if kind=='night' else (255,255,252)
        for cx,cy,k in ((200,450,1),(620,600,.7))+(((900,430,1.1),) if kind=='rain' else ()):
            add(blob(cx,cy,140*k,58*k,7),cloud,5)
        if kind not in('lake',):
            for base,amp,col,ph in ((1040,110,far,0),(1150,80,mix(grass,far,.4),2.4)):
                ridge=[(x,base+amp*math.sin(x/230+ph)) for x in range(-400,1501,80)]
                add(ridge+[(1500,G),(-400,G),ridge[0]],col,5)
        else:
            add([(-400,1010),(-60,850),(230,1000),(520,780),(840,1000),(1100,870),(1500,1010),(-400,1010)],far,6)
            add(rect(-400,1010,1500,1220),(130,188,220),5)
            for i in range(14):
                x,y=r.uniform(-100,1100),r.uniform(1035,1190); add([(x,y),(x+30,y-6),(x+60,y)],w=4,c=(240,250,255))
        add(rect(-400,1220 if kind=='lake' else G-20,1500,2300),grass,6)
        for tx,k in ((70,1.0),(1020,.85)):
            top=G-430*k
            add([(tx-26*k,G),(tx-16*k,top+110),(tx+16*k,top+110),(tx+26*k,G),(tx-26*k,G)],(150,108,76),7)
            add([(tx,top+250*k),(tx+60*k,top+170*k)],w=8)
            add(blob(tx,top,150*k,165*k,11),leaf,7)
            for _ in range(5): add(blob(tx+r.uniform(-90,90)*k,top+r.uniform(-90,90)*k,14,9,0),mix(leaf,(255,255,255),.3),3)
        for _ in range(34):
            x,y=r.uniform(-200,1300),r.uniform(G+25,1880); add([(x-14,y-18),(x,y),(x+4,y-28),(x+8,y),(x+22,y-16)],w=4,c=mix(grass,(20,60,20),.55))
        if kind in('park','garden','lake'):
            for _ in range(10 if kind!='garden' else 26):
                x,y=r.uniform(-60,1140),r.uniform(G+40,1500); add([(x,y),(x,y+34)],w=4,c=(70,128,70))
                add(blob(x,y,14,14,5,20),r.choice([(240,120,120),(250,210,90),(190,150,230),(255,255,255)]),3)
        if kind=='autumn':
            for _ in range(20):
                x,y=r.uniform(-60,1140),r.uniform(G+20,1600); add(blob(x,y,18,10,3,16),r.choice([(222,120,50),(196,80,46),(236,178,60)]),3)
        if kind in('park','sunset','garden'):
            for x,y in ((430,380),(510,430),(360,450)): add([(x-30,y),(x-12,y-16),(x,y),(x+12,y-16),(x+30,y)],w=5)
        s.lengths=[sum(math.dist(a,b) for a,b in zip(p,p[1:]))+90 for p,*_ in s.items]

    def draw(s,d,cam,t,p=1.0):
        if not hasattr(s,'lengths'): s.lengths=[sum(math.dist(a,b) for a,b in zip(q,q[1:]))+90 for q,*_ in s.items]
        paper=(250,247,238); wash=max(0,min(1,p*1.6))
        d.rectangle((0,0,d.im.size[0],d.im.size[1]),fill=mix(paper,s.sky,wash))
        left=max(0,p)*sum(s.lengths) if p<1 else float('inf'); tip=None
        for (pts,fill,w,c),L in zip(s.items,s.lengths):
            if left<=0: break
            u=min(1,left/L); left-=L
            q=rough(pts,2.6,36)
            if u<1: q=q[:max(2,int(len(q)*u))]; tip=q[-1]
            elif fill: d.polygon([cam.p(v) for v in q],fill=fill)
            stroke(d,cam,q,w,c)
        if tip:   # pencil at the drawing point
            x,y=tip
            for pts,col in (([(x,y),(x+24,y-52),(x+52,y-24)],(232,200,160)),([(x+24,y-52),(x+120,y-148),(x+148,y-120),(x+52,y-24)],(246,190,60))):
                d.polygon([cam.p(v) for v in pts],fill=col,outline=INK,width=int(4*SS))
            d.polygon([cam.p(v) for v in ((x,y),(x+9,y-20),(x+20,y-9))],fill=INK)
