"""Surface haulage, transfer siding and winter road for the Meridian approach."""
import math
import random

from foundry import Batch, empty, key, linear, material, point


def palette():
    names = "dark iron steel chrome paint yellow red glass snow rubber lamp amber cyan hot"
    m = {name: material(name) for name in names.split()}
    m["wet"] = material("convoy wet basalt", (.054, .069, .078), .13, .20, grain=.47, scale=3.1)
    m["grit"] = material("convoy cindered slush", (.124, .145, .153), .04, .50, grain=.71, scale=5.5)
    m["pack"] = material("convoy old snow", (.32, .38, .41), .03, .48, grain=.62, scale=4)
    m["cold"] = material("convoy shadow enamel", (.235, .272, .264), .52, .48, grain=.36, scale=3)
    m["mud"] = material("convoy frozen road salt", (.22, .232, .206), .11, .68, grain=.72, scale=7)
    m["boot"] = material("convoy tread", (.034, .041, .045), .04, .58, grain=.65, scale=11)
    m["edge"] = material("convoy abraded casting", (.32, .325, .277), .79, .31, grain=.39, scale=12)
    m["concrete"] = material("convoy pier concrete", (.26, .285, .295), 0, .85, grain=.5, scale=1.8)
    return m


def shell(b, lower, upper, skin, ends=None):
    """Shell between matching CCW rings, with closed ends."""
    ends = ends or skin
    b.face(tuple(reversed(lower)), ends)
    b.face(upper, ends)
    for i in range(len(lower)):
        j = (i+1) % len(lower)
        b.face((lower[i], lower[j], upper[j], upper[i]), skin)


def lathe_y(b, profile, mat, segments):
    for i in range(segments):
        a, c = math.tau*i/segments, math.tau*(i+1)/segments
        for (y, r), (v, s) in zip(profile, profile[1:]):
            b.face(((r*math.sin(a), y, r*math.cos(a)), (r*math.sin(c), y, r*math.cos(c)),
                    (s*math.sin(c), v, s*math.cos(c)), (s*math.sin(a), v, s*math.cos(a))), mat)


def wheel_mesh(col, m, name, radius, width, full):
    b = Batch()
    r, w = radius, width*.5
    lathe_y(b, [(w*y, r*z) for y, z in
                ((-1,.59),(-1.02,.72),(-.98,.85),(-.81,.94),(-.56,.963),
                 (.56,.963),(.81,.94),(.98,.85),(1.02,.72),(1,.59))], m["rubber"], 48 if full else 32)
    count = 30 if full else 21
    for k in range(count):
        for side in (-1, 1):
            a = math.tau*(k+.27*(side>0))/count
            lo, hi = a-.065, a+.041
            # Shouldered chevrons with a central drainage channel.
            def corners(dr, inset):
                pts = []
                for t, y, crown in ((lo+inset,.055,.998),(hi-inset,.055,.998),
                                    (hi+.092-inset,.9,.955),(lo+.092+inset,.9,.955)):
                    pts.append((r*(crown+dr)*math.sin(t), side*y*w, r*(crown+dr)*math.cos(t)))
                return pts if side > 0 else list(reversed(pts))
            shell(b, corners(-.065, 0), corners(0, .006), m["boot"])
    for side in (-1, 1):
        if full:
            # A raised bead seats against the steel rim; the shoulder has two narrow mould lines.
            for ra in (.653,.811,.835):
                p=[(side*w*v,r*(ra+u)) for v,u in
                   ((1.003,-.008),(1.023,-.002),(1.024,.004),(1.003,.009))]
                lathe_y(b,p if side<0 else list(reversed(p)),m["boot"],48)
        def disk(st, en, rad, mat, n=28, r2=None):
            b.pipe((0, side*w*st, 0),(0, side*w*en, 0),r*rad, m[mat],n,
                   r2=r*r2 if r2 is not None else None)
        disk(.70,.99,.625,"dark")
        disk(.98,1.08,.61,"edge",32,.55)
        disk(1.08,1.105,.505,"iron")
        disk(1.10,1.165,.30,"steel",24,.276)
        disk(1.165,1.20,.23,"cold",12)
        for k in range(10 if full else 6):
            a = math.tau*k/(10 if full else 6)
            x,z = .41*r*math.sin(a),.41*r*math.cos(a)
            b.pipe((x,side*w*1.10,z),(x,side*w*1.155,z),.045*r,m["edge"],6)
        b.box((.11*r,side*w*1.211,0),(.13*r,.018,.045*r),m["yellow"])
    return b.finish(col, name)


def moving(col, name, start, end):
    obj = empty(col, name)
    key(obj, "location", 1, start)
    key(obj, "location", 54, end)
    linear(obj, "location")
    return obj


def axles(col, parent, mesh, xs, track, radius, travel, name):
    for i, x in enumerate(xs):
        for side in (-1,1):
            obj = mesh.copy()
            obj.name = f"{name} / axle {i+1} {'L' if side < 0 else 'R'}"
            col.objects.link(obj)
            obj.parent = parent
            obj.location = (x,track*side,radius-.032)
            phase = i*.73 + side*.32
            key(obj,"rotation_euler",1,(0,phase,0))
            key(obj,"rotation_euler",54,(0,phase+travel/radius,0))
            linear(obj, "rotation_euler")


def cab(b, m, x, z, sx=1, sy=1, sz=1):
    # Raked front and rear glazing in a structural steel frame.
    def pos(p):
        return (x+p[0]*sx, p[1]*sy, z+p[2]*sz)
    outline = ((-1.25,0),(1.33,0),(1.3,.85),(.91,1.92),(-.85,1.94),(-1.25,1.33))
    near = [pos((u,-1.52,h)) for u,h in outline]
    far = [pos((u,1.52,h)) for u,h in outline]
    shell(b, far, near, m["cold"],m["paint"])
    for s in (-1,1):
        for poly in (((-1.115,1.25),(-.78,1.78),(-.18,1.78),(-.18,.88),(-1.115,.88)),
                     ((-.065,.88),(-.065,1.78),(.83,1.78),(1.13,.91))):
            pts = [pos((u,1.533*s,h)) for u,h in poly]
            if s < 0:
                pts.reverse()
            b.face(pts,m["glass"])
            for a,c in zip(pts,pts[1:]+pts[:1]):
                b.beam(a,c,.035,.04,m["rubber"])
        b.box(pos((-.72,1.57*s,.58)),(.26*sx,.052,.06),m["dark"],bevel=.012)
        b.beam(pos((.93,1.50*s,1.45)),pos((.99,1.94*s,1.36)),.045,.06,m["iron"])
        b.box(pos((.99,1.94*s,1.28)),(.14,.12,.26),m["rubber"],bevel=.025)
    for ya,yb in ((-1.36,-.055),(.055,1.36)):
        quad = [pos(p) for p in ((1.294,ya,.94),(1.294,yb,.94),(.961,yb,1.81),(.961,ya,1.81))]
        b.face(quad,m["glass"])
        b.beam(pos((1.285,ya+.15,1.01)),pos((1.15,yb-.15,1.29)),.025,.028,m["dark"])
    # Oblique rear quarter can see through the top rail to the rear glazing.
    b.face([pos(p) for p in ((-1.235,1.16,1.40),(-1.235,-1.16,1.40),
                              (-.933,-1.16,1.84),(-.933,1.16,1.84))],m["glass"])
    b.box(pos((.01,0,1.968)),(1.98*sx,3.23*sy,.15*sz),m["paint"],bevel=.065*min(sx,sz))
    b.box(pos((-.08,.09,2.05)),(1.56*sx,2.75*sy,.044*sz),m["snow"],bevel=.019*sz)
    for s in (-1,1):
        b.box(pos((.76,1.22*s,2.09)),(.25,.30,.14),m["dark"],bevel=.028)
        b.box(pos((.90,1.22*s,2.09)),(.024,.22,.075),m["hot"])
    b.pipe(pos((-.61,1.1,2.01)),pos((-.65,1.1,2.75)),.018,m["iron"],7,r2=.006)


def crown_payload(b, m):
    # Real curved sandwich with a ribbed intrados, two wear rails and an open joint at each end.
    def arc(t, y, radius):
        return (-1.12+radius*math.sin(t),y,-4.77+radius*math.cos(t))
    def band(a, c, y1, y2, ri, ro, mat, n):
        for j in range(n):
            t, u = a+(c-a)*j/n, a+(c-a)*(j+1)/n
            p = [arc(v,y,r) for v,y,r in ((t,y1,ri),(t,y2,ri),(u,y2,ri),(u,y1,ri),
                                            (t,y1,ro),(t,y2,ro),(u,y2,ro),(u,y1,ro))]
            for ids in ((0,1,2,3),(7,6,5,4),(0,3,7,4),(2,1,5,6)):
                b.face([p[i] for i in ids],mat)
            if j==0:
                b.face([p[i] for i in (1,0,4,5)],mat)
            if j==n-1:
                b.face([p[i] for i in (3,2,6,7)],mat)
    band(-.475,.475,-1.37,1.37,9.60,10.96,m["iron"],28)
    for s in (-1,1):
        for r in (9.67,10.75):
            band(-.471,.471,min(s*1.36,s*1.52),max(s*1.36,s*1.52),r,r+.13,m["edge"],26)
    for j in range(9):
        a, c = -.468+.104*j, -.370+.104*j
        band(a,c,-1.53,1.53,10.97,11.40,m["paint"],4)
        # Each face is captured by two replaceable graphite and bronze shear keys.
        for s in (-1,1):
            y1,y2 = sorted((s*1.38,s*1.53))
            band(a+.005,c-.005,y1,y2,10.11,10.65,m["cold"],3)
            panel = ((a+.010,10.02),(c-.014,10.02),(c-.003,10.16),(c-.003,10.64),
                     (c-.015,10.82),(a+.018,10.82),(a+.004,10.68),(a+.004,10.15))
            if s > 0:
                panel = tuple(reversed(panel))
            shell(b,[arc(v,s*1.507,r) for v,r in panel],
                  [arc(v,s*1.597,r) for v,r in panel],m["paint"])
            y1,y2 = sorted((s*1.597,s*1.63))
            for r in (10.06,10.66):
                band(a+.014,c-.017,y1,y2,r,r+.072,m["yellow"],3)
            for v in (a+.019,c-.019):
                b.pipe(arc(v,s*1.594,10.34),arc(v,s*1.635,10.34),.067,m["steel"],8)
            y1,y2 = sorted((s*.89,s*1.04))
            band(a+.001,c-.001,y1,y2,11.396,11.49,m["yellow"],4)
        # Snow wedges into the lee of the raised longitudinal runner, with exposed scoured ends.
        last=None
        for n in range(7):
            t=a+.002+(c-a-.014)*n/6
            yr=-.40+.23*math.sin(39*t+.71*j)+.17*math.sin(121*t)
            edge=.81+.039*math.sin(53*t)
            thick=.016+.034*math.sin(math.pi*n/6)
            section=[arc(t,yr,11.402),arc(t,yr+.23,11.402+.54*thick),
                     arc(t,edge-.14,11.402+thick),arc(t,edge,11.402)]
            if last:
                for k in range(3):
                    b.face((last[k],section[k],section[k+1],last[k+1]),m["snow"])
            last=section
        band(a+.007,a+.025,-1.37,1.37,9.51,9.61,m["dark"],2)
    for t in (-.475,.475):
        sign = 1 if t>0 else -1
        for y in (-.91,-.39,.39,.91):
            for r in (9.96,10.53):
                a=arc(t,y,r)
                b.pipe(a,(a[0]+sign*.055*math.cos(t),y,a[2]-sign*.055*math.sin(t)),
                       .12,m["edge"],12)
                b.pipe((a[0]+sign*.053*math.cos(t),y,a[2]-sign*.053*math.sin(t)),
                       (a[0]+sign*.058*math.cos(t),y,a[2]-sign*.058*math.sin(t)),.073,m["dark"],12)
    # Four bored padeyes remain accessible for the tower crane.
    for t in (-.317,.282):
        for s in (-1,1):
            x,y,z=arc(t,s*1.17,11.46)
            b.box((x,y,z),(.71,.36,.14),m["iron"],rot=(0,t,0),bevel=.043)
            for j in range(16):
                v=math.tau*j/16
                w=math.tau*(j+1)/16
                p=[(x+r*math.sin(a),y+d,z+.196+r*math.cos(a))
                   for d in (-.09,.09) for r,a in ((.241,v),(.241,w),(.117,w),(.117,v))]
                for ids in ((3,2,1,0),(4,5,6,7),(1,5,4,0),(7,6,2,3)):
                    b.face([p[k] for k in ids],m["edge"])
    # Three shipping saddles carry load straight through the main frame.
    for t in (-.365,0,.33):
        x,_,h=arc(t,0,9.58)
        b.box((x,0,2.92),(.94,3.72,.21),m["steel"],bevel=.065)
        for s in (-1,1):
            b.beam((x-.30,1.52*s,3.00),(x,1.15*s,h-.10),.27,.32,m["iron"])
            b.beam((x+.30,1.52*s,3.00),(x,1.15*s,h-.10),.25,.32,m["iron"])
            b.box((x,1.12*s,h-.105),(.68,.62,.24),m["rubber"],rot=(0,t,0),bevel=.05)
            b.beam((x-.35,1.72*s,3.03),arc(t,1.55*s,10.12),.105,.115,m["yellow"])
            b.pipe(arc(t,1.50*s,10.12),arc(t,1.65*s,10.12),.145,m["edge"],12)


def hero(col, m):
    root = moving(col,"01 / Crown sector transporter",(-12,0,0),(12,0,0))
    rng=random.Random(903)
    xs = (-5.42,-2.91,-.40,2.11,4.62)
    wheel = wheel_mesh(col,m,"Caster tooling / transporter",1.145,1.01,True)
    axles(col, root, wheel, xs, 2.02, 1.145, 24, "Driven bogie")
    col.objects.unlink(wheel)
    b = Batch()
    for s in (-1,1):
        b.box((-.08,1.09*s,1.68),(13.25,.39,1.18),m["iron"],bevel=.12)
        b.box((-.1,1.33*s,2.03),(13.36,.12,.15),m["steel"],bevel=.045)
    for i,x in enumerate(xs):
        b.pipe((x,-1.89,1.13),(x,1.89,1.13),.235,m["iron"],16)
        b.box((x,0,1.19),(.78,1.01,.65),m["dark"],bevel=.2)
        for s in (-1,1):
            b.beam((x-.66,s*1.24,1.84),(x,s*1.83,1.14),.21,.29,m["steel"])
            b.pipe((x+.38,s*1.29,1.82),(x+.12,s*1.78,1.31),.135,m["chrome"],12)
            b.pipe((x+.46,s*1.23,1.98),(x+.29,s*1.50,1.61),.20,m["yellow"],12)
            b.box((x,s*2.02,2.39),(2.28,1.34,.15),m["cold"],bevel=.062)
            b.box((x+.12,s*2.35,2.468),(1.50,.45,.042),m["pack"],bevel=.015)
            b.box((x-1.11,s*2.02,1.83),(.089,1.0,.99),m["rubber"],rot=(0,-.16,0),bevel=.039)
            # Slush collects on the cut edge of the flap and in the lee of the wheel guard.
            for _ in range(10):
                h=rng.uniform(1.38,1.99)
                u=x-1.15-.16*(h-1.83)
                y=s*(2.02+rng.uniform(-.45,.45))
                b.ball((u,y,h),(rng.uniform(.032,.068),rng.uniform(.052,.13),
                                 rng.uniform(.040,.12)),m[rng.choice(("mud","mud","grit","pack"))],7)
            for _ in range(3):
                u=x+rng.uniform(-.98,-.63)
                y=s*(2.02+rng.uniform(.25,.50))
                b.pipe((u,y,2.34),(u-.032,y,2.34-rng.uniform(.11,.25)),
                       rng.uniform(.024,.049),m["pack"],7,r2=0)
            b.box((x,s*2.69,2.40),(.28,.035,.054),m["amber"])
            if i<4:
                for dx in (-.39,.39):
                    b.beam((x+1.22+dx,s*1.64,1.99),(x+1.22,s*1.82,1.09),.15,.18,m["iron"])
    b.box((-.19,0,2.54),(13.62,4.02,.48),m["cold"],bevel=.17)
    b.box((-.45,0,2.80),(12.91,3.74,.12),m["dark"],bevel=.044)
    for s in (-1,1):
        for j in range(14):
            x=-6.39+.923*j
            b.box((x,s*2.022,2.59),(.84,.12,.25),m["paint" if j%4 else "yellow"],bevel=.041)
            b.pipe((x-.29,s*2.081,2.62),(x-.29,s*2.105,2.62),.039,m["steel"],6)
        b.box((5.23,s*1.62,2.90),(2.34,.48,.14),m["steel"],bevel=.046)
        for j in range(3):
            b.box((6.47, s*(1.53+.135*j), 2.58-.25*j),(.75,.23,.084),m["edge"])
        b.pipe((5.07,s*1.82,3.06),(5.07,s*1.82,3.70),.045,m["yellow"])
        b.pipe((5.07,s*1.82,3.70),(5.71,s*1.82,3.70),.045,m["yellow"])
        for j in range(4):
            b.box((-6.56,s*(.47+.27*j),2.12),(.30,.23,.18),m["iron"],bevel=.043)
            b.box((-6.72,s*(.47+.27*j),2.12),(.025,.148,.081),m["amber" if j==3 else "red"])
    cab(b,m,5.57,2.86,sx=1.02,sy=1.08,sz=1.02)
    b.box((6.65,0,1.90),(.58,3.83,.56),m["iron"],bevel=.15)
    for s in (-1,1):
        b.box((6.969,s*1.30,1.99),(.048,.58,.13),m["hot"],bevel=.017)
        b.pipe((-6.89,s*1.35,2.58),(-6.89,s*1.35,3.13),.042,m["steel"])
        b.pipe((-6.89,s*1.35,3.13),(-6.89,s*.36,3.13),.042,m["yellow"])
    # Rear cooler and exposed towing pin give the opening view a functional back face.
    b.box((-6.67,0,1.69),(.53,2.46,.81),m["dark"],bevel=.14)
    for j in range(8):
        b.box((-6.954,0,1.37+j*.084),(.07,1.67,.044),m["steel"],rot=(0,-.27,0))
    b.box((-6.78,0,1.07),(.73,.57,.32),m["iron"],bevel=.08)
    b.pipe((-6.96,-.32,1.09),(-6.96,.32,1.09),.095,m["edge"],12)
    # Rear pendant, umbilicals and a sheltered lamp share the tail service platform.
    b.box((-6.55,-1.55,2.91),(.51,.49,.39),m["cold"],bevel=.065)
    b.box((-6.62,-1.55,3.109),(.26,.35,.047),m["rubber"],bevel=.021)
    for y,mat in ((-1.65,"yellow"),(-1.48,"red")):
        b.pipe((-6.62,y,3.13),(-6.62,y,3.19),.049,m[mat],10)
    for i in range(3):
        y=.89+.14*i
        nodes=[(-6.95,y,2.52),(-7.03,y,2.32),(-7.045,y+.042,1.99+.039*i),
               (-6.91,y+.18,1.84+.038*i),(-6.65,y+.29,1.86+.035*i),(-6.42,y+.31,2.08)]
        for a,c in zip(nodes,nodes[1:]):
            b.pipe(a,c,.044,m["rubber"],9)
        b.pipe((-6.95,y,2.45),(-6.95,y,2.56),.072,m["edge"],8)
    b.box((-6.53,-1.86,2.81),(.35,.27,.16),m["iron"],bevel=.044)
    b.box((-6.59,-1.989,2.78),(.19,.03,.059),m["hot"])
    crown_payload(b,m)
    body=b.finish(col,"Transporter / carrier, saddles and ceramic load",root)
    for f,z,roll,pitch in ((1,0,0,.0004),(11,.009,-.0008,-.0011),(22,-.008,.0005,.0008),
                           (33,.013,-.0006,-.0013),(42,-.004,.0004,.0009),(54,.004,0,0)):
        key(body,"location",f,(0,0,z))
        key(body,"rotation_euler",f,(roll,pitch,0))
    point(col,"Transporter / near step lamp",(5.22,-1.94,3.1),(1,.63,.32),48,.17,parent=body)
    point(col,"Transporter / tail service lamp",(-6.59,-2.06,2.74),(1,.55,.23),29,.105,parent=body)
    return root

def support_truck(col, m, name, start, end, tank):
    length = 10.7 if tank else 6.8
    radius, track = (.81,1.5) if tank else (.68,1.16)
    root = moving(col, name, start, end)
    xs = (-4.04,-2.16,1.61,3.50) if tank else (-2.11,-.53,2.14)
    wheel = wheel_mesh(col,m,name+" wheel tool",radius,radius*.84,False)
    axles(col,root,wheel,xs,track,radius,end[0]-start[0],name+" wheel")
    col.objects.unlink(wheel)
    b = Batch()
    top = radius*2+.25
    b.box((0,0,radius+.17),(length-.28,track*1.53,.76*radius),m["iron"],bevel=.15)
    b.box((0,0,top-.12),(length,track*2+.49,.3),m["cold"],bevel=.12)
    for x in xs:
        b.pipe((x,-track,radius),(x,track,radius),.16,m["iron"],12)
        for s in (-1,1):
            b.box((x,s*track,radius*2+.06),(radius*1.98,radius*1.12,.095),m["iron"],bevel=.04)
            b.box((x-.96*radius,s*track,radius*1.43),(.078,radius*.82,radius*.99),
                  m["rubber"],rot=(0,-.13,0))
    if tank:
        cab(b,m,3.94,top+.05,sx=.91,sy=.94,sz=.89)
        for x in (-3.58,1.35):
            b.box((x,0,top+.20),(.54,3.05,.37),m["steel"],bevel=.08)
        for y,z,r in ((-.68,top+.82,.65),(.68,top+.82,.65),(0,top+1.85,.64)):
            # Ceramic-lined conduits have a recessed socket visible looking up the convoy.
            b.pipe((-4.70,y,z),(2.03,y,z),r,m["cold"],24)
            for x in (-4.74,-3.52,-1.73,.08,1.78):
                b.pipe((x,y,z),(x+.11,y,z),r*1.075,m["edge" if x < -4 else "iron"],24)
            b.pipe((-4.75,y,z),(-4.77,y,z),r*.84,m["dark"],24)
            b.pipe((-4.771,y,z),(-4.78,y,z),r*.54,m["iron"],18)
        for x in (-3.53,.37):
            for s in (-1,1):
                b.beam((x,s*1.49,top+.18),(x,s*.41,top+2.41),.125,.16,m["yellow"])
    else:
        cab(b,m,1.94,top+.04,sx=.83,sy=.76,sz=.74)
        b.box((-1.17,0,top+.67),(3.72,2.44,1.32),m["paint"],bevel=.22)
        for s in (-1,1):
            b.box((-1.28,1.23*s,top+.71),(2.91,.048,.86),m["iron"],bevel=.02)
            for j in range(8):
                b.box((-2.51+j*.344,s*1.27,top+.72),(.22,.075,.75),m["cold"],bevel=.026)
            b.pipe((-2.66,s*.96,top+1.45),(-.35,s*.96,top+1.45),.066,m["steel"])
        b.box((-1.22,0,top+1.34),(2.67,1.78,.066),m["pack"],bevel=.028)
        b.pipe((.03,0,top+1.33),(.03,0,top+1.58),.18,m["amber"],12)
    for s in (-1,1):
        b.box((-length*.5,s*track*.81,top-.03),(.09,.26,.1),m["amber"])
        b.box((length*.5,s*track*.81,top-.03),(.09,.32,.13),m["hot"])
    b.finish(col,name+" / equipment",root)


def road(col,m,rng):
    b=Batch()
    # Every lane has a depressed, polished wheelway and rolls of lifted slush beside it.
    rows = [(-25,.076,"pack"),(-18,.045,"snow"),(-13,.041,"grit"),(-11,.014,"wet"),
            (-9.9,.075,"grit"),(-9.16,.25,"pack"),(-8.49,.47,"snow"),
            (-7.83,.22,"pack"),(-7.05,.045,"grit"),(-5.68,.015,"wet")]
    for center,track in ((0,2.02),(10.2,1.48)):
        for s in (-1,1):
            y = center+s*track
            rows.extend([(y-1.00,.050,"grit"),(y-.68,.059,"pack"),(y-.53,.002,"grit"),
                         (y-.37,-.024,"wet"),(y+.36,-.027,"wet"),(y+.54,-.003,"grit"),
                         (y+.69,.053,"pack"),(y+.88,.035,"grit")])
        if center==0:
            rows.extend([(4.72,.028,"wet"),(5.33,.081,"grit"),(6.17,.060,"pack")])
    rows.extend([(14.16,.031,"grit"),(15.2,.063,"pack"),(16.11,.30,"pack"),
                 (16.65,.38,"snow"),(17.5,.13,"pack"),(20.1,.046,"grit"),(24,.056,"grit"),
                 (29,.13,"pack"),(34,.14,"snow"),(39.5,.08,"pack"),(45,.11,"snow")])
    rows.sort()
    old = None
    for n in range(231):
        x=-230+2*n
        pts=[]
        for j,(y,z,mat) in enumerate(rows):
            edge = j==0 or j==len(rows)-1
            wobble = .12*math.sin(x*.115+y*.31)+.053*math.sin(x*.51+y*.81)
            if z>.20:
                wobble *= 2
            h = (.018*math.sin(x*.31+j*.57)+rng.uniform(-.012,.012))*max(.2,min(3,z*9))
            pts.append((x,y+(0 if edge else wobble),z+h))
        if old is not None:
            for j in range(len(rows)-1):
                b.face((old[j],pts[j],pts[j+1],old[j+1]),m[rows[j+1][2]])
        old=pts
    b.finish(col,"Road / cinder highway, plough banks and depressed wheelways")
    b=Batch()
    for _ in range(1150):
        x = rng.uniform(-88,98)
        y0=rng.choice((-14,-9.52,-8.49,-6.72,-3.13,-.85,1.13,3.03,5.48,7.86,12.67,16.67,20.7,29.8))
        y=y0+rng.uniform(-.27,.27)
        bank = y0 in (-8.49,16.67)
        h = (.46 if y0<0 else .39) if bank else (.127 if y0 in (-9.52,29.8) else .045)
        length=rng.uniform(.16,1.58)*(1.5 if bank else 1)
        width=rng.uniform(.055,.31)*(1.5 if bank else 1)
        top=h+rng.uniform(.015,.094 if bank else .052)
        outline=[(x-length*.54,y-width*.08,h-.085),(x-length*.29,y-width*.53,h-.085),
                 (x+length*.31,y-width*.48,h-.085),(x+length*.52,y+width*.01,h-.085),
                 (x+length*.11,y+width*.55,h-.085),(x-length*.35,y+width*.37,h-.085)]
        shell(b,outline,[(x+(a-x)*.72,y+(v-y)*.81,top+rng.uniform(-.014,.014)) for a,v,_ in outline],
              m["snow" if bank else rng.choice(("grit","pack","mud"))])
    b.finish(col,"Road / granular windrows and plough spill")


def tread(b,m,x,y,rng,fresh):
    for s in (-1,1):
        if rng.random() < (.11 if fresh else .54):
            continue
        # The scraped wake is darkest in the groove and pale at its broken-up edge.
        phase = rng.uniform(-.035,.035)
        cx=x+phase
        end=y+s*rng.uniform(.36,.50)
        length = rng.uniform(.074,.136)
        a=[(cx-.066,y+.016*s,-.031),(cx+.016,y+.016*s,-.031),
           (cx+length+.047,end,-.005),(cx+length-.060,end,-.005)]
        if s<0:
            a.reverse()
        shell(b,a,[(u,v,h+rng.uniform(.015,.031)) for u,v,h in a],m["grit" if fresh else "mud"])


def tracks(col,m,rng):
    roadmarks=Batch()
    rear=-12-5.42
    pitch=math.tau*1.145/30
    for i in range(-255,375):
        x=rear+i*pitch
        if i<=0 or x>rear+24:
            for y in (-2.02,2.02):
                tread(roadmarks,m,x,y+(0 if i<0 else .085),rng,i<=0)
        for y in (8.72,11.68):
            tread(roadmarks,m,x*1.14,y,rng,False)
    roadmarks.finish(col,"Road / compressed older lug impressions")
    # Release consecutive short sections in ground space as the rearmost axle passes.
    for i in range(0,math.ceil(24/pitch),3):
        b=Batch()
        for j in range(3):
            if (i+j+.5)*pitch>24:
                break
            for y in (-2.02,2.02):
                tread(b,m,(j+.5)*pitch,y,rng,True)
        obj=b.finish(col,"Road / displaced slush %02d"%i,loc=(rear+i*pitch,0,0))
        f=1+i*pitch*53/24
        key(obj,"scale",f,(.001,1,1))
        key(obj,"scale",min(54,f+3*pitch*53/24),(1,1,1))
        linear(obj,"scale")


def spray(col,m,rng,parent):
    # Independent short bursts leave the rear shoulder, spread and fall out into the rut.
    for x,s in ((-5.42,-1),(-2.91,-1),(2.11,-1),(4.62,-1),(-5.42,1)):
        for i in range(4):
            b=Batch()
            for j in range(13 if x < -5 else 6):
                xx=rng.uniform(-.43,.12)
                yy=rng.uniform(-.16,.23)
                zz=rng.uniform(-.14,.17)
                r=rng.uniform(.014,.049)*(1 if j<4 else .65)
                p=((xx-r*1.6,yy,zz),(xx+r*.65,yy-r,zz-r*.3),
                   (xx+r,yy+r,zz),(xx,yy,zz+r*1.2))
                mat=m[rng.choice(("pack","grit","pack","snow"))]
                for ids in ((0,2,1),(0,1,3),(1,2,3),(2,0,3)):
                    b.face([p[k] for k in ids],mat)
            obj=b.finish(col,"Tyre wake / thrown slush",parent)
            period=12+i
            shift=rng.uniform(0,1)
            for f in range(-period+i*3,55,period):
                for t in (0,.19,.43,.66,.86,1):
                    frame=f+shift+t*(period-.13)
                    z=(.24+.063*i)*4*t*(1-t) + .14*(1-t)
                    key(obj,"location",frame,(x-.55-t*(1.82+.14*i),s*(2.18+.29*t),z))
                    size=.001 if t in (0,1) else (.64+.62*t)
                    key(obj,"scale",frame,(size,size,size))
            linear(obj,"location")
            linear(obj,"scale")

RAIL_Z = 8.85


def siding_offset(x):
    t=max(0,min(1,(87-x)/66))
    return 7.25*t*t*(3-2*t)


def viaduct(col,m):
    datum=empty(col,"Railway / alignment",(0,32,0))
    datum.rotation_euler.z=.032
    b=Batch()
    top=RAIL_Z
    # Footing, tapered concrete shaft, steel cap and expansion bearings.
    def pier(x,y,wide):
        b.box((x,y,.26),(3.06,4.10,.57),m["concrete"],bevel=.16)
        shell(b,[(x-.98,y-1.30,.40),(x+.98,y-1.30,.40),(x+.98,y+1.30,.40),(x-.98,y+1.30,.40)],
              [(x-.65,y-.77,top-3.22),(x+.65,y-.77,top-3.22),(x+.65,y+.77,top-3.22),
               (x-.65,y+.77,top-3.22)],m["concrete"])
        for s in (-1,1):
            b.beam((x,y+s*.42,top-4.02),(x,y+s*wide,top-2.03),.93,.88,m["concrete"])
        b.box((x,y,top-2.18),(1.68,2*wide+.55,.49),m["concrete"],bevel=.12)
        for s in (-1,1):
            b.box((x,y+s*wide,top-1.80),(.95,.65,.31),m["iron"],bevel=.066)
    for x in range(-168,169,24):
        pier(x,0,1.52)
        if siding_offset(x)>4.8:
            pier(x,siding_offset(x),1.35)
    for i in range(-28,28):
        a=i*6
        for branch in (False,True):
            v=siding_offset(a) if branch else 0
            w=siding_offset(a+6) if branch else 0
            if branch and v<.22:
                continue
            skew=.013 if branch else 0
            for s in (-1,1):
                y,z=s*1.50,top-skew
                b.beam((a,v+y,z-.94),(a+5.985,w+y,z-.94),.32,1.43,m["iron"])
                b.beam((a,v+y,z-1.60),(a+5.985,w+y,z-1.60),.54,.17,m["steel"])
            b.beam((a,v,top-.18-skew),(a+5.992,w,top-.18-skew),4.31,.36,m["cold"])
            # The underdeck inspection gallery is on the camera side of the through line.
            if not branch:
                b.beam((a,-2.55,top-.70),(a+6,-2.55,top-.70),.62,.14,m["steel"])
                for x in (a,a+3):
                    b.beam((x,-1.56,top-1.53),(x,-2.80,top-.72),.095,.12,m["iron"])
                    b.pipe((x,-2.82,top-.69),(x,-2.82,top+.22),.041,m["steel"],8)
                for h in (top+.18,top-.18):
                    b.pipe((a,-2.82,h),(a+6,-2.82,h),.036,m["steel"],8)
            for j in range(7):
                x=a+(j+.5)*6/7
                dy=siding_offset(x) if branch else 0
                if branch and dy<1.85:
                    continue
                b.box((x,dy,top+.089-skew),(.24,2.74,.16),m["concrete"])
            for s in (-1,1):
                y=s*.92
                for h,ww,d,mat in ((.20,.17,.085,"dark"),(.265,.077,.094,"iron"),(.33,.14,.079,"edge")):
                    b.beam((a,v+y,top+h-skew),(a+6,w+y,top+h-skew),ww,d,m[mat])
    # A compact messenger and contact wire hang from the through-line masts.
    for x in range(-168,168,24):
        y=2.51
        b.box((x,y,top+.24),(.49,.51,.52),m["iron"],bevel=.055)
        b.beam((x,y,top+.44),(x,y,14.49),.18,.19,m["steel"])
        b.beam((x,y,14.42),(x,-.22,14.42),.15,.12,m["steel"])
        b.beam((x,y,13.21),(x,.29,14.39),.091,.10,m["iron"])
        for j in range(4):
            a=x+6*j
            za=14.33-.37*math.sin(math.pi*j/4)
            zb=14.33-.37*math.sin(math.pi*(j+1)/4)
            b.pipe((a,0,za),(a+6,0,zb),.029,m["iron"],6)
            b.pipe((a,0,13.83),(a+6,0,13.83),.026,m["steel"],6)
            b.pipe((a,0,13.83),(a,0,za),.014,m["iron"],6)
    b.finish(col,"Railway / winter viaduct, passing loop and electrification",datum)
    return datum


def rail_traffic(col,m,datum):
    train=empty(col,"Siding / inbound electric freight",parent=datum)
    for f,x in ((1,9),(54,-13)):
        key(train,"location",f,(x,0,RAIL_Z+.37))
    linear(train,"location")
    b=Batch()
    for k in range(4):
        x=8.42*k
        b.box((x,0,1.09),(7.94,2.80,.49),m["iron"],bevel=.18)
        for n in (-1,1):
            v=x+2.64*n
            b.box((v,0,.59),(2.09,1.89,.39),m["dark"],bevel=.13)
            for u in (-.59,.59):
                for side in (-1,1):
                    y=.92*side
                    b.pipe((v+u,y-.086,.417),(v+u,y+.086,.417),.418,m["steel"],16)
            b.box((v,-1.08,.73),(1.82,.20,.29),m["cold"],bevel=.071)
        if k:
            b.pipe((x-4.57,0,.88),(x-3.89,0,.88),.17,m["steel"],10)
        if k==0:
            driving_end=Batch()
            cab(driving_end,m,0,0,sx=.91,sy=.86,sz=.84)
            driving_end.finish(col,"Railway / driving compartment",train,
                               loc=(x-2.59,0,1.35),rot=(0,0,math.pi))
            b.box((x+1.01,0,2.06),(5.19,2.59,1.58),m["cold"],bevel=.23)
            for s in (-1,1):
                for j in range(13):
                    b.box((x-.98+j*.33,1.30*s,2.21),(.16,.11,.88),m["dark"],bevel=.047)
                b.box((x+1.02,1.32*s,1.57),(4.93,.063,.15),m["yellow"])
            for s in (-1,1):
                b.beam((x+.06,.41*s,2.91),(x+1.45,.41*s,3.70),.074,.080,m["steel"])
                b.beam((x+1.45,.41*s,3.70),(x+.38,.41*s,13.83-RAIL_Z-.37),.07,.073,m["steel"])
            b.box((x+.38,0,13.83-RAIL_Z-.389),(.12,1.35,.054),m["dark"])
        elif k in (1,3):
            for s in (-1,1):
                b.box((x,1.28*s,1.49),(7.47,.15,.27),m["yellow"],bevel=.064)
            b.box((x,0,2.45),(6.91,2.49,1.95),m["cold" if k==1 else "iron"],bevel=.22)
            for j in range(6):
                v=x-3.11+1.24*j
                for s in (-1,1):
                    b.beam((v-.25,1.22*s,1.61),(v+.01,1.31*s,3.18),.13,.13,m["steel"])
                b.box((v,0,3.33),(.15,2.42,.15),m["steel"])
            b.box((x+.06,0,3.441),(6.17,2.05,.068),m["snow"],bevel=.032)
        else:
            for v in (-2.11,.04,2.20):
                b.box((x+v,0,1.77),(1.94,2.42,.87),m["steel"],bevel=.13)
                b.pipe((x+v,0,2.20),(x+v,0,2.56),.78,m["cold"],20,r2=.67)
    b.finish(col,"Railway / collector locomotive and three coupled wagons",train)


def crane(col,m):
    b=Batch()
    x0=34.7
    # Raked, paired portal frames put the trolley above the train's loading gauge.
    for side in (-1,1):
        y=31.4+side*10.6
        for s in (-1,1):
            x=x0+s*3.5
            b.box((x,y,.42),(2.17,1.69,.83),m["concrete"],bevel=.16)
            b.box((x,y,.94),(1.35,1.29,.31),m["iron"],bevel=.09)
            b.beam((x,y,1.04),(x0+s*1.12,y-side*.73,17.95),.66,.74,m["cold"])
            b.beam((x0+s*2.94,y,4.15),(x0-s*1.65,y-side*.46,13.64),.22,.25,m["steel"])
        b.box((x0,y-side*.70,17.48),(3.70,1.38,.75),m["iron"],bevel=.14)
    for s in (-1,1):
        x=x0+s*1.21
        b.beam((x,18.22,17.86),(x,44.14,17.86),.51,.53,m["iron"])
        b.beam((x,18.22,19.35),(x,44.14,19.35),.41,.43,m["cold"])
        for j in range(12):
            a=18.32+j*2.13
            b.beam((x,a,17.98),(x,a+1.04,19.25),.17,.19,m["steel"])
            b.beam((x,a+1.04,19.25),(x,a+2.12,17.98),.17,.19,m["steel"])
        b.box((x,31.2,19.584),(.34,25.39,.062),m["pack"])
    for y in (18.4,21.3,26.4,31.5,36.6,41.7,44):
        b.beam((x0-1.2,y,19.16),(x0+1.2,y,19.16),.21,.22,m["iron"])
    for j in range(41):
        z=1.10+j*.37
        x=x0-3.5+(z-1)*2.38/16.9
        y=20.8+(z-1)*.73/16.9-.52
        b.pipe((x-.26,y,z),(x+.26,y,z),.035,m["edge"],8)
    for s in (-1,1):
        b.pipe((x0-3.5+.29*s,20.25,1),(x0-1.25+.29*s,20.90,16.42),.050,m["iron"],8)
    b.finish(col,"Quayside / transfer portal and access ladder")
    # The reeved block stays in an empty service bay beside the active rail.
    trolley=empty(col,"Quayside / trolley")
    key(trolley,"location",1,(x0,21.7,0))
    key(trolley,"location",54,(x0,23.1,0))
    linear(trolley,"location")
    b=Batch()
    b.box((0,0,18.47),(2.82,3.49,1.08),m["yellow"],bevel=.19)
    b.box((0,0,19.21),(2.33,2.87,.52),m["cold"],bevel=.14)
    b.pipe((-.89,0,18.0),(.89,0,18.0),.49,m["iron"],16)
    for s in (-1,1):
        for v in (-.19,.19):
            b.pipe((.68*s,v,18.06),(.53*s,v,6.83),.043,m["steel"],8)
        b.pipe((.52*s,-.28,6.79),(.52*s,.28,6.79),.33,m["iron"],12)
    b.box((0,0,6.52),(1.55,.58,.46),m["yellow"],bevel=.10)
    b.beam((0,0,6.40),(.18,0,5.86),.15,.15,m["iron"])
    b.beam((.18,0,5.86),(-.14,0,5.65),.15,.15,m["iron"])
    b.beam((-.14,0,5.65),(-.35,0,5.98),.12,.15,m["iron"])
    b.box((1.86,-.16,17.86),(1.49,1.91,1.76),m["cold"],bevel=.16)
    b.box((1.88,-1.13,18.11),(1.20,.05,.73),m["glass"],bevel=.02)
    b.box((1.87,-1.16,17.52),(.50,.08,.13),m["hot"])
    b.finish(col,"Quayside / reeved block and crane cab",trolley)

def yard(col,m,rng):
    b=Batch()
    # A transfer shelter, maintenance racks and stacked sleepers sit clear of the running line.
    for x,y in ((-11,22),(41,25),(62,19),(-42,29),(13,41)):
        for level in range(4):
            for n in range(5):
                xx=x+n*.46+(.043 if level%2 else 0)
                zz=.22+level*.34
                b.box((xx,y,zz),(.38,2.91,.30),m["concrete"],bevel=.056)
                if level==3:
                    b.box((xx,y+.046,zz+.156),(.31,2.67,.040),m["pack"],bevel=.015)
            for side in (-1,1):
                b.box((x+.91,y+side*.94,.40+level*.34),(2.24,.15,.065),m["mud"])
    for x,y in ((-32,21.8),(47,21.3),(55,24.0)):
        b.box((x,y,.27),(6.65,3.69,.48),m["concrete"],bevel=.09)
        b.box((x,y,1.72),(6.28,3.29,2.45),m["cold"],bevel=.14)
        for s in (-1,1):
            for j in range(9):
                b.box((x-2.65+j*.67,y+1.66*s,1.75),(.13,.16,2.15),m["steel"])
        b.box((x,y,3.05),(6.91,3.88,.19),m["iron"],bevel=.075)
        b.box((x-.07,y+.12,3.18),(6.65,3.65,.11),m["snow"],bevel=.045)
        b.box((x-1.53,y-1.75,1.58),(1.27,.11,2.10),m["iron"],bevel=.05)
        b.box((x-1.53,y-1.82,1.93),(.89,.039,.55),m["glass"])
        b.box((x-1.53,y-1.85,2.84),(.81,.19,.095),m["hot"])
        for j in range(3):
            b.box((x-1.52,y-1.90-j*.28,.37-j*.105),(1.71,.35,.19),m["edge"])
    for x in (-48,-.5,18.2,52,81):
        y=18.5
        b.box((x,y,.32),(.95,.95,.61),m["concrete"],bevel=.10)
        b.pipe((x,y,.59),(x,y,6.0),.12,m["steel"],10,r2=.082)
        b.pipe((x,y,5.91),(x,y-.98,6.07),.082,m["steel"],8)
        b.box((x,y-1.05,6.08),(.54,.59,.19),m["iron"],bevel=.059)
        b.box((x,y-1.05,5.971),(.41,.49,.037),m["hot"])
    for x in range(-96,102,9):
        y=-8.02+rng.uniform(-.17,.17)
        tilt=rng.uniform(-.12,.12)
        b.box((x,y,.68),(.108,.115,1.12),m["cold"],rot=(0,tilt,0),bevel=.021)
        b.box((x+tilt*.45,y,1.12),(.125,.13,.20),m["yellow"],rot=(0,tilt,0),bevel=.023)
        b.box((x+tilt*.52,y,1.20),(.14,.14,.051),m["pack"],rot=(0,tilt,0),bevel=.018)
    # Scarred edge barriers close to the lens exaggerate the displacement of the road.
    for x in (-38,-34,-20,1,25,29,56,60):
        y=-10.41+rng.uniform(-.34,.34)
        bottom=[(x-1.86,y-.37,.03),(x+1.86,y-.37,.03),(x+1.86,y+.37,.03),(x-1.86,y+.37,.03)]
        top=[(x-1.81,y-.15,.71),(x+1.81,y-.15,.71),(x+1.81,y+.15,.71),(x-1.81,y+.15,.71)]
        shell(b,bottom,top,m["concrete"])
        b.box((x-.075,y+.013,.727),(3.36,.267,.077),m["pack"],bevel=.026)
        for u in (-1.43,1.43):
            b.box((x+u,y-.218,.57),(.14,.038,.15),m["yellow"],rot=(-.30,0,0))
    for x in (-6.2,-4.0,1.6,3.8):
        b.box((x,20.01,.53),(.47,.47,.98),m["concrete"],bevel=.09)
        b.pipe((x,20.0,.98),(x,20.0,1.27),.11,m["yellow"],10)
    for x,y,sign in ((-5.4,21.2,1),(-3.7,21.71,-1),(43.3,20.2,1)):
        person(b,m,x,y,sign)
    b.finish(col,"Yard / transfer shelter, traffic furniture and maintenance crew")
    point(col,"Yard / shelter lamp",(46,19.33,2.69),(1,.61,.36),64,.21)


def person(b,m,x,y,s):
    floor=.08
    for n in (-1,1):
        foot=(x+.10*n,y+.088*n,floor+.14)
        b.box(foot,(.31,.15,.17),m["rubber"],bevel=.044)
        knee=(x+.071*n,y+.067*n,floor+.51)
        b.pipe(foot,knee,.078,m["dark"],8,r2=.09)
        b.pipe(knee,(x+.050*n,y+.077*n,floor+.95),.091,m["iron"],8,r2=.12)
    b.ball((x,y,floor+1.13),(.201,.172,.34),m["cold"],10)
    b.box((x,y,floor+1.29),(.357,.30,.056),m["yellow"],bevel=.022)
    for n in (-1,1):
        b.pipe((x+.17*n,y,floor+1.34),(x+.25*n,y-.04,floor+1.09),.08,m["cold"],8)
        b.pipe((x+.25*n,y-.04,floor+1.09),(x+.28*n,y-.14,floor+1.01+.10*(n==s)),
               .068,m["cold"],8,r2=.049)
    b.ball((x,y,floor+1.56),(.134,.118,.16),m["iron"],10)
    b.ball((x,y,floor+1.66),(.155,.141,.094),m["paint"],10)
    b.box((x,y-.116,floor+1.575),(.197,.049,.071),m["glass"],bevel=.02)


def build(col):
    m=palette()
    rng=random.Random(40631)
    road(col,m,rng)
    tracks(col,m,rng)
    carrier=hero(col,m)
    spray(col,m,rng,carrier)
    support_truck(col,m,"02 / Pipe hauler",(5.6,10.2,0),(28.7,10.2,0),True)
    support_truck(col,m,"03 / Road maintenance tender",(-20.1,10.2,0),(3.9,10.2,0),False)
    rail_traffic(col,m,viaduct(col,m))
    crane(col,m)
    yard(col,m,rng)
