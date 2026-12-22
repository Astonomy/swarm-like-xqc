"""Shared surface finishes, low winter sun, distance extinction."""
import bpy
from mathutils import Vector
from forge import M, scene, obj, keys, rad

mist = None

class Graph:
    def __init__(self,tree):
        self.tree = tree
        self.nr = 0

    def node(self,kind):
        n = self.tree.nodes.new(kind)
        n.location = (-1400+220*(self.nr%8),-380*(self.nr//8))
        self.nr += 1
        return n

    def put(self,n,slot,value):
        if hasattr(value,'is_output'):
            self.tree.links.new(value,n.inputs[slot])
        else:
            n.inputs[slot].default_value = value

    def math(self,operation,x,y,clamp=False):
        n = self.node('ShaderNodeMath')
        n.operation = operation
        n.use_clamp = clamp
        self.put(n,0,x)
        self.put(n,1,y)
        return n.outputs[0]

    def vec(self,operation,x,y=None):
        n = self.node('ShaderNodeVectorMath')
        n.operation = operation
        self.put(n,0,x)
        if y is not None:
            self.put(n,1,y)
        return n.outputs['Value' if operation in ('LENGTH','DOT_PRODUCT') else 'Vector']

    def noise(self,v,scale,detail=5,rough=.64,distort=.18):
        n = self.node('ShaderNodeTexNoise')
        for slot,value in [('Vector',v),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',distort)]:
            self.put(n,slot,value)
        return n.outputs['Fac']

    def ramp(self,x,stops):
        n = self.node('ShaderNodeValToRGB')
        self.put(n,'Fac',x)
        els = n.color_ramp.elements
        for i,(pos,c) in enumerate(stops):
            e = els[i] if i<2 else els.new(pos)
            e.position = pos
            e.color = (*c,1) if isinstance(c,tuple) else (c,c,c,1)
        return n.outputs['Color']

    def emit(self,color,strength):
        n = self.node('ShaderNodeEmission')
        self.put(n,'Color',color)
        if isinstance(strength,list):
            keys(n.inputs['Strength'],'default_value',strength)
        else:
            self.put(n,'Strength',strength)
        return n.outputs[0]

    def mix(self,fac,a,b):
        n = self.node('ShaderNodeMixShader')
        for i,x in enumerate((fac,a,b)):
            self.put(n,i,x)
        return n.outputs[0]

def material(name):
    mat = bpy.data.materials.new(name)
    M[name] = mat
    if hasattr(mat,'cycles') and hasattr(mat.cycles,'emission_sampling'):
        mat.cycles.emission_sampling = 'NONE'
    mat.node_tree.nodes.clear()
    g = Graph(mat.node_tree)
    return g,g.node('ShaderNodeOutputMaterial')

def mist_group():
    global mist
    mist = bpy.data.node_groups.new('Aerosols | optical depth','ShaderNodeTree')
    mist.interface.new_socket(name='Surface',in_out='INPUT',socket_type='NodeSocketShader')
    mist.interface.new_socket(name='Veiled',in_out='OUTPUT',socket_type='NodeSocketShader')
    g = Graph(mist)
    s = g.node('NodeGroupInput')
    dist = g.node('ShaderNodeCameraData').outputs['View Distance']
    ray = g.node('ShaderNodeLightPath').outputs['Is Camera Ray']
    density = g.node('ShaderNodeValue').outputs[0]
    keys(density,'default_value',[(1,-.00172),(51,-.00172),(52,-.00086),(107,-.00086),
         (108,-.004),(148,-.004),(149,-.00142),(177,-.00142),(178,-.00097),(221,-.00097),
         (222,-.00115),(288,-.00115)])
    # The near field is below the windblown haze. Preserve contact shadows.
    near = g.math('DIVIDE',dist,g.math('ADD',dist,115))
    optical_depth = g.math('MULTIPLY',g.math('MULTIPLY',dist,near),density)
    trans = g.math('POWER',2.718281828,optical_depth)
    fac = g.math('MULTIPLY',ray,g.math('SUBTRACT',1,trans))
    glow = g.node('ShaderNodeRGB').outputs[0]
    pale = (.75,.956,1.02,1)
    dark = (.046,.081,.099,1)
    high = (.39,.62,.81,1)
    keys(glow,'default_value',[(107,pale),(108,dark),(148,dark),(149,pale),(221,pale),(222,high)])
    fog = g.emit(glow,1)
    g.put(g.node('NodeGroupOutput'),'Veiled',g.mix(fac,s.outputs['Surface'],fog))

def finish(g,out,surface):
    n = g.node('ShaderNodeGroup')
    n.node_tree = mist
    g.put(n,'Surface',surface)
    g.put(out,'Surface',n.outputs[0])
    out.location = (n.location.x+220,n.location.y)

def lit(name,color,power):
    g,out = material(name)
    finish(g,out,g.emit((*color,1),power))

def tint(col,fac):
    return tuple(c*fac for c in col)

def finish_metal(name,col,metal,rough,scale,deep,wear=0):
    g,out = material(name)
    p = g.node('ShaderNodeBsdfPrincipled')
    M[name].diffuse_color = (*col,1)
    g.put(p,'Metallic',metal)
    co = g.node('ShaderNodeTexCoord').outputs['Object']
    stretch = (1,1,.21) if metal>.2 else (.36,1,1)
    v = g.vec('MULTIPLY',co,stretch)
    broad = g.noise(v,scale,6,.68)
    grain = g.vec('MULTIPLY',co,(1,1,.045)) if name in ('steel','chrome','brass') else co
    micro = g.noise(grain,scale*15,3,.62,.05)
    f = g.math('ADD',g.math('MULTIPLY',broad,.76),g.math('MULTIPLY',micro,.24))
    stops = [(.29,tint(col,.32)),(.49,col),(.70,tint(col,1.53))]
    if wear:
        stops = [(.32,(.045,.037,.03)),(.396,(.14,.125,.106)),(.415,tint(col,.56)),(.54,col),(.69,tint(col,1.42))]
    elif name in ('snow','frost'):
        stops = [(.25,(.25,.34,.38)),(.45,tint(col,.92)),(.71,tint(col,1.22))]
    elif name == 'ice':
        stops = [(.27,(.017,.058,.078)),(.48,col),(.59,(.235,.4,.43)),(.67,(.6,.76,.78))]
    if name=='massif':
        # Snowline breaks up across slopes, exposed layers stay visible below cornices.
        normal = g.node('ShaderNodeNewGeometry').outputs['Normal']
        slope = g.vec('DOT_PRODUCT',normal,(0,0,1))
        snow = g.math('ADD',slope,g.math('MULTIPLY',g.math('SUBTRACT',broad,.5),.88))
        snow = g.math('ADD',snow,g.math('MULTIPLY',g.math('SUBTRACT',micro,.5),.4))
        f = g.math('MULTIPLY',snow,.83,True)
        stops = [(.19,(.029,.043,.055)),(.42,(.065,.083,.094)),(.527,(.123,.159,.17)),
                 (.56,(.24,.38,.43)),(.60,(.42,.59,.64)),(.71,(.68,.802,.83)),(.95,(.87,.917,.96))]
    g.put(p,'Base Color',g.ramp(f,stops))
    g.put(p,'Roughness',g.ramp(f,[(.29,min(.94,rough+.22)),(.68,max(.11,rough-.14))]))
    bump = g.node('ShaderNodeBump')
    g.put(bump,'Strength',.36)
    g.put(bump,'Distance',deep)
    g.put(bump,'Height',g.math('ADD',broad,g.math('MULTIPLY',micro,.26)))
    g.put(p,'Normal',bump.outputs['Normal'])
    finish(g,out,p.outputs[0])

def sky():
    world = bpy.data.worlds.new('Polar inversion')
    scene.world = world
    g = Graph(world.node_tree)
    out = next(n for n in world.node_tree.nodes if n.type=='OUTPUT_WORLD')
    bg = next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    co = g.node('ShaderNodeTexCoord').outputs['Generated']
    z = g.vec('DOT_PRODUCT',co,(0,0,1))
    f = g.noise(g.vec('MULTIPLY',co,(1,1,4)),4,7,.68,.42)
    h = g.math('ADD',z,g.math('MULTIPLY',g.math('SUBTRACT',f,.45),.58))
    air = g.ramp(h,[(0,(.84,1,1.05)),(.17,(.44,.64,.74)),(.54,(.125,.26,.38)),(1,(.045,.095,.18))])
    g.put(bg,'Color',air)
    g.put(bg,'Strength',.82)
    g.put(out,'Surface',bg.outputs[0])
    sun = bpy.data.lights.new('Winter | rim','SUN')
    sun.energy = 4.25
    sun.angle = rad(4)
    sun.color = (1,.842,.66)
    o = obj('Polar day',sun)
    o.rotation_euler = Vector((.83,-.38,-.58)).to_track_quat('-Z','Y').to_euler()

def build():
    mist_group()
    sky()
    for desc in [
        ('iron',(.052,.073,.085),.76,.36,.48,.032),
        ('steel',(.29,.327,.34),.84,.29,1.3,.008),
        ('chrome',(.57,.62,.65),.94,.196,3,.003),
        ('hull',(.42,.485,.47),.48,.415,.82,.029,1),
        ('oxide',(.243,.062,.021),.53,.48,.74,.026,1),
        ('ochre',(.75,.319,.037),.52,.37,.92,.025,1),
        ('brass',(.46,.225,.091),.81,.3,2,.01),
        ('black',(.014,.022,.026),.44,.48,2.8,.022),
        ('rubber',(.024,.028,.03),.04,.62,3,.035),
        ('glass',(.009,.056,.073),.47,.14,.82,.002),
        ('basalt',(.068,.089,.104),.12,.72,.14,.56),
        ('massif',(.48,.61,.65),.035,.79,.053,1.8),
        ('cement',(.246,.258,.247),.17,.79,.32,.18),
        ('snow',(.67,.787,.82),.03,.72,.19,.165),
        ('frost',(.63,.753,.805),.04,.61,1.84,.056),
        ('ice',(.072,.196,.24),.18,.244,.26,.09),
        ('firn',(.28,.484,.553),.08,.39,.046,.78),
        ('ash',(.125,.161,.169),.12,.61,1,.095),
    ]:
        finish_metal(*desc)
    for name,c,power in [
        ('amber',(1,.302,.043),4.2),('lamp',(1,.77,.49),9),
        ('red',(1,.024,.008),9),('blue',(.32,.775,1),6),
        ('office',(1,.698,.35),1.66),('strip',(.67,.919,1),3.3),
    ]:
        lit(name,c,power)
