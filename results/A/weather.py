"""Small bounded, turbulent scattering domains and optically thin ion exhaust."""
from math import pi, sin, cos, tau
from random import Random
from forge import Batch, copy_mesh, move, size, keys, turn, polar, Vector
from palette import material

def aerosol(name,density,color,detail,scale,ambient):
    g,out = material(name)
    co = g.node('ShaderNodeTexCoord').outputs['Object']
    radius = g.vec('LENGTH',co)
    seed = g.node('ShaderNodeObjectInfo').outputs['Random']
    p = g.vec('ADD',co,g.math('MULTIPLY',seed,38))
    field = g.noise(p,scale,detail,.64,.36)
    fade = g.math('MULTIPLY',g.math('SUBTRACT',1,radius),2.7,True)
    billow = g.math('MULTIPLY',g.math('SUBTRACT',field,.417),6.2,True)
    amount = g.math('MULTIPLY',g.math('MULTIPLY',billow,fade),density)
    volume = g.node('ShaderNodeVolumePrincipled')
    g.put(volume,'Density',amount)
    g.put(volume,'Color',(*color,1))
    g.put(volume,'Anisotropy',.31)
    g.put(volume,'Emission Color',(.54,.736,.89,1))
    g.put(volume,'Emission Strength',g.math('MULTIPLY',amount,ambient))
    g.put(out,'Volume',volume.outputs['Volume'])

def exhaust(name,shade,energy,hardness,scale):
    # Additive emission through a transparent surface. Incidence removes the hard silhouette.
    g,out = material(name)
    geo = g.node('ShaderNodeNewGeometry')
    dot = g.vec('DOT_PRODUCT',geo.outputs['Normal'],geo.outputs['Incoming'])
    facing = g.math('POWER',g.math('ABSOLUTE',dot,0),hardness)
    xyz = g.node('ShaderNodeTexCoord').outputs['Object']
    z = g.vec('DOT_PRODUCT',xyz,(0,0,1))
    co = g.vec('MULTIPLY',xyz,(scale,scale,4.2))
    advect = g.node('ShaderNodeVectorMath')
    advect.operation = 'ADD'
    g.put(advect,0,co)
    keys(advect.inputs[1],'default_value',[(177,(0,0,3)),(221,(0,0,-3)),(288,(0,0,-9))])
    noise = g.noise(advect.outputs['Vector'],1,4,.67,.19)
    strands = g.ramp(noise,[(.18,.09),(.44,.42),(.63,.85),(.82,1.)])
    fade = g.ramp(z,[(0,1),(.09,.93),(.29,.68),(.64,.26),(.91,.067),(1,0.)])
    power = g.math('MULTIPLY',facing,g.math('MULTIPLY',strands,fade))
    distance = g.node('ShaderNodeCameraData').outputs['View Distance']
    attenuation = g.math('DIVIDE',887,g.math('ADD',distance,339),True)
    intensity = g.math('MULTIPLY',g.math('MULTIPLY',power,energy),attenuation)
    emit = g.emit((*shade,1),intensity)
    add = g.node('ShaderNodeAddShader')
    g.put(add,0,g.node('ShaderNodeBsdfTransparent').outputs[0])
    g.put(add,1,emit)
    g.put(out,'Surface',add.outputs[0])

def materials():
    aerosol('vapour',.68,(.9,.952,.998),4,2.6,.23)
    aerosol('powder',.53,(.81,.876,.92),3,3.1,.205)
    aerosol('plume',.16,(.868,.9,.962),4,2.6,.206)
    aerosol('cloud',.064,(.87,.9,.943),6,3.6,.146)
    aerosol('cirrus',.019,(.76,.84,.9),4,4.1,.26)
    exhaust('white jet',(.65,.972,1),8.8,2.83,5)
    exhaust('corona',(.043,.56,1),3.35,3.9,8)
    exhaust('aurora',(.022,.383,.91),.74,2.6,7)
    exhaust('torch',(1,.49,.127),5.2,2.2,9)
    exhaust('shock',(1,.91,.719),6,3.4,5.3)

def puff(m):
    b = Batch()
    rings = []
    for i in range(13):
        t = (-.499+.998*i/12)*pi
        rings.append([polar(cos(t),j*tau/20,sin(t)) for j in range(20)])
    b.loft(m,rings)
    return b.finish(m.title())

def cloud_bank(m,coords,velocity=None):
    model = puff(m)
    for i,(x,y,z,w,d,h) in enumerate(coords):
        p = (x,y,z)
        o = model if not i else copy_mesh(model,p)
        o.location = p
        o.scale = (w,d,h)
        o.rotation_euler.z = sin(i*29.7)*.6
        if velocity:
            move(o,[(222,p),(288,Vector(p)+Vector(velocity))],True)

def burst(m,spawns):
    model = puff(m)
    for i,(start,span,p,q,width,height) in enumerate(spawns):
        o = model if not i else copy_mesh(model,p)
        o.rotation_euler.z = i*2.71
        a,b = Vector(p),Vector(q)
        move(o,[(start,a),(start+.38*span,a.lerp(b,.61)),(start+span,b)])
        size(o,[(start,.001),(start+.29*span,(width*.39,width*.45,height*.49)),
                (start+span,(width,width*.82,height))])

def powder():
    model = puff('powder')
    rng = Random(706)
    n = 0
    for x,y,speed in ((101,0,.6),(82,14,.6875),(119,14,.6875),(64,28,.53)):
        for j in range(9):
            for side in (-1,1):
                o = model if n==0 else copy_mesh(model,(0,0,0))
                n += 1
                d = j*2.17
                v = 1+.1*j
                o.scale = (2.9*v,1.54*v,1.26*v)
                origin = Vector((x-7-d,-520+y+side*(2.45+.13*j),.51+.078*j))
                move(o,[(f,origin+Vector((speed*(f-1),.48*sin(.22*f+j),.22*sin(f*.26-j))))
                        for f in (1,11,21,31,41,51)],True)
                turn(o,1,[(1,rng.random()*tau),(52,rng.random()*tau+3)],True)
    for j in range(4):
        o = copy_mesh(model,(0,0,0))
        o.scale = (2.65,1.03,.7)
        move(o,[(1,(99-j*2.42,-522.9,.28)),(51,(129-j*2.42,-522.9,.28))],True)

def spindrift():
    rng = Random(947)
    b = Batch()
    for j in range(1100):
        x,y,z = rng.uniform(36,177),rng.uniform(-545,-484),rng.uniform(.2,20)
        w = rng.uniform(.008,.046)
        b.beam('frost',(x,y,z),(x+.136,y-.027,z-.042),w)
    o = b.finish('Saltation')
    move(o,[(1,(0,0,1)),(52,(17,-3,-5))],True)

def vents():
    rng = Random(909)
    shots = []
    for s in (-1,1):
        for j in range(5):
            shots.append((92+j,15,(s*26,-77,221),(s*(35+j*3),-92,230+rng.random()*7),10,7))
    burst('plume',shots)

def fountain():
    rng = Random(96)
    spawns = []
    for i in range(32):
        a = i*tau/32
        if cos(a+.45)>.61:
            # Near-side decouplers discharge down the outer wall.
            spawns.append((184+i%5,29,polar(84,a,222),polar(124,a,168),24,34))
            continue
        z = 243+7*rng.random()
        spawns.append((181+rng.randint(0,8),rng.randint(24,35),polar(67,a,239),
                       polar(rng.uniform(93,145),a,z+rng.uniform(11,49)),rng.uniform(25,47),rng.uniform(21,37)))
        if i%2==0:
            spawns.append((195+rng.randint(0,9),21,polar(73,a,239),polar(98,a,z+15),19,18))
    burst('plume',spawns)

def nozzle():
    b = Batch()
    # Each layer has its own taper, slight expansion cells and azimuthal corrugation.
    for m,r,h,phase in [('aurora',1.91,1,0),('corona',1.13,.97,.76),('white jet',.57,.91,2.45)]:
        rings = []
        for j in range(41):
            t = j/40
            amp = (1.0-.52*t+.093*sin(45*t+phase)*max(0,1-t*2.7))
            rings.append([polar(r*amp*(1+.074*sin(13*a+j*.11+phase)+.045*sin(7*a-j*.22)),a,t*h)
                          for a in [i*tau/48 for i in range(48)]])
        b.loft(m,rings,False,True)
    jet = b.finish('Ion stream')
    jet.visible_shadow = False
    return jet

def flame():
    b = Batch()
    for m,r,h in [('torch',1.23,.93),('shock',.89,.69)]:
        b.loft(m,[[polar(r*factor,tau*j/64,t*h) for j in range(64)]
                  for t,factor in [(0,.88),(.074,.94),(.18,1),(.34,.84),(.49,.94),(.71,.72),(.92,.8),(1,.72)]],
                  False,True)
    o = b.finish('Ignition | plume mantle',(0,0,222))
    o.visible_shadow = False
    return o

def ignition():
    fountain()
    fire = flame()
    size(fire,[(178,.005),(185,(14,14,12)),(193,(24,24,53)),(199,(31,31,121)),(206,(29,29,82)),(221,(27,27,71))])
    turn(fire,2,[(181,0),(221,.75)],True)
    o = nozzle()
    o.location = (0,0,244)
    size(o,[(191,.002),(196,(12,12,24)),(201,(21,21,116)),(211,(24,24,440)),(221,(23,23,579))])
    turn(o,2,[(191,.5),(221,-.54)],True)

def sparks(start,end,p,velocity,count,spread,gravity,seed):
    # Groups follow ballistic trajectories, with separate launch times.
    rng = Random(seed)
    for i in range(8):
        b = Batch()
        for _ in range(count):
            pos = Vector(tuple(rng.uniform(-s,s) for s in spread))
            b.beam(rng.choice(('lamp','amber')),pos,pos+Vector(velocity)*rng.uniform(.003,.025),rng.uniform(.027,.095))
        o = b.finish('Arc spatter')
        t = start+i
        x = Vector(p)
        v = Vector(velocity)*rng.uniform(.66,1.33)
        length = end-t
        move(o,[(t+f,x+v*(f/24)+Vector((0,0,-.5*gravity*(f/24)**2))) for f in range(length+1)],True)
        size(o,[(t-1,.001),(t,1),(end-3,1),(end,.001)])
