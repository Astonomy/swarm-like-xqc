"""Metre-scale drawing primitives, film stock and native animation utilities."""
from math import sin, cos, tau, pi
from functools import lru_cache
import bpy
from mathutils import Vector, Euler, Matrix
from bpy_extras.anim_utils import animdata_get_channelbag_for_assigned_slot

# Linear reflectances. Diffuse variation, roughness and relief come from the same oxide mask.
_palette = {
    'dark': ((.021,.032,.040), .63,.45,0,.54,1.6),
    'iron': ((.072,.100,.114), .67,.39,0,.64,1.2),
    'steel': ((.245,.29,.31), .79,.30,0,.47,2.8),
    'chrome': ((.60,.67,.68), .94,.18,0,.16,6.0),
    'paint': ((.57,.57,.49), .33,.38,0,.50,1.75),
    'yellow': ((.68,.285,.041), .35,.41,0,.58,2.1),
    'red': ((.41,.066,.017), .29,.48,0,.66,1.25),
    'glass': ((.016,.068,.091), .48,.13),
    'snow': ((.765,.85,.89), .015,.74,0,.24,1.85),
    'rubber': ((.018,.021,.022), .01,.71,0,.39,5.4),
    'lamp': ((.68,.89,1.0),0,.24,6.5),
    'amber': ((1.0,.235,.036),0,.24,7.5),
    'cyan': ((.118,.65,1.0),0,.25,6.0),
    'hot': ((1.0,.55,.22),0,.32,10.0),
}
_cache = {}
_stage = ''
_extinction = 0
_clear = 0
_air = (.57,.71,.75)


def stage(name, visibility, air=(.57,.71,.75), clear=0):
    global _stage, _extinction, _air, _clear
    _stage, _extinction, _air = name, (1 / visibility if visibility else 0), air
    _clear = clear


def _rgba(rgb):
    return tuple(rgb[:3]) + (1.0,)


def mist(tree, bsdf):
    """Analytic aerial perspective for camera rays only, no kilometre-scale volume."""
    if not _extinction:
        return
    nodes, link = tree.nodes, tree.links.new
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    camera = nodes.new('ShaderNodeCameraData')
    camera.location = (-670,-620)
    attenuation = nodes.new('ShaderNodeMath')
    attenuation.location = (-440,-620)
    attenuation.operation = 'MULTIPLY_ADD'
    link(camera.outputs['View Distance'], attenuation.inputs[0])
    attenuation.inputs[1].default_value = -_extinction
    attenuation.inputs[2].default_value = _clear*_extinction
    transmission = nodes.new('ShaderNodeMath')
    transmission.location = (-220,-620)
    transmission.operation = 'EXPONENT'
    link(attenuation.outputs[0], transmission.inputs[0])
    path = nodes.new('ShaderNodeLightPath')
    path.location = (-220,-810)
    factor = nodes.new('ShaderNodeMath')
    factor.location = (10,-600)
    factor.operation = 'SUBTRACT'
    link(path.outputs['Is Camera Ray'], factor.inputs[0])
    link(transmission.outputs[0], factor.inputs[1])
    factor.use_clamp = True
    fog = nodes.new('ShaderNodeEmission')
    fog.location = (200,-330)
    fog.inputs['Color'].default_value = _rgba(_air)
    mix = nodes.new('ShaderNodeMixShader')
    mix.location, output.location = (460,200), (680,200)
    link(factor.outputs[0], mix.inputs[0])
    link(bsdf.outputs[0], mix.inputs[1])
    link(fog.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output.inputs['Surface'])


def material(name, color=None, metal=0., rough=.5, glow=0., grain=0., scale=1.):
    token = _stage, name
    if token in _cache:
        return _cache[token]
    if color is None:
        return material(name, *_palette[name])
    mat = bpy.data.materials.new(_stage + ' | ' + name)
    _cache[token] = mat
    mat.diffuse_color = _rgba(color)
    # Camera-only haze would otherwise make even whole mountain ranges
    # candidates for the Cycles mesh light tree.
    cycles = getattr(mat,'cycles',None)
    if _extinction and not glow and getattr(cycles,'emission_sampling',None)=='AUTO':
        cycles.emission_sampling = 'NONE'
    tree = mat.node_tree
    nodes, link = tree.nodes, tree.links.new
    s = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    s.inputs['Base Color'].default_value = _rgba(color)
    s.inputs['Metallic'].default_value = metal
    s.inputs['Roughness'].default_value = rough
    s.inputs['Emission Color'].default_value = _rgba(color)
    s.inputs['Emission Strength'].default_value = glow
    if grain:
        tex = nodes.new('ShaderNodeTexCoord')
        tex.location = (-1250,150)
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-1040,150)
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 4.
        noise.inputs['Roughness'].default_value = .64
        link(tex.outputs['Object'],noise.inputs['Vector'])
        oxide = nodes.new('ShaderNodeValToRGB')
        oxide.location = (-760,310)
        ramp = oxide.color_ramp
        for elem, t, v in zip(ramp.elements,(.31,.63),(-.76,.24)):
            elem.position = t
            elem.color = _rgba([min(1,x*(1+v*grain)) for x in color])
        pigment = noise.outputs['Fac']
        if name in ('iron','steel','chrome','yellow','paint','red','dark'):
            # The long axis of the streaks follows gravity on painted plates.
            # On bright stock it follows the direction of the mill finish.
            brush = name in ('steel','chrome')
            axis = nodes.new('ShaderNodeVectorMath')
            axis.operation = 'MULTIPLY'
            axis.location = (-1360,665)
            axis.inputs[1].default_value = (.58,.58,15.2) if brush else (.42,.42,.071)
            link(tex.outputs['Object'],axis.inputs[0])
            bloom = nodes.new('ShaderNodeTexNoise')
            bloom.location = (-1150,660)
            bloom.inputs['Scale'].default_value = .97
            bloom.inputs['Detail'].default_value = 5.
            bloom.inputs['Roughness'].default_value = .57
            link(axis.outputs['Vector'],bloom.inputs['Vector'])
            combine = nodes.new('ShaderNodeMath')
            combine.operation = 'ADD'
            combine.location = (-931,700)
            link(pigment,combine.inputs[0])
            link(bloom.outputs['Fac'],combine.inputs[1])
            # Keep full tonal range after averaging the two frequencies.
            normalize = nodes.new('ShaderNodeMath')
            normalize.operation = 'MULTIPLY_ADD'
            normalize.location = (-729,701)
            normalize.inputs[1].default_value = .78
            normalize.inputs[2].default_value = -.28
            link(combine.outputs[0],normalize.inputs[0])
            pigment = normalize.outputs[0]
        link(pigment,oxide.inputs['Fac'])
        link(oxide.outputs['Color'], s.inputs['Base Color'])
        wear = nodes.new('ShaderNodeMapRange')
        wear.location = (-735,30)
        for k,val in [('From Min',.28),('From Max',.68),('To Min',min(.95,rough+.31*grain)),('To Max',max(.08,rough-.14*grain))]:
            wear.inputs[k].default_value = val
        link(pigment,wear.inputs['Value'])
        link(wear.outputs['Result'],s.inputs['Roughness'])
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-460,-210)
        bump.inputs['Strength'].default_value = grain*.39
        bump.inputs['Distance'].default_value = .024/max(scale,.1)
        link(noise.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],s.inputs['Normal'])
    mist(tree,s)
    return mat


def empty(col, name, loc=(0,0,0), parent=None):
    ob = bpy.data.objects.new(name,None)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    ob.empty_display_type = 'PLAIN_AXES'
    return ob


def key(obj, path, frame, value):
    setattr(obj,path,value)
    obj.keyframe_insert(data_path=path, frame=frame)


def linear(obj, path=None):
    bag = animdata_get_channelbag_for_assigned_slot(obj.animation_data) if obj.animation_data else None
    if bag:
        for fc in bag.fcurves:
            if path is None or fc.data_path == path:
                for p in fc.keyframe_points:
                    p.interpolation = 'LINEAR'


def _light(col, kind, name, loc, color, power, parent):
    light = bpy.data.lights.new(name,kind)
    light.color = color
    light.energy = power
    ob = bpy.data.objects.new(name,light)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


def point(col, name, loc, color, power, radius, parent=None):
    ob = _light(col,'POINT',name,loc,color,power,parent)
    ob.data.shadow_soft_size = radius
    return ob


def area(col, name, loc, target, color, power, size, parent=None):
    ob = _light(col,'AREA',name,loc,color,power,parent)
    ob.data.shape = 'DISK'
    ob.data.size = size
    ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob


@lru_cache(maxsize=96)
def _circle(n):
    return tuple((cos(tau*i/n),sin(tau*i/n)) for i in range(n))


def _orient(rot):
    if isinstance(rot, Matrix):
        return rot.to_3x3()
    return Euler(rot).to_matrix()


_CORNERS = ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
            (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))
_BOX = ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))


def _chamfer():
    # Three points per original corner, one on each adjacent broad face.
    faces, edges = [], {}
    for quad in _BOX:
        axis = next(j for j in range(3) if len({_CORNERS[i][j] for i in quad}) == 1)
        faces.append(tuple(3*i+axis for i in quad))
        for a,b in zip(quad,quad[1:]+quad[:1]):
            if (b,a) in edges:
                other = edges[b,a]
                faces.append((3*b+axis,3*a+axis,3*a+other,3*b+other))
            else:
                edges[a,b] = axis
    for i,(x,y,z) in enumerate(_CORNERS):
        tri = (3*i,3*i+1,3*i+2)
        faces.append(tri if x*y*z>0 else tri[::-1])
    return faces


_BEVEL = _chamfer()


class Batch:
    def __init__(self):
        self.v, self.f, self.mi, self.smooth = [], [], [], []
        self.slots = {}

    def _mark(self, mat, smooth=False):
        count = len(self.f)-len(self.mi)
        self.mi.extend([self.slots.setdefault(mat,len(self.slots))]*count)
        self.smooth.extend([smooth]*count)

    def face(self, points, mat):
        i = len(self.v)
        self.v.extend(tuple(p) for p in points)
        self.f.append(tuple(range(i,len(self.v))))
        self._mark(mat)

    def box(self, center, size, mat, rot=None, bevel=0):
        x,y,z = (abs(d)*.5 for d in size)
        t = min(bevel,.88*min(x,y,z))
        i = len(self.v)
        if t > 0:
            verts = [(sx*(x-(j!=0)*t), sy*(y-(j!=1)*t), sz*(z-(j!=2)*t))
                     for sx,sy,sz in _CORNERS for j in range(3)]
            faces = _BEVEL
        else:
            verts = [(sx*x,sy*y,sz*z) for sx,sy,sz in _CORNERS]
            faces = _BOX
        if rot is None:
            u,v,w = center
            self.v.extend((a+u,b+v,c+w) for a,b,c in verts)
        else:
            R,C = _orient(rot),Vector(center)
            self.v.extend(tuple(C+R@Vector(p)) for p in verts)
        self.f.extend(tuple(i+k for k in f) for f in faces)
        self._mark(mat)

    def beam(self, a, b, w, d, mat):
        A,B = Vector(a),Vector(b)
        vec = B-A
        if vec.length > 1.e-7:
            self.box((A+B)*.5,(w,d,vec.length),mat,vec.to_track_quat('Z','Y').to_matrix())

    def pipe(self, a, b, radius, mat, n=12, r2=None, caps=True):
        A,B = Vector(a),Vector(b)
        axis = B-A
        if axis.length < 1.e-7:
            return
        axis.normalize()
        U = axis.cross((0,0,1) if abs(axis.z)<.95 else (0,1,0)).normalized()
        V = axis.cross(U)
        top = radius if r2 is None else r2
        i = len(self.v)
        radial = [U*x+V*y for x,y in _circle(n)]
        self.v.extend(tuple(A+u*radius) for u in radial)
        if top == 0:
            self.v.append(tuple(B))
            self.f.extend((i+j,i+(j+1)%n,i+n) for j in range(n))
        else:
            self.v.extend(tuple(B+u*top) for u in radial)
            self.f.extend((i+j,i+(j+1)%n,i+n+(j+1)%n,i+n+j) for j in range(n))
        self._mark(mat,n>=10)
        if caps:
            self.f.append(tuple(reversed(range(i,i+n))))
            if top:
                self.f.append(tuple(range(i+n,i+2*n)))
            self._mark(mat)

    def ring(self, center, outer, inner, height, mat, n=64, start=0, end=tau):
        x,y,z = center
        i = len(self.v)
        full = abs(end-start-tau)<1.e-6
        for j in range(n+int(not full)):
            a = start+(end-start)*j/n
            c,s = cos(a),sin(a)
            self.v.extend((x+r*c,y+r*s,z+h) for r,h in
                          ((outer,-height*.5),(outer,height*.5),(inner,height*.5),(inner,-height*.5)))
        for j in range(n):
            a,b = i+4*j,i+4*((j+1)%n if full else j+1)
            self.f.extend((a+k,b+k,b+(k+1)%4,a+(k+1)%4) for k in range(4))
        if not full:
            self.f.extend(((i,i+1,i+2,i+3),tuple(i+4*n+k for k in (3,2,1,0))))
        self._mark(mat)

    def ball(self, center, radii, mat, n=12):
        x,y,z = center
        rx,ry,rz = radii
        base = len(self.v)
        self.v.append((x,y,z-rz))
        m = max(3,n//2)
        for k in range(1,m):
            a = pi*(k/m-.5)
            self.v.extend((x+rx*cos(a)*u,y+ry*cos(a)*v,z+rz*sin(a)) for u,v in _circle(n))
        tip = len(self.v)
        self.v.append((x,y,z+rz))
        for j in range(n):
            p,q = j,(j+1)%n
            self.f.append((base,base+1+q,base+1+p))
            for k in range(m-2):
                a = base+1+k*n
                self.f.append((a+p,a+q,a+n+q,a+n+p))
            self.f.append((tip-n+p,tip-n+q,tip))
        self._mark(mat,True)

    def finish(self, col, name, parent=None, loc=(0,0,0), rot=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for mat in self.slots:
            mesh.materials.append(mat)
        if self.f:
            mesh.polygons.foreach_set('material_index',self.mi)
            mesh.polygons.foreach_set('use_smooth',self.smooth)
        mesh.update()
        ob = bpy.data.objects.new(name,mesh)
        col.objects.link(ob)
        ob.parent = parent
        ob.location = loc
        if rot is not None:
            ob.rotation_euler = rot.to_euler() if isinstance(rot,Matrix) else rot
        return ob
