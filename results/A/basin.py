"""Glacial cirque, district heating plant, polar freight interchange."""
from math import floor, sqrt
from random import Random
from forge import Batch, obj, copy_mesh, polar, tau, sin, cos, move, turn

PLANTS = [(-678,401), (671,463), (-388,1126), (1050,-190),(-1190,-348),(239,1460)]
ROAD = -520

def hash2(x,y):
    n = (x*12737+y*58711) & 0xffffffff
    n = (n ^ (n>>13))*15731
    return ((n*(n*n*97+789221)+1376312589)&0xffffff)/16777216

def value(x,y):
    i,j = floor(x),floor(y)
    u,v = x-i,y-j
    u,v = u*u*(3-2*u),v*v*(3-2*v)
    return ((1-u)*hash2(i,j)+u*hash2(i+1,j))*(1-v)+((1-u)*hash2(i,j+1)+u*hash2(i+1,j+1))*v

def ridges(x,y):
    return sum((1-abs(2*value(x*s,y*s)-1))**2*w for s,w in
               [(1,.44),(2.13,.28),(4.18,.14),(8.63,.086),(17.5,.056)])

def land():
    b = Batch()
    rng = Random(901)
    b.box('snow',(0,0,-5.25),(4700,4700,10))
    # Polar mesh with subpixel-scale talus on the ridges. The first ring is buried.
    n = 640
    m = 90
    for j in range(m):
        for i in range(n):
            a = tau*(i+rng.uniform(-.32,.32))/n
            r = 1270+(j+rng.uniform(-.39,.39))*31
            x,y,_ = polar(r,a)
            wall = max(0,min(1,(r-1470+value(x/200,y/200)*300)/750))
            z = -31+wall*(35+1060*ridges(x/589+8,y/589+4))
            b.verts([(x,y,z)])
        if j:
            for i in range(n):
                k = j*n+i
                l = j*n+(i+1)%n
                for t in ((k-n,k,l),(k-n,l,l-n)):
                    b.face('massif',t,True)
    b.finish('Nunataks | headwall')
    b = Batch()
    for i in range(780):
        a = rng.random()*tau
        r = rng.uniform(1320,1660)
        x,y,_ = polar(r,a)
        if any((x-u)**2+(y-v)**2<195**2 for u,v in PLANTS):
            continue
        h = (32+125*value(x/320,y/320))*rng.uniform(.66,1.3)
        w = rng.uniform(24,75)
        b.frame((x,y,0),a+rng.uniform(-.5,.5))
        verts = [(cos(j*tau/7)*w,sin(j*tau/7)*w) for j in range(7)]
        roof = [(u*.78+12,v*.8,h+rng.uniform(-12,9)) for u,v in verts]
        b.loft('firn' if rng.random()<.8 else 'ice',[[(u,v,-3) for u,v in verts],roof])
        b.loft('snow',[[(u,v,z-.8) for u,v,z in roof],[(u*.93,v*.98,z+3.5) for u,v,z in roof]])
    b.finish('Blue seracs')
    # Sculpted windrows between installations.
    b = Batch()
    for i in range(1450):
        x,y = rng.uniform(-1410,1410),rng.uniform(-1320,1520)
        r = sqrt(x*x+y*y)
        if r<332 or abs(y-ROAD)<85 or abs(y+427)<30:
            continue
        b.frame((x,y,-1),rng.uniform(-.28,.17))
        w = rng.uniform(7,40)
        z = rng.uniform(.07,.54)*w
        vs = [(cos(j*tau/8)*w*2,sin(j*tau/8)*w) for j in range(8)]
        b.loft('basalt' if i%11==0 else 'snow',[[(u,v,-2) for u,v in vs],
                [(u*.49+8,v*.47,z*rng.uniform(.56,1)) for u,v in vs]])
    b.finish('Terminal moraine')

def city_unit(seed):
    b = Batch()
    rng = Random(seed)
    b.box('cement',(0,0,1),(117,83,4),3)
    b.box('snow',(0,0,3),(116,82,.61),3)
    for x in (-41,-12,16,43):
        for y in (-19,16):
            h = rng.choice([13,20,29,43,62,74])
            w = rng.uniform(19,25)
            b.box(rng.choice(['iron','cement','hull']),(x,y,h*.5+3),(w,30,h),1.3)
            b.box('iron',(x,y,h+2),(w+1.3,31,3),1)
            b.box('snow',(x,y,h+4),(w+1,31,1),1)
            for z in range(9,h,7):
                for s in (-1,1):
                    b.box('black',(x,y+s*15,z),(w*.87,1,3))
                    for u in (-1,0,1):
                        b.box(rng.choice(['glass','office','strip','glass']),
                              (x+u*w*.28,y+s*15.61,z),(w*.21,.3,1.24))
            for u in (-1,1):
                b.box('steel',(x+u*w*.36,y-15,h*.5+2),(1.26,2,h))
            for u in (-6,6):
                b.box('steel',(x,y+u,h+5.1),(w*.6,8,2.1))
            if h>=43:
                b.cyl('iron',1,h+4,h+17,8,.27,x,y)
                b.box('red',(x,y,h+17),(1.1,1.1,1.4))
    b.box('iron',(0,-40,12),(110,5,5))
    b.truss((-55,-43,9),(55,-43,9),5,.68,22)
    for x in (-50,-24,0,24,50):
        b.box('steel',(x,-40,5),(1.4,4,10))
    return b.finish('Heating district')

def refinery():
    b = Batch()
    for i in range(4):
        x = -45+i*30
        h = 43+16*(i%2)
        b.cyl('iron',12,0,h,20,x=x)
        b.cyl('hull',12,h*.34,h,24,10,x=x)
        for z in (6,h*.34,h-6,h):
            b.cyl('steel',12.5,z,z+1.65,24,x=x)
        b.cyl('snow',12,h+1.67,h+2.6,24,9,x=x)
        b.rod('iron',(x,0,h+2),(x,0,h+5),4)
        b.rod('oxide',(x,0,h+4),(x,0,h+23),3.26)
        for z in (11,17):
            b.rod('hull',(x,0,h+z),(x,0,h+z+3),3.4)
        b.box('red',(x-3,0,h+23),(1.4,1.4,1.6))
        for y in (-3,3):
            b.pipe('steel',[(x+y,-45,1),(x+y,-18,9),(x+y,-14,h-4),(x+y,-8,h-1)],1.36)
    b.truss((-60,-13,28),(60,-13,28),7,1,20,'iron','ochre')
    return b.finish('Pressure reservoir')

def crane():
    b = Batch()
    for a in (-3,3):
        for s in (-3,3):
            b.box('iron',(a,s,51),(1,1,102))
        for i in range(14):
            u = (-1)**i*3
            b.beam('steel',(u,a,i*7),(-u,a,i*7+7),.8)
            b.beam('steel',(a,u,i*7),(a,-u,i*7+7),.8)
    b.box('ochre',(0,0,103),(13,12,7))
    b.box('glass',(4,-6,104),(6,3,4))
    b.box('iron',(-21,0,101),(13,10,12))
    for s in (-2.6,2.6):
        b.truss((-27,s,107),(74,s,107),5,1.2,18,'ochre','steel')
        b.beam('iron',(-6,s,106),(0,s,126),1.5)
        for x in (-23,36,71):
            b.rod('iron',(x,s,112),(0,s,126),.27)
        b.rod('black',(50,s,107),(50,0,59),.18)
    b.box('ochre',(50,0,59),(3,2,4))
    b.box('red',(0,0,127),(1.3,1.3,1.4))
    return b.finish('Slewing derrick')

def cities():
    rng = Random(89)
    units = [city_unit(i*74) for i in range(3)]+[refinery()]
    positions = []
    for j in range(-6,9):
        for i in range(-8,9):
            x,y = i*143,j*134+53
            d = sqrt(x*x+y*y)
            if d<364 or d>1330 or -615<y<-360 or min((x-a)**2+(y-b)**2 for a,b in PLANTS)<242**2:
                continue
            if rng.random()<.59:
                positions.append((x,y,0))
    for i,pos in enumerate(positions):
        unit = units[i] if i<len(units) else copy_mesh(rng.choice(units),pos)
        unit.location = pos
        unit.rotation_euler.z = rng.choice([0,tau/2])
        unit.scale = (rng.uniform(.69,1),rng.uniform(.72,1),rng.uniform(.39,1.4))
    derrick = crane()
    for i,(x,y) in enumerate([(-202,-79),(182,144),(-215,115),(82,224),(-116,-200),(197,-149),
                                  (43,-342),(-300,-315),(-455,354),(-627,174),(-726,191),(-902,395)]):
        item = derrick if not i else copy_mesh(derrick,(x,y,0))
        item.location = (x,y,0)
        item.rotation_euler.z = i*2.4
        item.scale = (rng.uniform(.78,1.63),1,rng.uniform(.73,1.74))
    # Equipment shelters inside the circular road.
    b = Batch()
    for i in range(48):
        if i in (0,1,47):
            continue
        b.frame(polar(234,-tau/4+tau*i/48),-tau/4+tau*i/48)
        h = rng.uniform(6,26)
        b.box('iron',(0,0,h*.5),(46,24,h),1.6)
        b.box('snow',(0,0,h+.3),(47,24.6,.74),1.6)
        b.box('hull',(21,0,h*.5),(6,23,h*.81))
        for y in (-7,0,7):
            b.box('black',(24,y,h*.39),(1,6,h*.56))
            b.box('lamp',(25,y,h*.68),(.5,2.5,.54))
            b.box('steel',(-18,y,h+2),(7,4,3))
        for y in (-4,4):
            b.pipe('steel',[(-23,y,7),(-32,y,7),(-44,y,1),(-92,y,1)],1)
    b.finish('Module workshops')

def railways():
    b = Batch()
    for m,r,z,h in [('iron',307,23,5),('snow',307,26,1),('steel',306,27,1),('steel',300,27,1)]:
        b.ring(m,297 if m in ('iron','snow') else r-.9,r,z,h,176)
    for j in range(64):
        a = tau*j/64
        b.frame(polar(302,a),a)
        b.box('cement',(0,0,11),(7,4,23))
        for s in (-1,1):
            b.beam('iron',(0,0,12),(0,s*11,22),2,2)
            b.truss((s*5.4,0,21),(s*5.4-.74,29.6,21),4,.51,7)
        b.box('amber',(5.51,0,23),(1,2,1))
    b.finish('Switchyard | orbital viaduct')
    loop = obj('Orbital freight')
    b = Batch()
    for i in range(11):
        b.frame(polar(302,i*.072,27.48),i*.072)
        b.box('iron',(0,0,1),(8,21,2),1)
        b.box('ochre' if i in (0,10) else 'hull',(0,0,4.7),(7,20,6),1)
        b.box('snow',(0,0,7.8),(6,19,.68))
        for s in (-1,1):
            b.box('black',(s*3.47,0,5.4),(.22,18,2))
            b.box('office',(s*3.61,0,5.4),(.2,16,1))
    b.finish('Orbital freight | consist',parent=loop)
    turn(loop,2,[(1,-2.84),(222,-.45)],True)
    b = Batch()
    b.frame((0,-427,0))
    b.box('iron',(0,0,15.5),(2500,10,3))
    b.box('snow',(0,0,17.3),(2500,10,.65))
    for y in (-3,3):
        b.box('steel',(0,y,17.87),(2500,.8,.74))
    for x in range(-1240,1240,40):
        b.box('cement',(x,0,7),(5,7,15),1)
        b.box('iron',(x,0,13),(14,10,3))
        for s in (-1,1):
            b.beam('iron',(x,0,4),(x+s*12,0,14),3,1.9)
        b.truss((x,-5.3,14),(x+40,-5.3,14),3.6,.51,10)
        b.box('amber',(x,-5.5,15),(1,1,1))
    b.finish('East line')
    b = Batch()
    for i in range(9):
        x = i*23
        b.box('iron',(x,0,19.13),(22,7.8,2),.5)
        b.box('oxide' if i%4 else 'ochre',(x,0,22.4),(21,7,5),.6)
        b.box('snow',(x,0,25),(20,7,.51),.5)
        for j in range(-8,10,2):
            b.box('iron',(x+j,-3.5,22.5),(.28,.4,4.8))
        b.box('lamp',(x,-3.8,20.37),(8,.21,.35))
    train = b.finish('Heavy rail | cryogenics')
    move(train,[(1,(121,-427,0)),(70,(-66,-427,0)),(221,(-463,-427,0))],True)
