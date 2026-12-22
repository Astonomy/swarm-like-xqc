"""Twelve-wheel pressure vessel transporter and road surfaces."""
from random import Random
from forge import Batch, Vector, move, obj, light, keys, sin, cos, tau, turn, copy_mesh
from basin import ROAD

R = 1.46
TRACK = 2.29
AXLES = (-9.2,-6.12,-3.04,1.99,5.89,9.02)

def roadbed():
    rng = Random(52)
    b = Batch()
    b.frame((120,ROAD,0))
    b.box('ice',(0,0,-.185),(1300,81,.31))
    for y in (0,14,28):
        b.box('ash',(0,y,-.041),(1290,7.3,.074))
        for k in (-TRACK,TRACK):
            b.box('black',(0,y+k,-.019),(1280,1.6,.038))
            b.box('ash',(0,y+k,.002),(920,1.19,.012))
            for u in (-.5,-.28,.1,.35,.5):
                b.box('ice' if u>0 else 'black',(0,y+k+u,.012),(550,.07,.009))
        for j in range(710):
            x = rng.uniform(-153,120)
            k = rng.choice((-TRACK,TRACK))
            u = rng.uniform(-1.18,1.18)
            b.box('ash' if abs(u)<.68 else rng.choice(('ice','frost','ash')),
                  (x,y+k+u,.02),(rng.uniform(.18,4.6),rng.uniform(.025,.18),rng.uniform(.016,.05)))
        for j in range(420):
            x = j*.74-181
            for k in (-TRACK,TRACK):
                b.beam('ash',(x,y+k-.59,.024),(x+.19,y+k+.54,.024),.135,.031)
        for j in range(132):
            x = rng.uniform(-177,119)
            u = rng.choice([-1,1])*rng.uniform(3.54,5)
            b.drift('snow',(x,y+u,-.012),rng.uniform(.54,5.2),rng.uniform(.19,1.34),rng.uniform(.09,.23))
    for y in (-6,7,21,35):
        for j in range(161):
            x = j*2.5-220
            w = rng.uniform(2,6)
            h = rng.uniform(.18,.66)
            b.drift('snow',(x,y,-.075),w*2.45,4.83,h+.075)
    for y in (8,36):
        for j in range(-12,12):
            x = 26*j
            b.cyl('iron',.21,0,9,8,.13,x,y)
            for z in (1.5,2.2,2.9):
                b.cyl('ochre',.23,z,z+.39,8,x=x,y=y)
            b.beam('steel',(x,y,8),(x,y-2.3,9.3),.18)
            b.box('lamp',(x,y-2,9.2),(.45,1.6,.19))
            b.box('red',(x,y,9.2),(.25,.25,.5))
    b.finish('Service road | compressed snow')
    b = Batch()
    for i in range(760):
        x = rng.uniform(-78,136)
        y = rng.uniform(-50,-9.8)
        b.frame((120+x,ROAD+y,-.11),rng.uniform(-.13,.22))
        w = rng.uniform(.63,7.1)
        h = rng.uniform(.09,.41) if y>-18 else rng.uniform(.24,1.41)
        b.drift(rng.choice(('snow','snow','snow','firn')),(0,0,.036),w*2,w*.75,h)
    b.finish('Scoured roadside')

def tire():
    b = Batch()
    def hub(mat,r,w,off=0,n=40):
        b.rod(mat,(0,off-w/2,0),(0,off+w/2,0),r,n)
    hub('rubber',1.36,1.32)
    hub('rubber',1.23,1.43)
    hub('black',.97,1.447)
    hub('steel',.84,1.51)
    hub('iron',.705,1.56)
    hub('black',.543,1.59)
    hub('ochre',.455,1.65)
    hub('iron',.32,1.68)
    hub('steel',.19,1.73)
    for i in range(34):
        t = tau*i/34
        u = Vector((sin(t),0,cos(t)))
        v = Vector((cos(t),0,-sin(t)))
        for s in (-1,1):
            b.beam('rubber' if i%7 else 'ash',u*1.39+Vector((0,.03*s,0))-v*.08,
                   u*1.39+Vector((0,s*.646,0))+v*.08,.17,.136,up=u)
            b.beam('rubber',u*1.154+Vector((0,s*.702,0)),u*1.365+Vector((0,s*.643,0)),.158,.082,up=v)
            if i%2==0:
                b.rod('chrome',u*.568+Vector((0,s*.791,0)),u*.568+Vector((0,s*.832,0)),.05,6)
    return b.finish('Studded radial | R1460')

def transporter():
    b = Batch()
    b.box('black',(0,0,2.1),(21,3.27,1.84),.3)
    b.box('iron',(-.4,0,3.06),(22.5,5.97,.53),.31)
    for x in AXLES:
        b.rod('steel',(x,-2,1.49),(x,2,1.49),.39)
        for y in (-1.78,1.78):
            b.rod('iron',(x+.73,y,2.9),(x,y,1.48),.19)
            b.box('black',(x,y,2.87),(2.95,1.86,.23))
    for s in (-1,1):
        y = s*3
        b.box('iron',(-.18,y,3.32),(21.7,.28,.61))
        b.box('frost',(-.18,y,3.65),(21.7,.38,.076))
        for j in range(22):
            x = j-.1-10
            b.box('ochre' if j%3 else 'hull',(x,y*1.054,3.31),(.74,.055,.12))
            if j%4==0:
                b.box('amber',(x+.41,y*1.052,3.38),(.12,.09,.17))
        b.box('steel',(-.5,y*.785,2),(1.58,.97,1.66),.16)
        b.box('black',(-.5,y*.93,2.1),(1.3,.16,1.13))
        for z in (1.7,2.07,2.44):
            b.box('steel',(-.49,y*.97,z),(1.26,.08,.097))
        for x in (-10.9,3.71):
            b.box('rubber',(x,y*.74,1.87),(.11,1.52,1.85))
            b.drift('frost',(x+.16,y*.89,3.64),1.8,.84,.15)
        for j in range(4):
            b.drift('frost',(-9+j*3.38,y*.91,3.56),2.95,.87,.24)
        b.box('red',(-11.61,y*.84,3.12),(.1,.46,.27))
    # Sloped storm cab. Layered ceramic jacket and trapezoid armoured glazing.
    b.prism('hull',[(4,3.37),(11,3.37),(11,4.24),(9.35,6.69),(5.05,6.69),(4,5.53)],0,5.64)
    b.prism('iron',[(4,3.46),(11.2,3.46),(11.2,4.33),(10.72,4.83),(4,4.83)],0,5.75)
    b.box('ochre',(7.4,0,4.76),(6.34,5.92,.24),.12)
    b.box('iron',(7.23,0,6.66),(4.92,6,.31),.21)
    b.box('frost',(7.08,0,6.862),(4.44,5.69,.134),.18)
    b.drift('frost',(6.25,-.41,6.906),2.77,4.59,.18)
    for s in (-1,1):
        b.beam('black',(10.7,s*1.36,4.81),(9.49,s*1.36,6.58),2.66,.28)
        b.beam('glass',(10.76,s*1.36,4.94),(9.7,s*1.36,6.48),2.39,.2)
        b.rod('iron',(10.92,s*2.32,4.94),(10.27,s*1.14,5.67),.036)
        b.rod('black',(10.53,s*1.49,5.34),(9.99,s*.63,6.09),.052)
        y = 2.84*s
        b.prism('black',[(6.05,4.96),(10.35,4.96),(9.29,6.42),(6.05,6.42)],y,.135)
        b.prism('glass',[(6.22,5.09),(10.01,5.09),(9.18,6.29),(6.22,6.29)],y*1.024,.071)
        b.box('iron',(7.59,y*1.035,5.66),(.14,.082,1.41))
        b.box('hull',(7.51,y*1.017,4.12),(3.1,.22,1.01),.065)
        b.box('black',(6.6,y*1.06,4.36),(.47,.09,.16))
        for x in (5.67,9.29):
            b.box('chrome',(x,y*1.076,4.05),(.085,.1,1.01))
        b.pipe('steel',[(9.19,y,6.46),(9.56,s*3.59,6.31),(9.56,s*3.59,5.24)],.069)
        b.box('iron',(9.58,s*3.59,5.48),(.29,.29,.76),.07)
        b.cyl('iron',.43,3.56,6.49,16,x=3.87,y=s*2.35)
        b.cyl('steel',.29,6.49,7.51,16,x=3.87,y=s*2.35)
        b.cyl('black',.321,7.21,7.56,16,x=3.87,y=s*2.35)
        b.box('iron',(8.79,s*2.21,7.01),(.57,.65,.33))
        b.cyl('amber',.198,7.16,7.44,12,x=8.79,y=s*2.21)
        b.rod('black',(5.64,y*.88,6.86),(5.41,y*.88,8.76),.036)
        for x in (4.9,5.67):
            b.rod('steel',(x,s*3.14,3.42),(x,s*3.14,5.85),.059)
        for z in (3.67,4.09,4.51,4.93,5.35):
            b.box('steel',(5.27,s*3.14,z),(.86,.19,.079))
        b.box('black',(11.21,s*2.12,3.77),(.28,1.5,.86),.07)
        for y in (1.69,2.1,2.51):
            b.rod('lamp',(11.35,s*y,3.83),(11.42,s*y,3.83),.169,12)
        for y in (1.77,2.46):
            b.rod('amber',(11.31,s*y,3.47),(11.42,s*y,3.47),.104,12)
        for y in (.75,1.25,1.75):
            b.box('lamp',(9.73,s*y,6.66),(.21,.354,.132))
    b.box('black',(11.21,0,3.88),(.33,2.61,1.32))
    for i in range(7):
        b.box('steel',(11.42,0,3.39+i*.168),(.12,2.54,.063))
    b.box('iron',(11.22,0,2.63),(1.34,6.18,1.16),.28)
    b.box('steel',(11.27,0,2.22),(1.34,5.77,.19),.21)
    for j in range(-4,5):
        b.beam('ochre',(11.91,j*.56-.12,2.43),(11.91,j*.56+.16,3.01),.074,.24,up=(0,1,0))
    for s in (-1,1):
        b.rod('steel',(11.79,s*2.34,2.63),(12.16,s*2.34,2.63),.23)
    # Cargo and service platform.
    b.rod('iron',(-10.55,0,5.96),(2.69,0,5.96),2.31,32)
    for i in range(6):
        x = -10.45+i*2.21
        b.rod('steel',(x+.11,0,5.96),(x+2,0,5.96),2.41,32)
        b.rod('ochre' if i in (1,4) else 'iron',(x,0,5.96),(x+.47,0,5.96),2.6,24)
        b.box('frost',(x+1,0,8.37),(2.09,1.42,.14),.07)
        b.drift('frost',(x+.89,.1,8.38),2.72,2.16,.164)
        for s in (-1,1):
            b.box('iron',(x,s*2.62,5.12),(.31,.49,3.54))
            b.beam('ochre',(x,s*2.79,3.78),(x+2.13,s*2.79,6.52),.2,.3)
            b.box('ochre',(x+1,s*2.72,6.6),(2.28,.37,.51))
            b.box('frost',(x+1,s*2.72,6.87),(2.27,.38,.1))
            b.rod('steel',(x,s*2.8,6.51),(x,s*2.99,6.51),.15,8)
    for s in (-1,1):
        for z in (4.03,4.47):
            b.rod('brass',(-11,s*2.39,z),(2.88,s*2.39,z),.16)
        b.rail((-10.9,s*2.96,3.66),(2.77,s*2.96,3.66),1.03,2.13,.059,'steel')
        b.pipe('steel',[(-10.91,s*1.69,5.4),(-10.91,s*1.69,7.7),(2.91,s*1.69,7.7),(2.91,s*1.69,4)],.2)
    return b.finish('Longhaul | hydrogen buffer',bevel=.032)

def convoy():
    roadbed()
    chassis = transporter()
    wheel = tire()
    for i,(x,y,v) in enumerate([(101,0,14.4),(69,0,14.4),(82,14,16.5),(119,14,16.5),
                                 (64,28,12.8),(99,28,12.8),(138,28,12.8)]):
        root = obj('Road train %02d'%i)
        move(root,[(f,(x+v*(f-1)/24,ROAD+y,0)) for f in (1,56)],True)
        body = chassis if not i else copy_mesh(chassis,(0,0,0))
        body.parent = root
        if i==0:
            keys(body,'location',[(1,0),(9,.065),(19,-.024),(31,.049),(39,-.036),(51,.052)],index=2)
            for s in (-1,1):
                lamp = light('Road light',(12.12,s*2.11,3.86),(1,.78,.5),4100,.38,root,(24,s*2.77,0),'SPOT')
                lamp.data.spot_size = .68
                lamp.data.spot_blend = .76
                light('Beacon',(8.8,s*2.21,7.58),(1,.167,.029),
                      [(j*5+1,150 if j%2 else 4) for j in range(12)],.23,root)
        for k,axle in enumerate(AXLES):
            for s in (-1,1):
                tire_obj = wheel if (i,k,s)==(0,0,-1) else copy_mesh(wheel,(0,0,0))
                tire_obj.parent = root
                tire_obj.location = (axle,s*TRACK,R+.018)
                turn(tire_obj,1,[(1,k*.77),(56,k*.77+55*v/(24*R))],True)
