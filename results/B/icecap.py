"""The ice cap. All elevations and aerial falloff are in metres."""
from math import sin, cos, tau, exp, hypot, atan2, sqrt, pi
from random import Random
from mathutils import Vector
from mathutils.noise import noise
from foundry import Batch, material, key, linear


def n3(x,y,z):
    return noise(Vector((x,y,z)), noise_basis='PERLIN_ORIGINAL')


def geology(name, size, white=.85):
    # Snow line follows the actual slope, with outcrops exposed to wind scour.
    m = material(name,(.63,.72,.76),.07,.65,grain=.38,scale=1.2/size)
    tree = m.node_tree
    node, link = tree.nodes.new, tree.links.new
    s = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    tc = node('ShaderNodeTexCoord')
    tc.location = (-1540,890)
    tex = node('ShaderNodeTexNoise')
    tex.location = (-1320,780)
    tex.inputs['Scale'].default_value = .16/size
    tex.inputs['Detail'].default_value = 6.
    tex.inputs['Roughness'].default_value = .69
    link(tc.outputs['Object'],tex.inputs['Vector'])
    gn = node('ShaderNodeNewGeometry')
    gn.location = (-1540,1150)
    slope = node('ShaderNodeVectorMath')
    slope.operation = 'DOT_PRODUCT'
    slope.inputs[1].default_value = (.16,-.08,1)
    slope.location = (-1290,1110)
    link(gn.outputs['Normal'],slope.inputs[0])
    mask = node('ShaderNodeMath')
    mask.operation = 'MULTIPLY_ADD'
    mask.inputs[1].default_value = .58
    mask.location = (-1020,960)
    link(tex.outputs['Fac'],mask.inputs[0])
    link(slope.outputs['Value'],mask.inputs[2])
    mask2 = node('ShaderNodeValToRGB')
    mask2.location = (-800,895)
    r = mask2.color_ramp
    r.elements[0].position = .07
    r.elements[0].color = (.025,.04,.055,1)
    r.elements[1].position = 1
    r.elements[1].color = (.78*white,.89*white,.95*white,1)
    # Remap to [0,1] before the ramp, preserving the bright lee end.
    adjust = node('ShaderNodeMath')
    adjust.operation = 'SUBTRACT'
    adjust.inputs[1].default_value = .42
    adjust.location = (-1010,715)
    link(mask.outputs[0],adjust.inputs[0])
    for a,c in ((.49,(.079,.102,.12)),(.555,(.18,.235,.25)),
                (.58,(.42*white,.55*white,.606*white)),(.794,(.66*white,.77*white,.83*white))):
        r.elements.new(a).color = (*c,1)
    link(adjust.outputs[0],mask2.inputs['Fac'])
    link(mask2.outputs['Color'],s.inputs['Base Color'])
    return m


def sheet(col, name, mat, nx, ny, pos, smooth=True):
    b = Batch()
    b.v = [pos(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    for j in range(ny):
        for i in range(nx):
            k = j*(nx+1)+i
            b.f.append((k,k+1,k+nx+2,k+nx+1))
    b._mark(mat,smooth)
    return b.finish(col,name)


def basin(col,mode,sites=()):
    aerial = mode=='orbit'
    road = mode=='road'
    edge = 1 if not aerial else 7
    m = geology('Folded basalt and rime',5*edge)
    def relief(u,v):
        x,y = (u-.5)*5400,(v-.38)*4800
        r = hypot(x*.95,y*.88)
        f = max(0,min(1,(r-355)/640))
        h = -.38
        if mode=='fire' and -268<y<-140 and abs(x)<142:
            h = -5
        if f>0:
            # Domain-warped parallel arêtes. Two crossing erosion directions.
            X = x+163*n3(x*.0018,y*.0023,3)
            Y = y+145*n3(x*.0019,y*.0026,6)
            ridges = 1-abs(n3(X*.0033,Y*.0017,4))
            h += f*f*(3-2*f)*max(-.2, 110+392*n3(x*.0014,y*.0015,7)
                       + 247*ridges**4 + 87*n3(X*.008,Y*.009,5)
                       + 34*n3(x*.021,y*.023,2)+11*n3(x*.052,y*.042,8))
            if road:
                pad = max(0,min(1,(hypot(x-170,y-560)-174)/163))
                h = (h+.38)*pad-.38
        if aerial:
            # Fault belts either side of the power grid.
            x,y = x*edge, y*edge+5200
            fade = max(0,min(1,(abs(x+.19*y)-2250)/4000))
            h = (h+.4)*(.12+1.82*fade)-12
            station = min((x-a)**2+(y-b)**2 for a,b in sites)
            h *= min(1,max(0,(sqrt(station)-390)/870))
            h -= 3
        return (x,y,h)
    sheet(col,'Permafrost • nunatak field',m,352,304,relief)
    if aerial:
        return
    # A finer inner shelf takes the industrial loads.
    ice = geology('Wind-polished floe',.7)
    def apron(u,v):
        x,y = (u-.5)*940,(v-.5)*940
        dist = hypot(x,y)
        t = max(0,min(1,(dist-170)/155))
        if road and abs(x)<238 and -28<y<49:
            z = -.23
        else:
            z = -.1 + t*(.75+1.3*n3(x*.03,y*.036,1)+.44*n3(x*.1,y*.1,4))
        if mode=='fire' and y<-158 and abs(x)<120:
            z = -4.
        return x,y,z
    sheet(col,'Wind slab',ice,152,152,apron)


def _bridge(b,a,c,w,iron,steel,yellow,snow,lamp):
    a,c = Vector(a),Vector(c)
    total = (c-a).length
    d = (c-a)/total
    side = Vector((d.y,-d.x,0))
    up = Vector((0,0,1))
    n = max(2,round(total/27))
    b.beam(a,c,w,1.55,iron)
    for k in (-1,1):
        for z in (-2.3,1.7):
            shift = side*(w*.49*k)+up*z
            b.beam(a+shift,c+shift,.5,.53,steel)
        for g in (1.2,2.4):
            shift = side*g*k+up
            b.beam(a+shift,c+shift,.23,.38,snow)
    for j in range(n):
        p,q = a.lerp(c,j/n),a.lerp(c,(j+1)/n)
        if j%2==0:
            for k in (-1,1):
                start = p-Vector((0,0,p.z+1))+side*k*w*.72
                b.beam(start,p+side*k*w*.29,2.4,3,steel)
            b.beam(p-w*.68*side-up*2.5,p+w*.68*side-up*2.5,3,1.8,yellow)
            b.pipe(p+side*w*.51,p+side*w*.51+up*4,.18,iron,6)
            b.ball(p+side*w*.51+up*4,(.32,.32,.4),lamp,6)
        for k in (-1,1):
            s = side*w*.49*k
            prev = p+s-up*2.3
            for u in range(1,7):
                end = p.lerp(q,u/6)+s+up*(1.7 if u%2 else -2.3)
                b.beam(prev,end,.28,.34,steel)
                prev = end


def district(col,mode):
    rng = Random(356)
    b = Batch()
    iron,steel,paint,dark,yellow,snow,lamp,amber,red = [material(x) for x in
        'iron steel paint dark yellow snow lamp amber red'.split()]
    blue = material('Cladding • arsenic',(.174,.252,.283),.42,.51,grain=.46,scale=.32)
    vents = []
    # Repeating thermal districts broken by utility rights-of-way.
    for i in range(-10,11):
        for j in range(-7,12):
            x,y = i*46.+rng.uniform(-5,5),j*41.+rng.uniform(-4,4)
            r = hypot(x,y)
            if r<216 or r>510 or rng.random()<.42:
                continue
            if mode=='road':
                if y<80 or abs(x-150)<185 and y>320:
                    continue
            elif x<55 and y<-45 or y<-170 and abs(x)<190:
                continue
            if abs(x)<23 or abs(y)<21 or abs(x-y)<22:
                continue
            w,d = rng.uniform(16,34),rng.uniform(15,31)
            h = rng.uniform(10,30)+rng.random()**5*64
            cl = rng.choice((iron,blue,steel,paint,blue))
            b.box((x,y,h*.45-2),(w,d,h*.9+6),cl,bevel=.64)
            b.box((x,y,.89*h),(w+1,d+1,1.6),dark)
            b.box((x,y,.91*h+1),(w+1.2,d+1.25,1.15),snow)
            b.box((x-w*.16,y,.965*h+1),(w*.48,d*.7,.11*h),iron)
            b.box((x-w*.16,y,h+2),(w*.49,d*.705,.54),snow)
            for k in range(int(h/6)):
                z = 3+5*k
                b.box((x,y-d*.5-.06,z),(w*.88,.35,1.6),dark)
                b.box((x-w*.5-.06,y,z),(.34,d*.9,1.42),dark)
                if rng.random()<.65:
                    b.box((x+w*.16,y-d*.5-.28,z),(w*rng.uniform(.17,.5),.15,.58),lamp if k%3 else amber)
                for s in (-1,1):
                    b.box((x+w*s*.39,y-d*.5-.7,z),(.87,1.68,5),steel)
            if rng.random()<.28:
                for k in (-1,1):
                    X,Y=x+w*.31,y+d*.21*k
                    t = h+rng.uniform(18,49)
                    b.pipe((X,Y,h*.88),(X,Y,t),3.15,steel,12,1.9)
                    for z in (t-3,t-6,t-16):
                        b.pipe((X,Y,z),(X,Y,z+1.3),2.48,red if z>t-9 else dark,12)
                    b.pipe((X,Y,t),(X,Y,t+.33),1.7,dark)
                    b.box((X-1.92,Y,t),(.7,.7,.56),amber)
                    if k==1:
                        vents.append((X,Y,t))
            else:
                for k in range(3):
                    X,Y = x+w*.29,y+(k-1)*d*.3
                    b.pipe((X,Y,.9*h),(X,Y,h+1.8),2.05,steel,10)
                    b.ring((X,Y,h+1.7),2.18,1.56,.44,snow,12)
    if mode!='road':
        for angle in (0,45,90,180,225,270):
            a = angle*pi/180
            D = Vector((cos(a),sin(a),0))
            Z = Vector((0,0,1))
            if mode=='fire' and angle==270:
                continue
            _bridge(b,D*151+Z*16,D*510+Z*16,9,iron,steel,yellow,snow,lamp)
        # Landed floor apron, concentric basalt collars and buried fuel conduits.
        if mode=='lift':
            for k in range(72):
                a = k*tau/72
                b.ring((0,0,.38),193,153,.86,steel if k%4 else iron,4,a,a+.0865)
                b.ring((0,0,.94),192,191,.3,yellow if k%2 else snow,4,a,a+.0795)
                b.ring((0,0,.95),174,172,.28,dark,4,a,a+.085)
                if k%3==0:
                    for j in (-.005,.005):
                        p = Vector((cos(a+j)*185,sin(a+j)*185,0))
                        b.pipe(p,p+Vector((0,0,6)),.4,iron)
                        b.box(p+Vector((0,0,6)),(.8,.8,1.4),lamp)
        else:
            b.ring((0,0,-.54),167,110,1.,iron,96)
    else:
        _bridge(b,(-300,136,24),(540,136,24),9,iron,steel,yellow,snow,lamp)
    b.finish(col,'District heating • refinery courts and elevated ways')
    return vents


def fleet(col,mode):
    """Sealed heavy-lift VTOLs with opposed turbine ducts and suspended slings."""
    b = Batch()
    iron,steel,paint,dark,yellow,lamp,amber,glass = [material(x) for x in
            'iron steel paint dark yellow lamp amber glass'.split()]
    b.box((0,0,0),(18,4.6,4.5),iron,bevel=1.13)
    b.box((7,0,.17),(6.4,4.8,4.16),paint,bevel=1.22)
    b.box((8.3,0,.53),(4.4,5.,1.94),glass,bevel=.74)
    b.box((-8,0,.54),(10,2.25,2),steel,bevel=.76)
    b.beam((-10,0,1),(-13,0,5),2,.72,yellow)
    b.box((-13,0,5),(2.4,6.8,.6),iron)
    b.box((-12.64,0,5.45),(.6,.6,.38),amber)
    for i in (-1,1):
        b.box((-1,2.32*i,0),(8,.25,2.7),paint,bevel=.12)
        for u in range(6):
            b.box((-4+u*1.24,i*2.5,.15),(.41,.16,1.88),dark)
        b.box((8.5,i*1.8,-1.38),(1.9,.75,.44),lamp)
        for j in (-1,1):
            x,y = 4.8*i,7.1*j
            b.beam((x*.81,0,.34),(x,y,1),2.42,1.16,steel)
            b.ring((x,y,.53),3.22,2.51,1.8,iron,24)
            b.ring((x,y,1.39),3.27,2.61,.51,yellow,24)
            b.ring((x,y,-.38),3.07,2.7,.21,lamp,24)
            b.pipe((x,y,-.42),(x,y,1.32),.88,steel)
            for k in range(6):
                a = k*pi/3
                b.beam((x,y,.47),(x+2.68*cos(a),y+2.68*sin(a),.47),.47,.17,dark)
            b.pipe((x,1.83*j,-1.7),(x*.73,j*1.56,-6),.08,steel,6)
    b.box((0,0,-7.2),(9,3.72,3),yellow,bevel=.3)
    for i in range(-3,4):
        b.box((i*1.3,0,-7.24),(.34,3.89,3.1),iron)
    lead = b.finish(col,'Kite • lift group')
    if mode=='road':
        entries = [((83,112,31),(53,110,32)),((122,169,43),(91,167,45)),((147,189,49),(118,184,52))]
        start,end=1,54
    elif mode=='lift':
        entries = [((-155,-160,123),(-103,-180,136)),((-230,-132,158),(-178,-152,171)),
                   ((122,93,226),(160,92,249)),((167,97,247),(208,100,269))]
        start,end=55,108
    else:
        entries = [((110,-15,198),(184,-61,230)),((121,26,219),(204,-14,259))]
        start,end=155,216
    for k,(p,q) in enumerate(entries):
        ob=lead if k==0 else lead.copy()
        if k:
            col.objects.link(ob)
            ob.animation_data_clear()
        yaw=atan2(q[1]-p[1],q[0]-p[0])
        key(ob,'location',start,p)
        key(ob,'location',end,q)
        key(ob,'rotation_euler',start,(.12,-.045,yaw-.07))
        key(ob,'rotation_euler',end,(-.1,.056,yaw+.05))
        linear(ob)
