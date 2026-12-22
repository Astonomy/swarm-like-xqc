"""Low-level mesh batching, local frames and native animation."""
import math
from math import sin, cos, pi, radians as rad, tau
import bpy
from mathutils import Vector
from bpy_extras.anim_utils import animdata_get_channelbag_for_assigned_slot

scene = bpy.context.scene
M = {}
groups = {}
current = None

def section(name):
    global current
    if name not in groups:
        groups[name] = bpy.data.collections.new(name)
        scene.collection.children.link(groups[name])
    current = groups[name]

def obj(name, data=None, loc=(0,0,0), parent=None):
    o = bpy.data.objects.new(name, data)
    current.objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location = loc
    if data is None:
        o.empty_display_size = .5
    return o

def copy_mesh(o, loc, yaw=0, scale=1, parent=None):
    item = obj(o.name, o.data, loc, parent)
    item.rotation_euler.z = yaw
    item.scale = (scale,)*3
    return item

def keys(o, prop, values, linear=False, index=-1):
    for f,v in values:
        if index == -1:
            setattr(o, prop, v)
        else:
            getattr(o,prop)[index] = v
        o.keyframe_insert(data_path=prop, frame=f, index=index)
    if linear:
        owner = o.id_data
        bag = animdata_get_channelbag_for_assigned_slot(owner.animation_data)
        if bag:
            for fc in bag.fcurves:
                if fc.data_path == prop and (index == -1 or fc.array_index == index):
                    for p in fc.keyframe_points:
                        p.interpolation = 'LINEAR'

def move(o, values, linear=False):
    keys(o, 'location', values, linear)

def turn(o, axis, values, linear=False):
    keys(o,'rotation_euler',values,linear,axis)

def size(o, values):
    keys(o,'scale',[(f,(s,)*3 if isinstance(s,(float,int)) else s) for f,s in values])

def polar(r,a,z=0):
    return (r*cos(a),r*sin(a),z)

def light(name, pos, color, power, radius, parent=None, target=None, kind='POINT'):
    d = bpy.data.lights.new(name,kind)
    o = obj(name,d,pos,parent)
    d.color = color
    if kind == 'AREA':
        d.shape = 'DISK'
        d.size = radius
    else:
        d.shadow_soft_size = radius
    if target is not None:
        o.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    if isinstance(power,list):
        keys(d,'energy',power)
    else:
        d.energy = power
    return o

class Batch:
    def __init__(self):
        self.v, self.f, self.mi, self.mats, self.smooth = [], [], [], {}, []
        self.frame()

    def frame(self,origin=(0,0,0),yaw=0,scale=1):
        self.base = origin
        self.c,self.s,self.k = cos(yaw)*scale,sin(yaw)*scale,scale

    def verts(self,vs):
        start = len(self.v)
        u,v,w = self.base
        c,s,k = self.c,self.s,self.k
        self.v.extend((u+c*x-s*y,v+s*x+c*y,w+k*z) for x,y,z in vs)
        return start

    def face(self,mat,indices,smooth=False):
        if smooth:
            self.smooth.append(len(self.f))
        self.f.append(indices)
        self.mi.append(self.mats.setdefault(mat,len(self.mats)))

    def loft(self,mat,rings,cap=True,smooth=False):
        # Equal closed polygons, CCW looking back toward the first section.
        n = len(rings[0])
        i = self.verts(p for ring in rings for p in ring)
        if cap:
            self.face(mat,tuple(range(i+n-1,i-1,-1)))
        for _ in rings[1:]:
            for j in range(n):
                a,b = i+j,i+(j+1)%n
                self.face(mat,(a,b,b+n,a+n),smooth)
            i += n
        if cap:
            self.face(mat,tuple(range(i,i+n)))

    def box(self,m,p,d,ch=0):
        x,y,z = p
        a,b,h = (v*.5 for v in d)
        if ch:
            t = min(ch,a*.95,b*.95)
            xy = [(-a+t,-b),(a-t,-b),(a,-b+t),(a,b-t),(a-t,b),(-a+t,b),(-a,b-t),(-a,-b+t)]
        else:
            xy = [(-a,-b),(a,-b),(a,b),(-a,b)]
        self.loft(m,[[(x+i,y+j,z+q) for i,j in xy] for q in (-h,h)])

    def prism(self,m,profile,y,width):
        # x/z profile counterclockwise as seen from -Y.
        self.loft(m,[[(x,t,z) for x,z in profile] for t in (y+width*.5,y-width*.5)])

    def drift(self,mat,p,length,width,height):
        # Low, asymmetric wind-packed mound, broad tail in the wind direction.
        x,y,z = p
        rings = []
        for shift,r,h in [(0,1,-.09),(-.01,.87,.28),(-.08,.68,.61),(-.14,.41,.88),(-.19,.14,1)]:
            ring = []
            for j in range(11):
                a = tau*j/11
                k = r*(1+.118*sin(a*3+x)+.074*sin(a*5+y))
                ring.append((x+length*(shift+.5*k*cos(a)),y+width*.5*k*sin(a),
                             z+height*(h+.055*r*sin(2*a+x))))
            rings.append(ring)
        self.loft(mat,rings,True,True)

    def beam(self,m,p,q,w,h=None,up=(0,0,1)):
        a,b = Vector(p),Vector(q)
        z = (b-a).normalized()
        u = z.cross(Vector(up))
        if u.length < .001:
            u = z.cross(Vector((0,1,0)))
        u.normalize()
        v = z.cross(u)*((h if h is not None else w)*.5)
        u *= w*.5
        self.loft(m,[[c-u-v,c+u-v,c+u+v,c-u+v] for c in (a,b)])

    def rod(self,m,p,q,r,n=10,r2=None,smooth=True):
        a,b = Vector(p),Vector(q)
        z = (b-a).normalized()
        u = z.orthogonal().normalized()
        v = z.cross(u)
        dirs = [u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
        self.loft(m,[[center+d*radius for d in dirs] for center,radius in
                     ((a,r),(b,r if r2 is None else r2))],True,smooth)

    def cyl(self,m,r,z0,z1,n=48,r2=None,x=0,y=0):
        self.rod(m,(x,y,z0),(x,y,z1),r,n,r2)

    def pipe(self,m,pts,r,n=8):
        for a,b in zip(pts,pts[1:]):
            self.rod(m,a,b,r,n)

    def ring(self,m,ri,ro,z,h,n=64,a=0,b=tau,shift=0):
        # Annulus with optional radial flare. Profile runs from bore to outside.
        self.lathe(m,[(ri,z-h*.5),(ro,z-h*.5),(ro+shift,z+h*.5),(ri+shift,z+h*.5)],n,a,b)

    def lathe(self,m,profile,n=64,a=0,b=tau):
        rings = [[polar(r,a+(b-a)*i/n,z) for r,z in reversed(profile)] for i in range(n+1)]
        self.loft(m,rings,b-a<tau-.00001)

    def truss(self,p,q,height,w,steps,m='iron',brace='steel'):
        a,b = Vector(p),Vector(q)
        t = Vector((0,0,height))
        self.beam(m,a,b,w)
        self.beam(m,a+t,b+t,w)
        for i in range(steps):
            self.beam(brace,a.lerp(b,i/steps)+t*(i%2),a.lerp(b,(i+1)/steps)+t*(1-i%2),w*.59)

    def rail(self,p,q,h=1.15,step=2.6,w=.052,m='steel'):
        a,b = Vector(p),Vector(q)
        t = Vector((0,0,h))
        for f in (.48,1):
            self.beam(m,a+t*f,b+t*f,w)
        count = max(1,math.ceil((a-b).length/step))
        for i in range(count+1):
            c = a.lerp(b,i/count)
            self.beam(m,c,c+t,w*1.2)

    def finish(self,name,loc=(0,0,0),parent=None,bevel=0):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for material in self.mats:
            mesh.materials.append(M[material])
        mesh.polygons.foreach_set('material_index',self.mi)
        for i in self.smooth:
            mesh.polygons[i].use_smooth = True
        mesh.update()
        o = obj(name,mesh,loc,parent)
        if bevel:
            mod = o.modifiers.new('Machined edges','BEVEL')
            mod.width = bevel
            mod.segments = 2
            mod.limit_method = 'ANGLE'
            mod.angle_limit = .61
            mod.harden_normals = True
        return o
