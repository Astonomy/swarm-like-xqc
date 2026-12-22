"""Deep feed station. Opposing radial couplers and six accelerating induction rotors."""
from forge import Batch, polar, tau, light, move, turn, copy_mesh
from palette import lit

def gallery():
    b = Batch()
    b.cyl('iron',61,-8,-7,80)
    b.ring('basalt',58,61,17,51,96)
    b.ring('iron',7,61,41,3,96)
    b.ring('iron',12,59,-1.6,2.8,96)
    for i in range(32):
        a = i*tau/32
        b.frame(yaw=a)
        b.box('iron',(56,0,16),(6,3,48))
        b.beam('steel',(55,0,27),(38,0,40),2,3)
        b.box('steel',(54,0,19),(1.2,2.1,24))
        b.box('strip',(53.21,0,18),(.34,.68,15))
        for z in (4,15,27):
            b.truss((52,-5.2,z),(52,5.2,z),3,.34,7)
            b.box('office',(55,-3,z+1.54),(1,2.7,1))
            b.box('lamp',(51,-4,z-.31),(.67,1.28,.34))
        if i%2:
            for y in (-1.7,0,1.7):
                b.pipe('steel' if y else 'brass',[(52,y,0),(52,y,22),(46,y,30),(46,y,42)],.69)
        for y in (-2,2):
            b.pipe('iron',[(12,y,24),(18,y,35),(39,y,35),(50,y,30)],.56)
        b.rod('steel',(15,0,37),(50,0,37),1.3)
        for r in (16,28,43):
            b.box('lamp',(r,0,35.4),(2,.64,.31))
    b.frame()
    for z in (4,15,27):
        b.ring('steel',50,58,z,1.2,96)
        b.ring('brass',49,50,z,.6,96)
        b.ring('iron',48,51,z-2,2,96)
    for r in (13,18,24,39):
        b.ring('steel',r,r+.4,.04,.14,96)
        b.ring('iron',r+.5,r+.81,.05,.16,96)
    b.finish('Bedrock | accelerator hall')

def stator():
    b = Batch()
    b.cyl('iron',7,-7,40,64)
    b.cyl('steel',9,-6,2,64)
    for z in (-1,1,23,25,29,31):
        b.ring('iron',6,10.5,z,1.36)
        b.ring('brass',8,10.97,z-.43,.23)
        b.ring('steel',8,10.8,z+.24,.37)
    for i in range(40):
        a = tau*i/40
        b.frame(yaw=a)
        b.cyl('brass',.38,2,23,10,x=7.31)
        b.box('iron',(9.1,0,26.91),(2.8,1.1,8))
        b.box('steel',(9.9,0,27.4),(1.68,.33,6.7))
        b.box('strip',(10.45,0,25.74),(.41,.76,.21))
        if i%2:
            b.pipe('chrome',[(7,0,21),(11,0,26),(11,0,31),(8,0,34),(8,0,41)],.47)
            b.cyl('brass',.6,27,29,10,x=11)
    b.finish('Deep tap | stator')
    for level in range(6):
        z = 3.7+3.23*level
        f = 119+level*3
        n = 'phase%d'%level
        lit(n,(1,.47,.115) if level%2==0 else (1,.715,.297),
            [(f-2,.035),(f+1,1.4),(f+4,7.2),(f+10,2.4),(149,3.8)])
        b = Batch()
        b.ring('iron',6.86,9.07,0,2.3)
        b.ring(n,6.96,8.36,1.27,.86,80)
        for s in (-1,1):
            b.ring('chrome',8.5,9.46,.93*s,.21,80)
            b.ring('brass',8.6,9.22,.57*s,.18,80)
        for i in range(28):
            a = tau*i/28
            b.frame(yaw=a)
            b.box('iron',(9.18,0,0),(.59,1.87,1.48),.12)
            b.box('steel' if i%4 else 'ochre',(9.58,0,0),(.36,1.51,1.14),.081)
            for y in (-.56,.56):
                for h in (-.41,.41):
                    b.rod('black',(9.69,y,h),(9.84,y,h),.088,6)
            b.box(n,(9.77,0,0),(.14,.69,.22))
            if i%2==0:
                b.box('iron',(9.2,0,1.44),(.41,.53,.96))
        rotor = b.finish('Rotor %02d'%level,(0,0,z),bevel=.019)
        sign = (-1)**level
        turn(rotor,2,[(108,level*.091),(f,level*.091+sign*.11),(f+10,sign*.93),(157,sign*(.93+(147-f)*.15))])
        for a in (-tau*.32,-tau*.18):
            light('Flux',polar(10.85,a,z+1),(1,.35,.089),[(f-1,0),(f+4,5700),(f+10,1480)],1.7)

def dock():
    # Two cylinder rods between the wall and each travelling jaw.
    b = Batch()
    for y in (-2.18,2.18):
        b.rod('chrome',(1.3,y,5.53),(15.4,y,5.53),.86,24)
        b.rod('brass',(3.7,y,5.53),(4.63,y,5.53),1.03,20)
        b.rod('iron',(.45,y,5.53),(3.9,y,5.53),1.45,20)
        b.rod('steel',(.36,y,5.53),(.66,y,5.53),1.51,20)
    b.box('iron',(1.35,0,5.69),(3.16,8,10),.57)
    b.box('ochre',(.49,0,6.31),(1.13,8.3,6),.26)
    b.box('brass',(-.17,0,6.51),(.58,6.7,6),.21)
    for z in (2.1,3.2,7.3,8.4,10.2):
        b.box('steel',(1.31,0,z),(3.14,8.38,.32))
    for s in (-1,1):
        b.box('iron',(1.31,s*4.06,5.41),(2.3,.38,2.64),.11)
        b.box('strip',(1.31,s*4.33,5.41),(1.07,.26,.26))
        b.rod('steel',(1.56,s*4.17,8.7),(1.56,s*4.41,8.7),.79,16)
        b.rod('black',(1.56,s*4.17,8.7),(1.56,s*4.47,8.7),.44,8)
        b.box('iron',(1.51,s*2.8,11),(2,1.84,.87))
        b.box('amber',(1.51,s*2.8,11.59),(.58,.58,.35))
    slider = b.finish('Travelling contact',bevel=.065)
    b = Batch()
    for j in range(6):
        a = -tau/4+(j+.5)*tau/6
        b.frame(yaw=a)
        item = slider if j==0 else copy_mesh(slider,(0,0,0))
        item.rotation_euler.z = a
        move(item,[(104,polar(19.1,a)),(110,polar(17,a)),(119,polar(10.65,a)),(122,polar(10.52,a))])
        b.box('iron',(34,0,1),(36,10.76,2))
        b.box('black',(34,0,4.77),(20,9.6,7.9),.4)
        for y in (-2.18,2.18):
            b.rod('iron',(23,y,5.53),(39,y,5.53),1.83,24)
            b.rod('ochre',(22.68,y,5.53),(24.6,y,5.53),2.06,20)
            b.rod('steel',(22.43,y,5.53),(22.74,y,5.53),1.61,24)
            for x in range(25,41,4):
                b.box('hull',(x,y*1.78,5.91),(3.75,1.92,6.1),.28)
                b.box('black',(x,y*2.23,5.91),(2.72,.15,3.39))
                for z in range(5,8):
                    b.box('steel',(x,y*2.25,z),(2.84,.18,.21))
            b.pipe('steel',[(23.58,y,7.23),(25,y,10.7),(42,y,10.7),(48,y,5)],.42,12)
            b.pipe('brass',[(25,y*1.6,2),(33,y*1.6,9.4),(45,y*1.6,9.4)],.27)
            b.box('lamp',(25.12,y,9.59),(1.34,.64,.4))
        for y in (-3.7,3.7):
            b.box('steel',(17.6,y,.33),(14,.76,.66))
    b.finish('Compression gallery')

def catwalk():
    b = Batch()
    for x in (-1,1):
        b.box('iron',(x*18,-20,3.55),(21,3.7,.76))
        b.box('steel',(x*18,-20,4),(21,3.64,.22))
        b.truss((x*7.5,-21.8,1.9),(x*28.5,-21.8,1.9),1.6,.16,14)
        for y in (-21.76,-18.24):
            b.rail((x*7.5,y,4.16),(x*28.5,y,4.16),1.23,1.65,.061,'ochre')
        b.rail((x*7.5,-21.76,4.16),(x*7.5,-18.24,4.16),1.23,1.65,.061,'ochre')
        for j in (8,13,18,23,28):
            b.box('iron',(x*j,-20,1.88),(.55,2.44,3.77))
            b.box('lamp',(x*j,-21.85,3.37),(1.4,.15,.24))
            b.box('iron',(x*j,-20.83,4.7),(.6,.5,1.4))
        for j in range(3):
            u = x*(9.1+j*.88)
            y = -19.55+.41*j
            b.box('ochre',(u,y,5.35),(.54,.39,.71),.1)
            for side in (-1,1):
                b.beam('black',(u+side*.19,y,4.12),(u+side*.14,y,5.06),.18)
                b.beam('hull',(u+side*.26,y,5.55),(u+side*.36,y+.21,5.12),.17)
            b.cyl('black',.205,5.67,5.95,12,x=u,y=y)
            b.cyl('hull',.23,5.87,6.06,12,.18,u,y)
            b.box('iron',(u,y-.24,5.39),(.41,.22,.56),.06)
    b.finish('Observer platform',bevel=.018)

def build():
    gallery()
    stator()
    dock()
    catwalk()
    for i in range(8):
        a = tau*i/8
        light('Work bay',polar(30,a,26),(.46,.76,1),33500,9,target=polar(8,a,8),kind='AREA')
        light('Cove',polar(46,a,12),(.43,.74,1),9000,3)
    light('Practical',(-8,-20,18),(.84,.91,1),14500,6,target=(1,-12,4),kind='AREA')
    light('Rim',(13,8,28),(1,.66,.31),47500,6,target=(0,0,12),kind='AREA')
