"""Foundation shear sequence. Independent rigid ice floes share a broken seam."""
from random import Random
from forge import Batch, Vector, cos, sin, tau, polar, move, turn, size, light
from weather import burst

def pack():
    rng = Random(426)
    b = Batch()
    b.box('black',(0,-204,-.029),(80,54,.31))
    b.finish('Subglacial void')
    # x increases left to right, d increases toward the travelling camera.
    line = [(0,0)]
    for i in range(1,37):
        line.append((sin(i*.58)*1.27+rng.uniform(-.63,.63)+.13*i,i*1.5))
    for s in (-1,1):
        outer = [(x+s*(rng.uniform(1.6,3.6)+d*.018),d+rng.uniform(-.24,.24))
                 for x,d in line]
        mid = [(x+s*rng.uniform(2.9,6.2),d+rng.uniform(-.46,.46)) for x,d in outer]
        end = [(42*s,d) for x,d in line]
        for layer,(inside,outside) in enumerate([(line,outer),(outer,mid),(mid,end)]):
            for i in range(0,36,2):
                a,d = inside[i]
                b = Batch()
                top = rng.uniform(.774,.834)
                center = Vector((a,-177-d,top))
                loop = inside[i:i+3]+list(reversed(outside[i:i+3]))
                if s<0:
                    loop.reverse()
                hi = [Vector((x,-177-y,top+rng.uniform(-.05,.05)))-center for x,y in loop]
                small = sum(hi,Vector((0,0,0)))/len(hi)
                rim = [v.lerp(small,.018) for v in hi]
                base = [v+Vector((0,0,-.78)) for v in hi]
                b.loft('firn' if (i+layer)%5==1 else 'ice',[base,hi,rim])
                if layer==2 or rng.random()<.49:
                    b.loft('frost',[[v+Vector((0,0,.018)) for v in rim],
                           [v.lerp(small,.13)+Vector((0,0,.11)) for v in rim]])
                floe = b.finish('Raft | %02d'%i,center)
                f = 152+max(0,i-4)//2+layer*2
                if i<=2:
                    continue
                amp = (.99,.41,.066)[layer]*rng.uniform(.63,1.24)
                off = Vector((s*amp*.93,-amp*.39,amp))
                move(floe,[(f,center),(f+4,center+off),(f+9,center+Vector((s*.84,0,.19))*amp),
                           (f+13,center+Vector((s*1.09,-.13,.38))*amp)])
                turn(floe,1,[(f,0),(f+5,s*amp*.218),(f+10,s*amp*.032),(f+14,s*amp*.098)])
                turn(floe,0,[(f,0),(f+6,amp*.126),(f+11,-amp*.036)])
    # Loose crystals spring up from the advancing joint, then fall back.
    for i in range(110):
        j = rng.randint(5,20)
        x,d = line[j]
        p = Vector((x+rng.uniform(-.62,.62),-177-d,.82))
        b = Batch()
        r = rng.uniform(.046,.34)
        b.loft('firn' if i%3 else 'ice',[[polar(r*factor*rng.uniform(.48,1.15),a*tau/5,h*r)
                   for a in range(5)] for h,factor in ((-.59,1),(.68,.73))])
        o = b.finish('Spall')
        f = 150+j//2+rng.randint(0,4)
        v = Vector((rng.uniform(-5.3,5.3),rng.uniform(-4,3),rng.uniform(2,8.4)))
        move(o,[(f+t,p+v*t/24-Vector((0,0,5.5*(t/24)**2))) for t in range(0,32,2)],True)
        turn(o,i%3,[(f,0),(f+27,rng.uniform(-9,9))],True)
        size(o,[(f-1,.01),(f,1)])

def valves():
    b = Batch()
    for s in (-1,1):
        x = s*12.6
        b.box('iron',(x,-180.8,2.14),(6,7,3.83),.71)
        b.box('steel',(x,-181.3,4.05),(5.7,6,.39),.36)
        for dx in (-2.36,2.36):
            b.box('ochre',(x+dx,-184.22,2.87),(.58,.25,2.38))
            b.box('amber',(x+dx,-184.54,3.76),(.35,.42,.29))
        for z in range(6):
            b.box('black',(x,-184.33,1.53+z*.356),(3.67,.32,.15))
        b.cyl('iron',2.41,4.21,4.71,32,x=x,y=-181.5)
        b.cyl('brass',1.94,4.61,4.92,32,x=x,y=-181.5)
        b.cyl('black',1.66,4.91,4.97,32,x=x,y=-181.5)
        for i in range(16):
            a = i*tau/16
            b.cyl('chrome',.145,4.7,4.88,6,x=x+2.18*cos(a),y=-181.5+2.18*sin(a))
        for y in (-1,1):
            b.pipe('steel',[(x+s*2.2,-181+y,3),(x+s*5,-181+y,3),
                            (x+s*7,-181+y,5),(x+s*7,-181+y,20),(x+s*3,-176+y,27)],.56,16)
        b.rail((x-3,-184.4,4.26),(x+3,-184.4,4.26),1.19,1.4,.071)
        lid = Batch()
        lid.cyl('iron',1.99,0,.46,32)
        lid.cyl('ochre',1.61,.41,.67,32)
        lid.cyl('frost',1.46,.66,.77,32)
        lid.cyl('chrome',.33,-3.56,.1,16)
        o = lid.finish('Relief spindle',(x,-181.5,4.92))
        move(o,[(154,(x,-181.5,4.92)),(161,(x,-181.5,7.62)),(166,(x,-181.5,7.36))])
        light('Steam backlight',(x,-178.6,8.35),(1,.478,.186),[(151,40),(162,12600)],1.8)
    b.finish('Emergency blowdown')
    rng = Random(290)
    jets = []
    for s in (-1,1):
        for j in range(11):
            x = s*12.6
            jets.append((156+j,13,(x,-181.5,5.35),
                   (x+s*rng.uniform(-2,6),rng.uniform(-192,-184),rng.uniform(10,21)),rng.uniform(3.91,7.2),6.97))
    burst('vapour',jets)
    bursts = []
    for j in range(12):
        p = (j*.24,-184-j*2.3,1)
        bursts.append((152+j,11,p,(p[0]+1,p[1]-.67,1.82),2.05,1.09))
    burst('powder',bursts)


def thrust_lock():
    """The underground shot ends on stored energy. Two rams seat the ground shoe."""
    b = Batch()
    for s in (-1,1):
        x = s*4.76
        b.box('iron',(x,-179,10.1),(3,3.46,17.7),.26)
        b.box('steel',(x,-180.1,12.6),(3.65,3.52,9.8),.33)
        b.cyl('iron',1.24,7.8,18,20,x=x,y=-181.71)
        b.cyl('brass',1.43,7.3,8.9,20,x=x,y=-181.71)
        b.cyl('steel',1.34,7.01,7.43,20,x=x,y=-181.71)
        for z in (10,10.61,15,15.61,16.22):
            b.cyl('steel',1.36,z,z+.26,20,x=x,y=-181.71)
        for side in (-1,1):
            y = x+side*1.36
            b.pipe('brass',[(y,-181.9,9),(y,-181.9,16.51),(y,-181,18.33),(y,-179,18.33)],.16)
        for z in range(4,18,2):
            b.box('lamp',(x+s*1.72,-181.87,z),(.21,.29,.5))
    b.finish('Lock | hydraulics',bevel=.023)
    b = Batch()
    for s in (-1,1):
        x = s*4.76
        b.cyl('chrome',.914,2,11,24,x=x,y=-181.71)
        b.cyl('iron',1.366,1.47,3.69,24,x=x,y=-181.71)
        b.rod('steel',(x,-182.88,2.65),(x,-183.31,2.65),.746,16)
        b.rod('iron',(x,-183.26,2.65),(x,-183.38,2.65),.556,10)
        for i in range(8):
            a = i*tau/8
            x1,z1 = x+.57*cos(a),2.65+.57*sin(a)
            b.rod('chrome',(x1,-183.28,z1),(x1,-183.43,z1),.086,6)
    b.box('iron',(0,-181.2,1.48),(13.4,3.87,1.6),.37)
    b.box('steel',(0,-181.2,.91),(13.57,4.19,.42),.3)
    b.box('black',(0,-181.2,1.72),(12.64,4.09,.82))
    b.box('frost',(0,-181.2,2.33),(6.8,3.64,.16),.16)
    for j in range(16):
        x = j*.71-5.31
        b.beam('ochre',(x-.17,-183.295,1.33),(x+.18,-183.295,2.115),.107,.34,up=(0,1,0))
    shoe = b.finish('Seismic shoe',bevel=.039)
    move(shoe,[(148,(0,0,3.27)),(150,(0,0,2.39)),(152,(0,0,.071)),(153,(0,0,.28)),
               (155,(0,0,.06)),(159,(0,0,.18)),(163,(0,0,.05)),(168,(0,0,.15)),(173,(0,0,.05))])
    light('Bay',(0,-181,5.8),(.36,.74,1),[(149,73),(153,1750),(158,750)],2)
    burst('powder',[(152+i%3,14,(x,-183,.92),(x*1.92,-188,1.41),2.91,1.89)
                    for i,x in enumerate([-6,-4,-2,2,4,6])])
