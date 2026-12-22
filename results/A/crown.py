"""The Pelorus engine. All dimensions in metres, deck datum at z=0."""
from math import atan2
from forge import Batch, obj, polar, rad, tau, cos, sin, pi, copy_mesh, move, keys, turn, light, Vector
from palette import lit

FRONT = -pi/2
SECTOR = tau/8
LIFT = [(46,53),(57,47),(86,2),(92,.03),(95,0)]

def foundation(b,detail):
    # Continuous stepped skirt, recessed turbine floors, divergent upper duct.
    for m,r,z,h,end in [
        ('iron',139,0,6,136),('cement',126,6,42,90),('iron',91,48,12,90),
        ('basalt',83,60,8,79),('iron',77,68,28,65),('steel',66,96,6,65),
        ('iron',64,102,42,59),('steel',60,144,17,64),('iron',65,161,56,70)]:
        b.cyl(m,r,z,z+h,64,end)
    for z,r,h,m in [(7,135,2,'snow'),(47,95,2,'steel'),(58,94,2,'iron'),(60,94,1,'snow'),
                 (68,86,2,'steel'),(89,75,3,'iron'),(103,71,4,'hull'),(119,67,1,'amber'),
                 (123,68,5,'iron'),(138,67,2,'steel'),(150,70,4,'oxide'),(159,68,2,'office'),
                 (178,71,5,'steel'),(193,74,4,'iron'),(199,75,2,'steel'),(204,77,3,'iron'),
                 (208,81,4,'steel'),(215,84,6,'iron'),(218,82,1,'snow')]:
        b.ring(m,r-12,r,z,h)
    for i in range(32):
        b.frame(yaw=i*tau/32)
        b.beam('steel',(76,0,68),(64,0,97),2.5,4)
        b.beam('iron',(67,0,100),(62,0,145),5,7)
        b.beam('iron',(67,0,158),(72,0,209),6,9)
        b.box('hull' if i%4 else 'oxide',(71,0,186),(6,7.5,7))
        if detail:
            for y in (-5,5):
                b.pipe('steel',[(82,y,63),(70,y,100),(65,y,143),(67,y,171),(77,y,209)],.74)
                b.box('lamp',(75,y,200),(1,1,1))
            for z in (51,54,57):
                b.box('office' if (i+z)%4 else 'glass',(91,0,z),(1,11,.76))
            for z in (112,131,168):
                b.box('steel',(68,0,z),(3,7,1.15))
    for i in range(8):
        b.frame(yaw=FRONT+i*SECTOR)
        b.prism('iron',[(61,12),(164,2),(158,32),(114,65),(77,169),(60,171)],0,31)
        b.prism('cement',[(95,-4),(176,-4),(176,16),(160,36),(127,52)],0,39)
        b.box('iron',(147,0,27),(43,45,8),2)
        b.box('snow',(150,0,31.3),(38,45,.8),3)
        for s in (-1,1):
            y = s*16
            b.beam('iron',(148,y,26),(71,y,185),11,15)
            b.beam('hull',(147,y,39),(78,y,185),9,4)
            b.beam('snow',(148,y,42),(79,y,187),7.5,2)
            b.beam('oxide',(124,y,92),(115,y,112),9.8,5)
            b.rod('iron',(138,0,53),(138,y*1.66,53),10,16)
            b.rod('steel',(138,y*1.66,53),(138,y*1.74,53),7,16)
            b.box('red',(156,y,42),(1.2,1.2,2.2))
            b.pipe('steel',[(191,y*1.7,0),(166,y*1.7,19),(122,y*1.66,32),(82,y*1.55,116)],3,12)
        b.rod('black',(149,0,25),(75,0,175),10,16)
        b.rod('chrome',(147,0,45),(91,0,160),5,16)
        b.rod('iron',(149,0,42),(114,0,116),8,16)
        b.rod('ochre',(116,0,112),(113,0,118),8.4,16)
        b.box('iron',(77,0,178),(29,40,37),4)
        b.box('hull',(86,0,180),(13,30,21),3)
        b.box('black',(93,0,180),(2,24,12))
        for z in range(175,187,3):
            b.box('steel',(94,0,z),(1,24,1))
        b.box('frost',(77,0,197),(28,40,1),3)
        if detail:
            for s in (-1,1):
                y = 22*s
                b.truss((105,y,45),(75,y,123),14,1.5,7)
                for j in range(7):
                    b.beam('steel',(142-j*9,y,37+j*19),(137-j*9,y,48+j*19),1.5,8)
                b.box('iron',(135,y,13),(69,6,6))
                for j in range(2):
                    y1 = y+s*j*4
                    b.pipe('brass',[(199,y1,-2),(181,y1,18),(154,y1,30),(95,y1,143),(78,y1,150)],1.3)
            for j in range(3):
                z = 6+7*j
                b.box('iron',(176,0,z),(3,36,1.3))
                for u in (-1,1):
                    b.box('lamp',(177.6,u*12,z-.8),(.45,3,.48))
            b.box('black',(175.3,0,9),(5,17,20),1)
            for j in range(10):
                b.box('steel',(178,0,1+j*1.6),(1,14,.7))
            for y in (-9,9):
                b.box('ochre',(178,y,9),(2,2,18))
                for z in range(2,18,4):
                    b.box('black',(178.1,y,z),(2.1,2.1,1.55))
                b.box('red',(178,y,19),(1,1,1))
            b.box('steel',(179,0,20),(6,30,1))
            b.rail((181,-15,20.5),(181,15,20.5))
            b.box('snow',(168,0,28),(5,39,.75))
    b.frame()

def collar(b,detail=True):
    half = SECTOR/2-.009
    for m,ri,ro,z,h in [('iron',60,79,231,23),('steel',67,82,220,3),
                      ('ochre',70,81,224,4),('black',77,80,232,11),
                      ('ochre',64,82,240,5),('iron',61,78,244,3),('snow',65,78,245.7,.62)]:
        b.ring(m,ri,ro,z,h,12,-half,half)
    for i in range(8):
        a = (i-3.5)*.094
        b.frame(yaw=a)
        b.box('hull' if i in (1,6) else 'iron',(72,0,245.8),(9,7.1,1.4),.4)
        b.box('frost',(71,0,246.6),(6.7,6.4,.28),.5)
        b.box('steel',(82.1,-3.52,232),(3,1.2,21))
        b.beam('ochre',(82.3,-3.6,227 if i%2 else 237),(82.3,3.6,237 if i%2 else 227),1.25,1.4)
        if detail:
            for z in (227,231,235,241):
                b.rod('chrome',(83.45,-3.52,z),(83.96,-3.52,z),.41)
            for z in (229,233):
                b.box('brass',(80.3,0,z),(.7,7.7,1))
            b.box('lamp',(82.1,0,240),(.5,3,.62))
            b.box('black',(76,0,246.7),(1,5,.26))
            for y in (-2,0,2):
                b.box('steel',(76,y,247),(1.65,.4,.35))
            if i in (1,6):
                b.box('iron',(69,0,247.1),(5,5.7,1.5),.5)
                b.rod('ochre',(69,-1,248),(69,1,248),2,16)
                b.rod('black',(69,-1.1,248),(69,1.1,248),1,16)
    b.frame()
    if detail:
        for z,r in [(221.8,84.8),(243,84.45)]:
            b.ring('steel',r-3.7,r,z,.48,16,-half,half)
            for h in (.86,1.65):
                b.ring('steel',r-.14,r,z+h,.115,24,-half,half)
            for j in range(24):
                b.box('steel',polar(r-.09,-half+2*half*j/23,z+.78),(.16,.16,1.63))
        for a in (-.333,.333):
            b.frame(yaw=a)
            b.box('iron',(82,0,232),(7,5,25),.65)
            b.box('oxide',(85,0,232),(2,4.3,22),.5)
            b.box('red',(84,0,245),(1,1,1))
        b.frame()

def throat(b,detail):
    b.cyl('black',63,216,218.5)
    for m,ri,ro,z,h,flare in [
        ('iron',25,60,219,4,0),('steel',27,36,224,6,4),
        ('black',31,62,230,9,5),('steel',35,48,235,3,2),
        ('iron',42,64,234,15,0),('steel',54,61,242,2,0),
        ('black',55,61,243.5,2,0)]:
        b.ring(m,ri,ro,z,h,80,shift=flare)
    if detail:
        for i in range(64):
            b.frame(yaw=i*tau/64)
            b.box('steel',(58,0,245),(5,4,2),.3)
            b.box('iron',(59,0,246.4),(2.7,3,1))
            for x in (54,62):
                b.box('brass',(x,0,244),(1.1,1.4,1))
        b.frame()

def vane(b,detail=True):
    b.prism('iron',[(-4,-3),(4,-3),(4,17),(2,24),(-3,24)],0,10.85)
    b.prism('steel',[(-3,21),(3,21),(2,25),(-3,25)],0,11.45)
    b.box('black',(-3.72,0,10),(1,10,22))
    b.box('hull',(4,0,12),(2,9,14),.8)
    b.box('oxide',(4.1,0,14),(2,9.1,3))
    if detail:
        b.box('heat',(-4.35,0,11),(.5,8.7,21))
        b.box('heat',(-2.1,0,25.2),(1.5,10,.45))
        for y in (-4.6,4.6):
            b.box('steel',(0,y,25.3),(4,.74,.8))
            b.box('brass',(-4.4,y,10),(1.2,.6,22))
            b.rod('iron',(0,y,0),(0,y*1.31,0),4,16)
        for y in (-2,2):
            b.rod('steel',(3,y,3),(4.7,y,20),.57)
            b.rod('chrome',(4,y,9),(5,y,20),.39)
        b.rod('black',(5,-3,12),(5,3,12),2)
        b.rod('steel',(5,-3.6,12),(5,3.6,12),1.4)

def distant():
    b = Batch()
    foundation(b,False)
    throat(b,False)
    return b.finish('Line unit | lower works')

def cap_low():
    b = Batch()
    collar(b,False)
    return b.finish('Line unit | arc')

def vanes_low():
    b = Batch()
    for i in range(24):
        b.frame(polar(48,i*tau/24,235),i*tau/24)
        vane(b,False)
    return b.finish('Line unit | petals')

def assemble():
    lit('heat',(1,.233,.046),[(177,.05),(187,1.5),(195,6),(208,3),(221,3)])
    lit('hot',(1,.64,.248),[(177,.01),(185,2),(194,12),(204,8)])
    lit('core',(.49,.9,1),[(177,0),(188,.5),(197,18),(211,11)])
    b = Batch()
    foundation(b,True)
    throat(b,True)
    b.finish('01 | basalt thrust caisson')
    b = Batch()
    collar(b)
    arc = b.finish('02 | final sector')
    arc.rotation_euler.z = FRONT
    move(arc,[(f,(0,0,dz)) for f,dz in LIFT])
    for i in range(1,8):
        copy_mesh(arc,(0,0,0),FRONT+i*SECTOR)
    b = Batch()
    b.cyl('core',26,218.7,221)
    for j in range(6):
        b.ring('hot' if j%2 else 'heat',25+2*j,26.8+2*j,221+j*2.7,2.7,96,shift=1.8)
    for i in range(48):
        b.frame(yaw=tau*i/48)
        b.beam('brass',(26,0,221),(38,0,238),1.1,.81)
    b.frame()
    b.ring('heat',37,40,237,2,96)
    b.ring('hot',40,42,239,1,96)
    b.finish('03 | ceramic liner')
    b = Batch()
    vane(b)
    petal = b.finish('04 | vector petal')
    # Ram eye follows the moving pin. Local positive Y rotation tips the vane outwards.
    b = Batch()
    b.rod('iron',(0,0,0),(0,0,7),1.49)
    b.rod('brass',(0,0,6),(0,0,7.3),1.66)
    b.rod('chrome',(0,0,6),(0,0,17),.88)
    ram = b.finish('05 | actuator')
    for i in range(24):
        a = i*tau/24
        root = obj('Gimbal',loc=polar(48,a,235))
        root.rotation_euler.z = a
        p = petal if i==0 else copy_mesh(petal,(0,0,0))
        p.parent = root
        r = ram if i==0 else copy_mesh(ram,(0,0,0))
        r.parent = root
        r.location = (16,0,10)
        angles = [(177+i%3,-9),(186+i%3,0),(201+i%3,27),(211+i%3,23),(220,23)]
        turn(p,1,[(f,rad(v)) for f,v in angles])
        poses = []
        for f,v in angles:
            t = rad(v)
            dx,dz = 5*cos(t)+12*sin(t)-16,12*cos(t)-5*sin(t)-10
            poses.append((f,Vector((dx,0,dz))))
        turn(r,1,[(f,atan2(d.x,d.z)) for f,d in poses])
        keys(r,'scale',[(f,d.length/17) for f,d in poses],index=2)
    for i in range(6):
        light('Incandescence',polar(32,tau*i/6,253),(1,.29,.076),
              [(177,0),(187,145000),(195,490000),(204,248000)],11)
    light('Exhaust spill',(0,0,285),(.29,.7,1),[(189,0),(206,860000),(219,730000)],24)


def gantry():
    b = Batch()
    for sign in (-1,1):
        x = 119*sign
        for y in (-78,-56):
            for dx in (-6,6):
                b.box('iron',(x+dx,y,174),(4,4,348))
                b.box('ochre',(x+dx,y,313),(4.4,4.4,27))
            for j in range(18):
                z = 19*j
                b.beam('steel',(x-6,y,z),(x+6,y,z+19),2)
                b.beam('iron',(x+6,y,z),(x-6,y,z+19),1.3)
                b.box('iron',(x,y,z),(14,4,2))
                b.beam('hull',(x,y,z),(x,-134-y,z+19),1.8)
        b.box('iron',(x,-67,337),(26,32,14),2)
        b.box('ochre',(x,-67,345),(22,26,3))
        b.box('snow',(x,-67,347),(21,25,1.1))
        for a in (-1,1):
            b.rod('iron',(x,-67,353),(x+75*a,-66,330),.54)
            b.rod('steel',(x,-67,360),(x+88*a,-65,331),.26)
        b.box('red',(x,-67,356),(1.2,1.2,3))
    for y in (-76,-58):
        b.truss((-165,y,312),(165,y,312),17,3.3,22,'ochre','iron')
        b.rail((-164,y,331),(164,y,331),1.8,4,.14)
        for j in range(-11,12):
            b.box('iron',(15*j,y,320),(1.2,2.7,17))
            b.box('lamp',(15*j,y,310),(3,1.4,.8))
    b.box('iron',(0,-67,313),(326,18,2))
    b.box('snow',(0,-67,330),(326,21,.53))
    b.finish('Slipway | bridge crane')
    for sign in (-1,1):
        # Centre the sheave on the lifting eye of panel 1 or panel 6.
        x,y_eye,_ = polar(69,FRONT+sign*2.5*.094)
        b = Batch()
        b.box('iron',(0,0,311),(13,13,7),1)
        b.box('ochre',(0,0,308),(10,11,6),1)
        for dx in (-3,3):
            b.rod('steel',(dx,-6,306),(dx,6,306),2.5,20)
        b.finish('12-line hoist',(x,y_eye,0))
        b = Batch()
        for u in (-2.3,-1.7,1.7,2.3):
            for v in (-2,0,2):
                b.rod('iron',(u,v,0),(u,v,-1),.17,8)
        wires = b.finish('Reeving',(x,y_eye,306))
        b = Batch()
        for y in (-2.1,2.1):
            b.box('ochre',(0,y,3),(7,.9,6),.44)
            b.rod('iron',(0,y-.6,3),(0,y+.6,3),2.35,18)
            b.rod('steel',(0,y-.67,3),(0,y+.67,3),1.4,16)
            b.box('iron',(0,y,-.35),(2,1.2,3))
        b.rod('chrome',(0,-2.7,-1),(0,2.7,-1),.7)
        b.box('amber',(0,0,6),(1,1,.8))
        block = b.finish('Sheave block')
        steps = [(f,249+dz) for f,dz in LIFT]+[(107,280)]
        move(block,[(f,(x,y_eye,h)) for f,h in steps])
        keys(wires,'scale',[(f,306-h) for f,h in steps],index=2)

def lock():
    for sign in (-1,1):
        # Tangential deadbolts travel from the neighbouring abutments.
        b = Batch()
        for z in (225,237):
            b.rod('iron',(0,0,z),(0,19*sign,z),2.22,16)
            b.rod('chrome',(0,-9*sign,z),(0,10*sign,z),1.42,16)
            b.rod('ochre',(0,-10*sign,z),(0,-7*sign,z),1.94,16)
        bolt = b.finish('Travelling splice')
        a = FRONT+sign*SECTOR*.5
        bolt.rotation_euler.z = a
        move(bolt,[(f,Vector(polar(85,a))+Vector(polar(s*sign,a+pi/2))) for f,s in [(92,11),(102,0)]])
