"""Orchestration above the inversion layer. Distances still in metres."""
from math import hypot, sin, cos, tau, sqrt
from random import Random
import bpy
from mathutils import Vector
import crown
from foundry import Batch, material, empty, key, linear, point
from icecap import basin, sheet, n3
from exhaust import vapor, puff, column, plasma_shader

# staggered commissioning on the main bus, the two wings and the polar spur
SITES = (
    (0,0,208),(-1950,860,222),(1670,1410,228),
    (-3600,2120,232),(220,2920,235),(3370,3450,258),
    (-6040,3810,244),(-2870,4800,240),(980,5110,248),(5090,6320,274),
    (-7210,6090,251),(-5900,7390,254),(-3020,7800,257),(2810,8120,264),
    (-2650,-1210,268),(2070,-480,261),
)


def _cloudscape(col,rng,sites):
    # A single static billowing surface, built from an envelope of overlapping
    # ellipsoids on three spatial scales. Towers displace the inversion layer.
    nx,ny = 482,455
    step = 36.
    ox,oy = -10000.,-3150.
    heights = [0.] * ((nx+1)*(ny+1))
    for count,lo,hi in ((282,390,1060),(1950,105,410),(8330,37,138)):
        layer = [0.] * len(heights)
        for k in range(count):
            u,v = rng.uniform(-5,nx+5),rng.uniform(-5,ny+5)
            r = rng.uniform(lo,hi)
            w,d = r*rng.uniform(1.,1.65)/step,r*rng.uniform(.55,1.)/step
            h = r*rng.uniform(.26,.65)
            for j in range(max(0,int(v-d)),min(ny+1,int(v+d+1))):
                y = 1-((j-v)/d)**2
                off = (nx+1)*j
                for i in range(max(0,int(u-w)),min(nx+1,int(u+w+1))):
                    z = y-((i-u)/w)**2
                    if z>0:
                        layer[off+i] = max(layer[off+i],sqrt(z)*h)
        heights = [a+b for a,b in zip(heights,layer)]
    def cumulus(u,v):
        x,y = ox+nx*step*u,oy+ny*step*v
        h = heights[round(v*ny)*(nx+1)+round(u*nx)]
        wind = n3(x*.0014,y*.00185,21)
        billow = n3(x*.008,y*.008,13)
        # Torn patches and long channels between thunderheads. A few dark
        # low-lying sites let the plume itself disappear under cloud.
        X,Y = x+169*wind,y+159*n3(x*.0017,y*.0017,42)
        nearest = min(hypot(X-a,Y-b) for a,b in sites)
        clear = min(1.,max(0.,(nearest-230)/540))
        h += 143 + 360*wind + 54*billow + 23*n3(x*.021,y*.021,6)
        h = (h+146)*clear-146
        return x+15*billow, y+18*wind, h
    m = material('Altostratus • silver',(.78,.821,.816),0,.87,.10,.53,.027)
    tree = m.node_tree
    diff = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    # Crests dissolve into the morning light instead of reading as hard stone.
    diff.inputs['Specular IOR Level'].default_value = .12
    bump = next(n for n in tree.nodes if n.type=='BUMP')
    bump.inputs['Distance'].default_value = 22.
    bump.inputs['Strength'].default_value = .63
    sheet(col,'Inversion • cauliflower cells',m,nx,ny,cumulus)
    # Rising banks are true, local, scattering volumes. They move across parts
    # of the stream, leaving gaps through which the underlying city can be read.
    haze = vapor('Sheared cirrus • cold blue',.013,(217,288),(.78,.88,.94))
    for i,(x,y) in enumerate(sites):
        if i not in (0,1,2,3,4,5,7,9,14,15):
            continue
        z = rng.uniform(610,1130)
        r = rng.uniform(420,686)
        side = 1 if i%2==0 else -1
        ob = puff(col,haze,'Spindrift • cap cloud',(x+side*268-187,y-211,z),(r,470,286),
                  (x+side*268+122,y-191,z+124),(r*1.35,558,366),206,297)
        linear(ob)


def _field(col,rng,sites):
    # Keep one shared hull in the file. The instances can be edited in unison.
    kit = bpy.data.collections.new('Hardware • polar array')
    crown.build(kit,'aloft')
    dark,steel,iron,ochre,lamp,snow = [material(m) for m in 'dark steel iron yellow lamp snow'.split()]
    base = Batch()
    base.pipe((0,0,-12),(0,0,0),309,iron,48)
    base.ring((0,0,2),260,242,5,steel,64)
    base.ring((0,0,2),185,176,6,ochre,64)
    for k in range(48):
        a = k*tau/48
        p = Vector((cos(a)*218,sin(a)*218,0))
        h = 19+14*(k%4==0)
        base.box(p+Vector((0,0,h*.5)),(40,24,h),steel,(0,0,a))
        base.box(p+Vector((0,0,h)),(41,24,1.3),snow,(0,0,a))
        base.box(p*.9+Vector((0,0,h)),(2,18,3),lamp,(0,0,a))
        if k%3==0:
            base.box(p*1.25+Vector((0,0,8)),(54,58,18),dark,(0,0,a))
            base.box(p*1.25+Vector((0,0,18)),(38,47,3),steel,(0,0,a))
    base.finish(kit,'Heater towns')
    ways = Batch()
    for i,(x,y) in enumerate(sites):
        turbine = empty(col,'Meridian %02d'%(i+1),(x,y,0))
        turbine.instance_type = 'COLLECTION'
        turbine.instance_collection = kit
        for a,b in sites[:i]:
            if hypot(x-a,y-b)<3460:
                ways.beam((x,y,-2),(a,b,-2),52,14,dark)
                ways.beam((x,y,6),(a,b,6),24,6,steel)
    ways.finish(col,'Power interchange')


def _sequence(col,rng):
    core,sheath = plasma_shader(False,True),plasma_shader(False,False)
    for k,(x,y,f) in enumerate(SITES):
        strength = rng.uniform(.87,1.16)
        reach = rng.uniform(4680,6840)
        for inner,shader,w,h in ((False,sheath,46.,reach*.92),(True,core,24.,reach)):
            ob = column(col,'Ion stream • %02d'%(k+1),shader,(x,y,214),h,w,inner,k*.53)
            for dt,r,z in ((-1,.004,.00001),(1,.54,.008),(3,.92,.07),(7,1.,.34),
                           (12,1.,.78),(18,.96,1.),(41,1.08,1.09),(80,.96,1.1)):
                key(ob,'scale',f+dt,(r*strength,r*strength,z))
            key(ob,'rotation_euler',f,(0,0,k))
            key(ob,'rotation_euler',f+74,(0,0,k+(-.74 if inner else .43)))
        # Light spills into the underside and the torn lips of the inversion.
        lamp = point(col,'Ionospheric reflection • %02d'%(k+1),(x,y,546),(.089,.64,1.),0,146)
        for dt,p in ((0,0),(4,1.35),(10,.87),(31,1.)):
            key(lamp.data,'energy',f+dt,3420000.*p*strength)
        pilot = point(col,'Apron flash • %02d'%(k+1),(x,y,289),(1.,.48,.20),0,59)
        for dt,p in ((-4,0),(1,1.),(7,.41),(10,.23)):
            key(pilot.data,'energy',f+dt,p*530000.)


def build(col):
    rng = Random(213)
    sites = [(x,y) for x,y,_ in SITES]
    basin(col,'orbit',sites)
    _field(col,rng,sites)
    _cloudscape(col,rng,sites)
    _sequence(col,rng)
