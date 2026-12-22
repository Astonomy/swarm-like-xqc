"""High-altitude regional miniature and heavy lifters."""
from random import Random
from math import atan2, sqrt
from forge import tau, rad, Batch, Vector, turn, copy_mesh, size, move, light
from basin import ridges, value
from weather import cloud_bank, nozzle, flame
import crown

ARRAY = [(0,-119,203),(-166,-49,227),(173,-39,231),(-77,109,235),(101,101,238),
         (-302,144,242),(310,151,244),(-156,295,246),(207,286,248),(-12,321,250),
         (-484,413,252),(451,452,254),(-222,563,256),(130,606,257)]
RATIO = .108

def lifter():
    b = Batch()
    # Armoured freighter with tandem variable bypass nacelles and swept box spars.
    b.prism('iron',[(-10,-.37),(-8,-1.78),(7,-1.78),(11,-.56),(11,.4),(7,2),(-6,2),(-10,.74)],0,4.8)
    b.prism('hull',[(-9,.59),(9.94,.59),(7,2.23),(-6,2.23)],0,5.04)
    b.prism('glass',[(8.87,.95),(10,.95),(7.54,2),(6.77,2)],0,5.13)
    b.box('iron',(0,0,2.22),(11.6,3.51,.47),.39)
    for j in range(8):
        x = -5+j*1.36
        b.box('steel',(x,0,2.48),(.92,2.92,.18),.11)
        b.box('iron',(x,0,-1.79),(.97,4.95,.16))
    for s in (-1,1):
        b.box('ochre',(1,2.45*s,.45),(14,.22,.72))
        b.box('black',(1,2.45*s,-.44),(12,.24,.84))
        for j in range(6):
            b.box('office',(j*1.9-3,2.59*s,-.34),(1,.12,.32))
        b.loft('iron',[[(-4,s*2,-.6),(5,s*2,-.6),(1,s*11,.47),(-3,s*11,.47)][::s],
                       [(-4,s*2,.7),(5,s*2,.7),(1,s*11,1.17),(-3,s*11,1.17)][::s]])
        b.beam('hull',(3,s*2,.76),(.17,s*10.5,1.16),1.72,.37)
        b.beam('steel',(-2.4,s*2,.71),(-2.4,s*11,1.22),1.03,.34)
        for j in range(4):
            y = s*(3.24+j*.88)
            b.box('ochre' if j%3 else 'iron',(-.39,y,.84+j*.067),(2,.65,.32))
        y = s*8.16
        for x in (-5,3.85):
            b.rod('iron',(x-2.47,y,.42),(x+2.23,y,.42),1.7,16)
            b.rod('hull',(x-1.5,y,.42),(x+1.53,y,.42),1.81,16)
            b.rod('oxide',(x+.69,y,.42),(x+1.35,y,.42),1.85,16)
            b.rod('black',(x+2.21,y,.42),(x+2.44,y,.42),1.58,16)
            b.rod('steel',(x-2.39,y,.42),(x-3.24,y,.42),1.54,16,1.18)
            b.rod('blue',(x-3.26,y,.42),(x-3.34,y,.42),1.06,16)
            for yy in (-.82,.82):
                b.box('iron',(x,y+yy,1.97),(2.73,.26,.32))
        b.beam('iron',(-7,2*s,.31),(-10,s*5,4.26),2.11,.68)
        b.beam('ochre',(-9.1,4.17*s,3.2),(-9.5,s*4.6,3.78),2.21,.76)
        b.box('red',(-10,5*s,4.4),(.38,.27,.23))
        b.box('lamp',(.76,11*s,.74),(.36,.25,.27))
        for y in (1.36,3.1):
            b.rod('black',(-6.3,s*y,0),(-10.3,s*y,.15),1.14,16)
            b.rod('chrome',(-9.8,s*y,.13),(-10.94,s*y,.2),1,16,.86)
            b.rod('blue',(-11,s*y,.2),(-11.09,s*y,.2),.728,16)
    b.box('red',(-6.31,0,2.41),(.56,.63,.38))
    return b.finish('Sirocco | heavy lift',bevel=.056)

def squadron(final):
    model = lifter()
    if final:
        routes = [
           ((56,-303,136),(320,-222,125),1.4),
           ((96,-284,156),(355,-203,145),.7),
           ((45,-335,131),(306,-254,120),.72),
           ((49,-248,137),(309,-167,126),.61)]
        frames = (222,288)
    else:
        routes = [((-196,50,239),(-85,93,248),1.45),
                  ((-179,82,242),(-68,125,251),1.23),
                  ((-225,62,229),(-114,105,238),1.27)]
        frames = (52,107)
    for i,(a,b,k) in enumerate(routes):
        o = model if not i else copy_mesh(model,a)
        o.scale = (k,k,k)
        o.rotation_euler.z = atan2(b[1]-a[1],b[0]-a[0])
        move(o,list(zip(frames,[a,b])),True)
        turn(o,0,[(frames[0],rad(-9+i)),(frames[1],rad(13-i))])
        if final and i==0:
            for y in (-2.3,2.3):
                light('Drive',(-11.78,y,.21),(.23,.7,1),180,1.21,o)

def relief():
    b = Batch()
    rng = Random(351)
    n = 201
    for i in range(n):
        for j in range(n):
            x = (j-100+rng.uniform(-.37,.37))*16
            y = (i-50+rng.uniform(-.37,.37))*16
            d = sqrt(min((x-u)**2+(y-v)**2 for u,v,f in ARRAY))
            edge = max(0,min(1,(d-27)/115))
            r = ridges(x/197+3,y/197)
            z = r*edge*(62 if d<230 else min(235,d*.35))
            z -= .00005*y*y*max(0,min(1,(y-630)/300))
            b.verts([(x,y,z-1.43)])
            if i and j:
                k = i*n+j
                for face in [(k-n-1,k-n,k),(k-n-1,k,k-1)]:
                    u,v,w = [Vector(b.v[h]) for h in face]
                    normal = (v-u).cross(w-u).normalized()
                    m = 'massif'
                    if d<74 and r<.42:
                        m = 'basalt' if d<46 else 'firn'
                    if normal.z>.93 and value(x/92,y/88)>.56:
                        m = 'ice'
                    b.face(m,face,True)
    b.finish('Cryosphere | rift province')
    b = Batch()
    for i,(x,y,f) in enumerate(ARRAY):
        # Scattered roads, town lights and concentric service circles.
        b.frame((x,y,0))
        b.cyl('iron',28,-2,.02,56)
        for r in (18,22,28):
            b.ring('steel',r-.74,r,.17,.36)
        for j in range(84):
            a = tau*j/84
            r = rng.uniform(19,34)
            b.frame((x,y,0),a)
            h = rng.uniform(.4,3.1)
            b.box('iron',(r,0,h*.41),(rng.uniform(2,6),1.5,h))
            b.box('office' if j%4 else 'lamp',(r+1,0,h),(.72,.52,.27))
            if j%7==0:
                b.box('iron',(41,0,.06),(34,1.3,.42))
                for d in (29,34,40,47,54):
                    b.box('amber',(d,.59,.45),(.5,.4,.32))
        for u,v,t in ARRAY[i+1:]:
            if (u-x)**2+(v-y)**2<235**2:
                b.frame()
                b.beam('iron',(x,y,.37),(u,v,.37),2.53,1)
                for j in range(12):
                    b.box('office',(x+(u-x)*j/12,y+(v-y)*j/12,1),(.83,.79,.32))
    b.finish('Geothermal roadways')

def cluster():
    base = crown.distant()
    segment = crown.cap_low()
    petals = crown.vanes_low()
    jet = nozzle()
    ignition = flame()
    b = Batch()
    b.cyl('hot',41,243,252,48)
    iris = b.finish('Hot well')
    rng = Random(381)
    for i,(x,y,f) in enumerate(ARRAY):
        p = (x,y,0)
        s = RATIO*rng.uniform(.93,1.07)
        for part in (base,petals):
            unit = part if i==0 else copy_mesh(part,p)
            unit.scale = (s,)*3
            unit.location = p
        for j in range(8):
            unit = segment if not (i or j) else copy_mesh(segment,p)
            unit.scale = (s,)*3
            unit.location = p
            unit.rotation_euler.z = j*tau/8
        stream = jet if not i else copy_mesh(jet,p)
        stream.visible_shadow = False
        stream.location = (x,y,246*s)
        k = s*26.4
        h = rng.uniform(412,578)
        size(stream,[(f,.004),(f+6,(k*.91,k*.91,49)),(f+13,(k*1.15,k*1.15,197)),
                     (f+24,(k,k,h*.76)),(f+40,(k*.93,k*.93,h))])
        turn(stream,2,[(f,i*.55),(f+70,i*.55-1.94)],True)
        burn = ignition if not i else copy_mesh(ignition,p)
        burn.visible_shadow = False
        burn.location = (x,y,232*s)
        size(burn,[(f-4,.005),(f+3,(k*1.56,k*1.56,21)),(f+10,(k*.92,k*.92,13)),(f+26,(k*.83,k*.83,8))])
        hot = iris if not i else copy_mesh(iris,p)
        hot.location = p
        size(hot,[(f-3,.0001),(f+1,s)])
        light('Atmospheric scatter',(x,y,35),(.193,.648,1),[(f,0),(f+10,19600),(f+19,11200)],8)
        light('Surface scatter',(x,y,27),(1,.42,.17),[(f-3,0),(f+3,12100),(f+15,2400)],4)

def overcast():
    rng = Random(111)
    clouds,thin = [],[]
    # Clear lanes above the nearest three craters, thicker cirrocumulus at the edges.
    for cx,cy,w,d,h in [(-235,-157,78,50,44),(243,-158,97,53,41),
            (-80,-9,68,46,22),(103,5,65,45,29),(-246,73,83,56,39),(251,75,89,51,32),
            (-14,149,58,54,29),(174,194,78,46,47),(-151,210,101,55,37),
            (-411,26,161,88,74),(434,193,173,116,72),(-402,286,92,66,47),
            (-50,390,163,130,67),(254,418,139,118,51),(-316,584,155,121,61),
            (484,614,207,181,74),(71,854,360,174,92),(-570,820,365,188,122),
            (-43,-258,79,48,22),(167,-304,89,58,32),(-266,-365,160,104,56)]:
        for j in range(4):
            r = rng.uniform(.52,1)
            clouds.append((cx+rng.uniform(-.54,.54)*w,cy+rng.uniform(-.5,.5)*d,
                           20+r*h*rng.uniform(.36,1.06),w*r,d*r,h*r))
        thin.append((cx+21,cy,31,1.69*w,1.3*d,h*.72))
    cloud_bank('cloud',clouds,(13,-1,2))
    cloud_bank('cirrus',thin,(17,-4,1))

def build():
    relief()
    cluster()
    overcast()
    squadron(True)
