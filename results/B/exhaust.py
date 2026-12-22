"""Thermal expansion, blowdown and a stratified exhaust with moving shock cells."""
from math import pi, tau, cos, sin, exp, sqrt
from random import Random
import bpy
from mathutils import Vector
from icecap import n3
from foundry import Batch, key, linear, point, material


def _node(tree, name, xy):
    n = tree.nodes.new('ShaderNode'+name)
    n.location = xy
    return n


def _math(tree, op, a, b, xy, clamp=False):
    n = _node(tree,'Math',xy)
    n.operation = op
    n.use_clamp = clamp
    for i,x in enumerate((a,b)):
        if isinstance(x,(int,float)):
            n.inputs[i].default_value = x
        else:
            tree.links.new(x,n.inputs[i])
    return n.outputs[0]


def _ramp(tree, src, stops, xy):
    n = _node(tree,'ValToRGB',xy)
    r = n.color_ramp
    r.elements.remove(r.elements[1])
    for i,(t,c) in enumerate(stops):
        elem = r.elements.new(t) if i else r.elements[0]
        elem.position = t
        elem.color = (*c,1.)
    tree.links.new(src,n.inputs['Fac'])
    return n.outputs['Color']


def _shader(name):
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    tree.nodes.clear()
    output = _node(tree,'OutputMaterial',(1030,10))
    coord = _node(tree,'TexCoord',(-1450,0))
    return mat,tree,output,coord.outputs['Generated']


def _turbulence(tree,xyz,stretch,rate,start,end):
    scale = _node(tree,'VectorMath',(-1240,0))
    scale.operation = 'MULTIPLY'
    tree.links.new(xyz,scale.inputs[0])
    scale.inputs[1].default_value = stretch
    scroll = _node(tree,'VectorMath',(-1040,0))
    scroll.operation = 'ADD'
    tree.links.new(scale.outputs['Vector'],scroll.inputs[0])
    key(scroll.inputs[1],'default_value',start,(0,0,0))
    key(scroll.inputs[1],'default_value',end,(0,0,-rate))
    linear(tree)
    tex = _node(tree,'TexNoise',(-815,0))
    tex.inputs['Scale'].default_value = 1.
    tex.inputs['Detail'].default_value = 4.2
    tex.inputs['Roughness'].default_value = .68
    tree.links.new(scroll.outputs['Vector'],tex.inputs['Vector'])
    return tex.outputs['Fac']


def vapor(name, density, frames, tint=(.81,.89,.91)):
    """Feathered 3D density, evaluated only inside individual expansion pockets."""
    mat,t,out,xyz = _shader(name)
    link = t.links.new
    p = _node(t,'VolumePrincipled',(600,0))
    p.inputs['Color'].default_value = (*tint,1)
    p.inputs['Anisotropy'].default_value = .22
    tex = _turbulence(t,xyz,(4.2,4.2,3.8),1.7,*frames)
    radial = _node(t,'VectorMath',(-850,340))
    radial.operation = 'DISTANCE'
    link(xyz,radial.inputs[0])
    radial.inputs[1].default_value = (.5,.5,.5)
    shell = _math(t,'MULTIPLY',radial.outputs['Value'],1.62,(-580,320))
    d = _math(t,'SUBTRACT',tex,shell,(-390,100),True)
    d = _math(t,'MULTIPLY',d,density,(-150,100))
    link(d,p.inputs['Density'])
    link(p.outputs['Volume'],out.inputs['Volume'])
    return mat


def puff(col, mat, name, pos, size, target, final, f0, f1, parent=None):
    b = Batch()
    b.ball((0,0,0),(1,1,1),mat,10)
    ob = b.finish(col,name,parent=parent)
    key(ob,'location',f0,pos)
    key(ob,'location',f1,target)
    key(ob,'scale',f0-1,(.001,)*3)
    key(ob,'scale',f0+3,size)
    key(ob,'scale',f1,final)
    return ob


def weather(col,vents,road):
    """Crosswind carries rime past the lens and bends the district steam."""
    first,last = (1,54) if road else (55,108)
    wind = vapor('Condensate • waste heat',.103,(first,last))
    if road:
        vents = [v for v in vents if 0<v[0]<v[1]*1.3 and v[2]<v[1]*.27]
    else:
        vents = [v for v in vents if v[1]>-150 and abs(.8*v[0]-.6*v[1])>145]
    for i,(x,y,z) in enumerate(vents[::2][:8]):
        plume = puff(col,wind,'Condenser • crosswind',(x+6,y,z+9),(13,9,22),
                     (x+9,y+1,z+11),(17,11,24),first-5,last)
        plume.rotation_euler[1] = .57
        puff(col,wind,'Condenser • drift',(x+17,y,z+23),(23,16,19),
             (x+48,y+1,z+29+i%3),(39,22,25),first-8,last+3)
    if not road:
        return
    drift = vapor('Crosswind • powder',.14,(1,54))
    for x,y in ((-11,4.7),(8,12.6),(24,-7.8),(-25,-8.4)):
        bank = puff(col,drift,'Ground blizzard',(x,y,.17),(10,2.4,1.23),
                    (x+19,y-1.6,.33),(17,3.8,1.9),-6,64)
        linear(bank)
    rng = Random(158)
    frost = material('Snow grains',(.80,.86,.89),0,.68,.26)
    for k in range(3):
        flecks = Batch()
        for j in range(630):
            p = Vector((rng.uniform(-28,29),rng.uniform(-13,26),rng.uniform(.5,16)))
            r = rng.uniform(.006,.019)
            flecks.pipe(p,p+Vector((.057,-.014,-.023))*rng.uniform(.44,1.3),r,frost,5)
        ob = flecks.finish(col,'Windblown crystals')
        key(ob,'location',1,(0,0,0))
        key(ob,'location',54,(12+1.6*k,-1.7,-3.3-k*.64))
        linear(ob)


def plasma_shader(close,core):
    mat,t,out,xyz = _shader(('Arc • ' if close else 'Polar jet • ')+('pinch' if core else 'shear'))
    link = t.links.new
    # Object-local axial coordinate. The centreline is hotter, and the mixing
    # layer has both lower density and a longer mottled falloff.
    z = _node(t,'SeparateXYZ',(-1140,450))
    link(xyz,z.inputs['Vector'])
    height = z.outputs['Z']
    tex = _turbulence(t,xyz,(6,6,5 if close else 30),9 if close else 37,174 if close else 217,216 if close else 288)
    if close:
        colors = [(0,(1,.45,.12)),(.17,(1,.71,.38)),(.52,(1,.9,.71)),(1,(.66,.86,1))]
    else:
        colors = [(0,(1,.72,.43)),(.028,(.73,.94,1)),(.10,(.27,.91,1)),(.37,(.125,.61,1)),(1,(.105,.44,.95))]
    color = _ramp(t,height,colors,(-370,550))
    surface = _node(t,'NewGeometry',(-830,-345))
    align = _node(t,'VectorMath',(-560,-345))
    align.operation = 'DOT_PRODUCT'
    link(surface.outputs['Normal'],align.inputs[0])
    link(surface.outputs['Incoming'],align.inputs[1])
    # Clip the rear wall. Avoid a hard rectangular edge at grazing incidence.
    facing = _math(t,'MAXIMUM',align.outputs['Value'],0,(-350,-245))
    turbulent = _math(t,'SUBTRACT',tex,.24,(-340,-30),True)
    weight = _math(t,'MULTIPLY',turbulent,facing,(-140,-185))
    weight = _math(t,'MULTIPLY',weight,5.7 if core else 1.72,(55,-190),True)
    fade = _math(t,'SUBTRACT',1,height,(-140,150))
    fade = _math(t,'POWER',fade,.42 if close else 1.18,(50,145))
    shade = _math(t,'MULTIPLY',weight,fade,(290,-130))
    rad = _node(t,'Emission',(320,255))
    link(color,rad.inputs['Color'])
    power = (14 if core else 5.4) if close else (12.5 if core else 3.65)
    rad.inputs['Strength'].default_value = power
    glass = _node(t,'BsdfTransparent',(325,-360))
    mix = _node(t,'MixShader',(750,0))
    link(shade,mix.inputs[0])
    link(glass.outputs[0],mix.inputs[1])
    link(rad.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out.inputs['Surface'])
    return mat


def column(col,name,mat,loc,height,radius,core,phase,close=False):
    # Vary diameter along streamlines. Successive compression zones broaden
    # and dissipate without changing the scale of the throat.
    n,m = (60,87) if close else (18,83)
    b = Batch()
    for i in range(m+1):
        u = i/m
        z = height*u
        amp = .06 if core else .185
        cells = (1+.135*cos((17 if close else 65)*sqrt(u+.02))*exp(-u*2.8))
        R = radius * cells * (1+(.20 if core else 1.1)*u) * (1-.7*u**8)
        dx = u*radius*(sin(u*12+phase)*.21+.19)
        dy = u*radius*.15*cos(u*13.7-phase)
        for j in range(n):
            a = j*tau/n+.026*sin(i*.47)
            c,s = cos(a),sin(a)
            r = R*(1+amp*(n3(c*3.6,s*3.6,u*9+phase)+.6*n3(c*8,s*8,u*14.5)))
            b.v.append((dx+c*r,dy+s*r,z))
            if i<m:
                p,q=i*n+j,i*n+(j+1)%n
                b.f.append((p,q,q+n,p+n))
    b._mark(mat,True)
    ob = b.finish(col,name,loc=loc)
    ob.visible_shadow = False
    ob.visible_diffuse = False
    return ob


def blowdown(col):
    vapor_mat = vapor('Feedwater flash • crown',.34,(157,216))
    rng = Random(345)
    for k in range(12):
        a = k*pi/6
        c,s = cos(a),sin(a)
        f = 157+(k%3)*3
        # Forward relief manifolds bleed low. Full-pressure flash steam here
        # would cross the camera's view of the opening iris at ignition.
        if k in (7,8,9):
            puff(col,vapor_mat,'Diverter • low bypass',(84*c,84*s,208),
                 (6,6,6),(153*c+19,153*s,216),(28,24,17),f,f+38)
            continue
        for j in range(2):
            r = 131+rng.uniform(-4,13)+17*j
            z = 238+rng.uniform(0,24)+j*9
            puff(col,vapor_mat,'Diverter • flash steam',(84*c,84*s,208),
                 (8,8,11),(r*c+19,r*s,z),(44,38,53),f+7*j,f+37+7*j)
    # Thick boiling shear layer. Nested chambers permit a lit core to remain visible.
    for core,R,H in ((True,19,232),(False,32,206)):
        m = plasma_shader(True,core)
        ob = column(col,'Jet • compression' if core else 'Jet • corona',m,(0,0,211),H,R,core,.17,True)
        for f,w,z in ((178,.035,.001),(182,.26,.045),(186,.70,.19),(191,1.03,.67),
                      (196,.96,1.),(203,1.03,.975),(216,.98,1.06)):
            key(ob,'scale',f,(w,w,z))
        key(ob,'rotation_euler',178,(0,0,0))
        key(ob,'rotation_euler',216,(0,0,.51 if core else -.43))
    for z,watts,color in ((252,226000,(1,.39,.12)),(282,154000,(1,.75,.52))):
        ob = point(col,'Arc spill',(0,0,z),color,0.,26)
        for f,x in ((164,0),(175,.06),(183,.35),(189,1.2),(194,.8),(201,1.02),(216,.92)):
            key(ob.data,'energy',f,x*watts)
    # Flecks of scale rising on curved paths through the jet boundary.
    sparks = material('Ablation',(1,.42,.14),.08,.4,glow=7)
    for i in range(8):
        b = Batch()
        for j in range(28):
            a = rng.uniform(0,tau)
            r = rng.uniform(25,38)
            p = Vector((cos(a)*r,sin(a)*r,rng.uniform(-31,0)))
            b.pipe(p,p+Vector((.27,.16,rng.uniform(.4,3.1))),rng.uniform(.038,.17),sparks,5)
        flake = b.finish(col,'Oxide • ablation')
        f=181+2*i
        key(flake,'location',f,(0,0,209))
        key(flake,'location',f+17,(4,1,371))
        key(flake,'scale',f,(.4,.4,.04))
        key(flake,'scale',f+6,(1.1,1.1,1))
        key(flake,'scale',f+17,(1.64,1.64,1))
        linear(flake)
