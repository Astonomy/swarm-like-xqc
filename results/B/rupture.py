"""Load transfer at the south shoe. Each bank of ice can tilt independently."""
import math
from random import Random
from mathutils import Vector
from foundry import Batch, material, key, linear, point
from exhaust import puff, vapor


def _slab(b, top, under, snow, ice, blue):
    # The stair-stepped fracture wall is darker than its weathered cap.
    b.face(top,snow)
    b.face(under[::-1],blue)
    for i in range(len(top)):
        j = (i+1)%len(top)
        a,c = Vector(top[i]),Vector(top[j])
        d,e = Vector(under[i]),Vector(under[j])
        p,q = a.lerp(d,.13),c.lerp(e,.13)
        b.face([a,p,q,c],ice)
        b.face([p,d,e,q],blue)


def _fracture(col,rng,ice,blue,snow,vapor_mat):
    # Rows get longer outside the photographed region. Consecutive rows
    # initially share a seam. A travelling impulse pries the two banks apart.
    rows = []
    for i in range(24):
        y = -158-3.7*i
        center = -5-.99*i + 2.4*math.sin(i*1.03)+rng.uniform(-1.28,1.28)
        row=[]
        for j in range(-4,5):
            if abs(j)==4:
                row.append((132*(1 if j>0 else -1),y,.08))
            else:
                x = center+10*j + (rng.uniform(-3.1,3.1) if j else 0)
                row.append((x,y+rng.uniform(-1.36,1.36),rng.uniform(-.02,.29)))
        rows.append(row)
    for i,(r0,r1) in enumerate(zip(rows,rows[1:])):
        start = 198+int(i*.74)
        for j in range(8):
            b = Batch()
            corners = [Vector(x) for x in (r1[j],r1[j+1],r0[j+1],r0[j])]
            center = sum(corners, Vector((0,0,0)))*.25
            pts = [(v-center)*.998 for v in corners]
            under = [(x*.962,y*.976,-3.65) for x,y,z in pts]
            _slab(b,pts,under,snow,ice,blue)
            # Long parallel scars in the snow crust and broken spindrift ridges.
            for k in range(6):
                u,v = rng.uniform(.14,.86),rng.uniform(.1,.9)
                p = pts[0].lerp(pts[1],u).lerp(pts[3].lerp(pts[2],u),v)
                b.ball((p.x,p.y,p.z+.022),(rng.uniform(.25,1.1),.093,rng.uniform(.035,.124)),snow,6)
            block = b.finish(col,'Pressure front • ice raft',loc=center)
            sign = 1 if j>=4 else -1
            gap = int(abs(j-3.5))
            if gap>=3:
                continue
            t = start+gap
            z = rng.uniform(.42,1.6)*(.51**gap)
            width = (1.42+.54*math.sin(i*1.21))*.57**gap
            tilt = (rng.uniform(-.17,.17),sign*rng.uniform(.13,.25)*.46**gap,rng.uniform(-.044,.044))
            for f,h,shift,rot in ((t,0,0,0),(t+3,z,.43,.52),(t+6,z*.60,.92,1),(t+11,-z*.24,1,.46)):
                key(block,'location',f,(center.x+sign*width*shift,center.y-.12*shift,center.z+h))
                key(block,'rotation_euler',f,tuple(v*rot for v in tilt))
        if i<2 or i>19:
            continue
        x,y,z = r0[4]
        # Independent fans with a parabolic centre of mass and tumbling shards.
        for j in (-1,1):
            b = Batch()
            for k in range(12):
                r = rng.uniform(.06,.64)
                h = r*rng.uniform(.73,1.67)
                u,v,w = rng.uniform(-1.1,1.1),rng.uniform(-1.95,1.95),rng.uniform(-.45,1.24)
                a = (u-r,v-r,w)
                d = (u+.35*r,v+.84*r,w)
                c = (u+r,v-.35*r,w)
                top = (u-.16*r,v,w+h)
                b.face([a,c,top],snow)
                b.face([c,d,top],ice)
                b.face([d,a,top],blue)
                b.face([a,d,c],ice)
            shards = b.finish(col,'Pressure front • spall')
            speed = rng.uniform(5.5,10)
            side = j*rng.uniform(3.2,7.6)
            for dt in (0,3,7,12,17,23,29,36,45):
                t = dt/24
                key(shards,'location',start+dt,(x+t*side,y-3*t,-1.16+speed*t-4.905*t*t))
                key(shards,'rotation_euler',start+dt,(t*3,t*side,t*1.4))
            linear(shards)
        if i%3==0:
            puff(col,vapor_mat,'Cryoseism • ice flour',(x,y,-.4),(2.6,3.4,2.1),
                 (x+4,y-2,4.2),(9.4,8.4,7.3),start+1,start+17)


def _forecourt(col, mats):
    # Shock transmitted to a barrier and a bank of flexible couplings.
    b=Batch()
    iron,chrome,steel,amber,paint,yellow,snow,dark = mats
    for side in (-1,1):
        for i in range(10):
            x = side*34-2.9*i
            y = -174-7*i
            b.box((x,y,.18),(3.8,2.67,1.36),steel,bevel=.22)
            b.box((x,y,.92),(3.84,2.77,.25),snow,bevel=.115)
            b.pipe((x,y,.6),(x,y,4.2),.24,yellow,8)
            b.pipe((x,y,3.7),(x,y,4.28),.38,dark,8)
            b.pipe((x,y,4.26),(x,y,4.75),.31,amber,10)
            if i<9:
                for h in (1.6,2.64):
                    b.pipe((x,y,h),(x-2.9,y-7,h),.097,iron,8)
            if side==1:
                a = Vector((x+4,y,2.6))
                for k in range(3):
                    v = a+Vector((k*1.85,0,0))
                    b.pipe(v,v+Vector((-2.9,-7,0)),.72,steel,14)
                    b.pipe(v,v+Vector((-.5,-1.21,0)),.8,chrome,14)
                    b.pipe(v,v+Vector((-.16,-.39,0)),.95,iron,14)
                    b.box((v.x,v.y,1),(1.32,1.38,1.99),paint,bevel=.12)
        for i in range(3):
            x = side*27+i*side*1.74
            b.box((x,-172,1.35),(1.2,1.2,3.21),iron,bevel=.19)
            b.box((x,-172,2.81),(1.28,1.31,.25),yellow)
    b.finish(col,'Isolation manifold • monitoring line')


def build(col):
    rng = Random(740)
    snow = material('Firn and grit',(.57,.68,.73),.035,.52,grain=.68,scale=1.27)
    ice = material('Pressure ice',(.197,.39,.45),.23,.235,grain=.52,scale=3.1)
    blue = material('Glacial blue',(.017,.088,.128),.34,.19,grain=.41,scale=1.9)
    b = Batch()
    b.box((0,-205,-4.25),(249,100,1),material('dark'))
    b.finish(col,'Crevasse • brine')
    dust = vapor('Glacial flour',.79,(199,222))
    _forecourt(col,[material(m) for m in 'iron chrome steel amber paint yellow snow dark'.split()])
    _fracture(col,rng,ice,blue,snow,dust)
    for x in (-19,20):
        puff(col,dust,'Shoe • displaced steam',(x,-162,2),(4,4,5),
             (x*2.15,-186,11),(23,19,24),195,220)
        light = point(col,'Pressure shoe • amber status',(x,-168,6),(1,.23,.041),0,1.8)
        for f,e in ((195,0),(201,560),(208,128),(214,560)):
            key(light.data,'energy',f,e)
