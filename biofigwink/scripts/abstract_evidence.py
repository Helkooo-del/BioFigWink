"""Original schematic figures, with a traceable JATS evidence map.

Run python abstract_evidence.py OUTPUT [--xml DIR] [--fonts DIR] [--width-mm 178].
The optional source folder contains numeric PMCID.xml files. Rendering requires
resvg-py, pymupdf and Arial. No article art is embedded or fetched.
"""
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import argparse
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET

INK='#131B22'
PLUM='#79537C'
VIOLET='#554677'
BLUE='#215EA5'
CYAN='#3C91B6'
ORANGE='#CD5C25'
GREEN='#417640'
TAN='#A9694F'
GOLD='#B67521'
WHITE='#FFFFFF'

class Canvas:
    def __init__(self, name, title, height):
        self.name,self.title,self.h=name,title,height
        self.nodes=[]; self.labels=[]; self.arrows=[]; self.tags=[]
        self.rect(0,0,1000,height,WHITE)
    def label(self,x,y,t,sz=30,b=True,c=INK,anchor='middle',italic=False):
        self.labels.append((x,y,t,sz,b,c,anchor,italic))
    def start(self,id,transform=''):
        self.nodes.append(f'<g id="{id}" transform="{transform or "translate(0 0)"}">')
        self.tags.append(id)
    def end(self):
        self.nodes.append('</g>')
    def path(self,d,fill='none',stroke='none',sw=2):
        self.nodes.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def line(self,x1,y1,x2,y2,c=INK,sw=2):
        self.path(f'M{x1} {y1}L{x2} {y2}','none',c,sw)
    def oval(self,x,y,rx,ry,c,stroke='none',sw=2,rot=0):
        self.nodes.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" transform="rotate({rot} {x} {y})"/>')
    def dot(self,x,y,r,c):
        self.oval(x,y,r,r,c)
    def rect(self,x,y,wd,ht,c):
        self.nodes.append(f'<rect x="{x}" y="{y}" width="{wd}" height="{ht}" fill="{c}"/>')
    def curve(self,pts,c,sw):
        self.path('M'+' L'.join('%.2f %.2f'%(x,y) for x,y in pts),'none',c,sw)
    def arrow(self,id,x,y,ex,ey,c=INK,sw=4):
        self.start(id); self.arrows.append(id)
        a=math.atan2(ey-y,ex-x); u=math.cos(a);v=math.sin(a)
        self.line(x,y,ex-u*8,ey-v*8,c,sw)
        self.path(f'M{ex} {ey}l{-u*17-v*10} {-v*17+u*10}l{v*20} {-u*20}Z',c)
        self.end()
    def svg(self,record=None,width=None):
        attrib = f'width="{width}mm" height="{width*self.h/1000:g}mm"' if width else f'width="1000" height="{self.h}"'
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {self.h}" {attrib} stroke-linejoin="round" stroke-linecap="round">',f"<title>{escape(self.title)}</title>"]
        if record:
            out.append('<metadata>'+escape(json.dumps(record,ensure_ascii=False))+'</metadata>')
        out+=self.nodes
        if record:
            out.append('<g id="labelling" font-family="Arial">')
            for x,y,t,sz,b,c,anchor,i in self.labels:
                out.append(f'<text x="{x}" y="{y}" font-family="Arial" font-size="{sz}" font-weight="{700 if b else 400}" font-style="{"italic" if i else "normal"}" fill="{c}" text-anchor="{anchor}">{escape(t)}</text>')
            out.append('</g>')
        out.append('</svg>')
        return '\n'.join(out)

def shoot(g,x,y,l):
    g.start(l,f'translate({x} {y})')
    g.path("M0 38Q5 7 -7 -9",'none',GREEN,6)
    g.path("M0 12 C-6 -25 -67 -65 -90 -39 C-113 -11 -64 13 0 12Z","#94BC60",GREEN,2.5)
    g.path("M0 12 C7 -38 84 -72 96 -39 C108 -5 37 10 0 12Z","#80AE54",GREEN,2.5)
    g.path("M-78 -31 Q-38 -23 0 12 Q38 -23 78 -34",'none',GREEN,2.5)
    for a in [-1,1]:
        g.path(f'M{a*33} -12l{a*6} -21 M{a*49} -20l{a*14} 11','none',GREEN,1.7)
    g.end()

def root():
    g=Canvas('root','SMB supports salt avoidance in Arabidopsis roots',598)
    g.label(500,46,'SMB and salt avoidance in Arabidopsis',38)
    g.label(266,109,'Wild type',34)
    g.label(736,109,'smb-3 mutant',34)
    for x,wt,id in [(266,True,'wild'),(736,False,'mutant')]:
        g.start(id+'-salt')
        g.path(f'M{x-26} 478 L{x+187} 265 L{x+187} 478Z','#FCE7CF')
        for i in range(1,9):
            for j in range(i):
                if i<7 or j<2:g.dot(x+185-i*22+j*22,279+i*22,2+i*.24,'#E29D61')
        g.label(x+116,456,'Salt',29,True,'#70360B')
        g.end()
        shoot(g,x,205,id+'-shoot')
        g.start(id+'-root',f'translate({x} 235)')
        rootpath='M0 0 C1 56 12 94 -13 133 C-37 171 -111 169 -151 209' if wt else 'M0 0 C-4 63 7 108 0 149 C-3 176 -4 193 -2 225'
        for w,c in [(23,'#926139'),(18,'#F7E0B1'),(4,'#D19D62')]:
            g.path(rootpath,'none',c,w)
        for side in [-1,1]:
            for k in range(8):
                y=25+k*11;dx=side*(20+4*math.sin(k*4))
                g.path(f'M{side*9+2} {y}q{dx*.73} -1 {dx} -11','none','#A47753',1.6)
        g.end()
        g.label(x,533,'Bends away from salt' if wt else 'Little bending',31,True)
    g.label(266,580,'AUX1 higher on low-salt side',27,False)
    g.label(736,580,'Less AUX1 on both sides',27,False)
    return g

def follicle(g,x,active,id):
    g.start(id,f'translate({x} 226)')
    g.path('M-137 0Q-69 -10 0 0T137 0V202Q61 228 0 209T-137 202Z','#FBE1CE')
    g.path('M-137 0Q-69 -10 0 0T137 0V28Q67 37 0 26T-137 28Z','#E99B8A')
    g.path('M-137 0Q-69 -10 0 0T137 0','none','#C27463',3)
    for i in range(13):
        g.oval(i*21-127,18-4*math.cos(i*.45),6,4,'#B45F63',rot=i*23%27)
    for k in range(4):
        for j in range(2):
            z=82+j*23; yy=48+k*44
            for a in (-1,1):
                g.path(f'M{a*z} {yy}q{a*12} 11 {a*17} -3','none','#EDBDA7',3)
    small='M-15 1 C-11 53 -55 41 -33 84 Q-19 109 8 90 C34 66 6 40 16 1'
    big='M-15 1 C-22 34 -44 46 -33 78 Q-24 107 -48 141 C-92 193 0 223 10 171 Q16 145 7 128 Q2 86 20 3'
    g.path(big if active else small,'#CF8DA4','#9F5976',3)
    if active:
        g.path('M0 -105 C-17 -63 21 -30 -6 25 Q-24 57 -18 90 Q-10 119 -40 156 Q-20 180 -12 144 Q-1 124 -7 83 C-14 55 30 21 12 -28 Q1 -62 0 -105Z','#4C362E')
        g.path('M2 -76 Q18 -15 5 12 L-11 50','none','#967458',3)
        g.oval(-23,177,18,15,'#FFEBC2','#A87754',2)
        for a in range(10):
            t=.1+a*.335;g.oval(-25+29*math.cos(t),173-27*math.sin(t),4,6,'#985076',rot=a*22)
    else:
        g.oval(-14,88,15,11,'#FFEBC2','#A87754',2)
        g.path('M0 2Q-8 26 -14 56','none','#FBD3C7',11)
    for u,v,r in [(32,43,13),(44,54,14),(31,62,10)]:
        g.oval(u,v,r,r*.84,'#F8CE87','#C99151',1.7)
    g.end()

def hair():
    g=Canvas('follicle','Trp53 co-deletion restores regrowth after Mcl-1 loss',566)
    g.label(500,49,'Hair regrowth after depilation in mice',38)
    for x,active,tag,detail,change in [(184,True,'control','Control','Regrowth'),(500,False,'loss','Mcl-1 loss','No regrowth'),(816,True,'rescue','Mcl-1 and Trp53 loss','Regrowth restored')]:
        follicle(g,x,active,tag)
        g.label(x,98,detail,28)
        g.label(x,492,change,30,True,INK if active else '#913748')
    g.label(500,544,'Regrowth assessed on day 30',27,False)
    return g

def grid():
    g=Canvas('gelmap','GelMap corrects local expansion distortions',574)
    g.label(500,49,'GelMap corrects local distortion',40)
    for x,scale,mode,lab in [(145,.69,0,'Grid on coverslip'),(486,.94,1,'Expanded gel'),(835,.94,2,'Corrected image')]:
        g.label(x,112,lab,30)
        g.start(['reference','expanded','corrected'][mode],f'translate({x} 286) scale({scale})')
        def xy(u,v):
            if mode==1:
                z=math.exp(-((u+35)**2+(v-20)**2)/8800)
                return (u+28*z+.11*v,v-32*z+12*math.sin(u/61))
            return u,v
        def shape(fn,steps=80):
            return [xy(*fn(i/steps)) for i in range(steps+1)]
        b=[]
        for k in range(60):
            t=2*math.pi*k/60
            r=(1+.11*math.sin(3*t)+.08*math.cos(5*t))
            b.append(xy(116*math.cos(t)*r,80*math.sin(t)*r-16*math.cos(t)))
        g.path('M'+'L'.join('%.2f %.2f'%p for p in b)+'Z','#E1E9F7','#90AACA',2.6)
        for p in range(-3,4):
            g.curve(shape(lambda t:(p*45,-135+270*t)),'#DB862B',2.9)
            g.curve(shape(lambda t:(-135+270*t,p*45)),'#DB862B',2.9)
        for p in range(-3,4):
            for q in range(-3,4):g.dot(*xy(p*45,q*45),3.3,'#AA520B')
        for i in range(14):
            t=i*math.pi/7
            u=105*math.cos(t);v=65*math.sin(t)-16*math.cos(t)
            g.curve(shape(lambda r:(r*u+(1-r)*19+14*math.sin(r*5+t*7)*r, r*v-(1-r)*30+14*math.sin(r*4+t*2)*r)),BLUE,3.2)
        nucleus=shape(lambda t:(-24+37*math.cos(t*math.tau),10+29*math.sin(t*math.tau)))
        g.path('M'+'L'.join('%.2f %.2f'%p for p in nucleus)+'Z','#C3CDF0',VIOLET,3)
        g.end()
    g.arrow('expansion',265,286,332,286)
    g.arrow('correction',644,286,692,286)
    g.label(500,490,'Mean tubulin image error, 10 µm grid',29,False)
    g.label(449,548,'0.76 µm',38,True,BLUE,anchor='end')
    g.arrow('error-change',468,535,532,535,BLUE)
    g.label(551,548,'0.07 µm',38,True,BLUE,anchor='start')
    return g

def leafsection(g,x,id,clear):
    g.start(id,f'translate({x} 216)')
    edge='#5C8269'
    pale='#F3FAEC' if clear else '#91B380'
    shade='#DCEFCF' if clear else '#688B4C'
    nuc='#725789' if clear else '#385832'
    for i in range(7):
        u=-178+51*i
        g.path(f'M{u+4} 0q23 -4 42 0 q6 14 0 26 q-21 4 -42 0 q-7 -11 0 -26Z',pale,edge,1.6)
        g.oval(u+21,13,8,5,nuc)
    for i in range(11):
        u=-161+32*i
        g.oval(u,71,15,42+(i%2)*3,shade,edge,1.8)
        g.oval(u+3,71,7,10,nuc)
        if not clear:
            for y in [52,83,96]:
                g.oval(u-8,y,3,6,'#275528',rot=(y%8)*5)
    for i in range(6):
        u=-152+i*61
        g.oval(u,136+(i%2)*8,29,19,pale,edge,1.8,(-1)**i*12)
        g.dot(u,134+(i%2)*8,6,nuc)
    for a in [-1,1]:
        for i in range(2):
            u=a*(76+i*67)
            g.oval(u,184,34,19,shade,edge,1.8)
            g.oval(u,183,9,7,nuc)
        g.oval(a*21,185,17,21,shade,edge,2,rot=-a*21)
    if not clear:
        for a in (-1,1):
            for p in (43,79):
                g.curve([(a*p,-39),(a*(p-14),19),(a*(p+11),51),(a*(p-2),83),(a*(p+26),109)],'#BACDE1',3.3)
            g.oval(a*21,185,8,8,'#53805D')
    else:
        g.path('M-124 -42L-6 185L6 185L124 -42Z','none','#577C9E',2.5)
        for a in [-1,1]:
            g.line(a*72,-40,a*18,183,'#98BCD6',2)
            g.oval(a*21,185,12,12,'#5CA829','#286631',2)
            g.dot(a*21-2,183,4,'#D9F895')
    g.path("M-86 -85H86L63 -42H-63Z",'#C4D1DD','#35506B',3)
    g.path("M-87 -86H87V-70H-87Z",'#6886A2','#35506B',2.5)
    g.path("M-46 -42Q0 -22 46 -42Z",'#8ABCD3','#38556D',2.5)
    g.end()

def clearing():
    g=Canvas('itomei','iTOMEI reveals nuclear GFP deep in the Arabidopsis leaf',573)
    g.label(500,47,'Imaging through an Arabidopsis leaf',38)
    for x,id,clear in [(266,'pbs',False),(734,'cleared',True)]:
        g.label(x,101,'iTOMEI clearing' if clear else 'PBS control',32)
        leafsection(g,x,id,clear)
        g.label(x,478,'Nuclei visible' if clear else 'Nuclei barely visible',31)
    g.label(500,544,'H2B-GFP at a depth of 30 µm',31,False)
    return g

def fish(g,x,y,mutant):
    g.start('snowflake' if mutant else 'wild',f'translate({x} {y}) scale(1.06)')
    outline='#302D3C';orange='#F79B34';dark='#D56A23';pale='#FFF8E6'
    # Dorsal spines and soft rays are continuous in A. ocellaris.
    g.path('M103 53 Q117 13 130 17 L141 9 L156 13 L169 7 L182 11 L193 5 L207 10 L220 5 L232 11 L248 8 Q305 0 326 30 Q330 47 296 61Z',orange,outline,7)
    for i in range(12):
        u=117+i*15; g.line(u,48,u+13,14+2*math.sin(i),dark,1.8)
    g.path('M197 156Q248 208 306 169Q321 151 295 129Z',dark,outline,7)
    for i in range(6):g.line(230+9*i,152,242+12*i,178-i*3,'#F8B55D',2)
    g.path('M121 166Q168 218 202 181L157 138Z',orange,outline,6)
    g.path('M306 74C331 69 375 28 394 57C415 91 400 146 377 146Q361 144 304 124Z',orange,outline,8)
    for i in range(7):
        g.line(328,86+i*5,388+6*math.sin(i*.5),59+i*12,dark,1.65)
    g.path('M12 98 Q32 59 84 47C153 17 210 17 262 44Q309 75 331 73 L328 128 Q301 122 267 141 Q177 199 83 166Q29 154 12 113Z',orange,outline,4)
    g.path('M30 129Q117 173 218 147Q160 180 83 163Q42 151 30 129Z','#FFBF60')
    if mutant:
        g.path('M59 55Q82 49 121 36C119 56 103 64 105 74Q118 93 102 112T110 147L103 170Q88 170 71 160Q82 135 64 117C55 85 89 92 59 55Z',pale,outline,7)
        g.path('M148 27Q169 23 215 30Q236 52 224 61T236 87Q248 111 218 119Q200 130 215 161Q173 180 135 174Q151 152 132 143Q112 135 132 118C161 105 114 87 143 71Q163 59 148 27Z',pale,outline,8)
        g.path('M281 56Q306 69 328 73Q315 85 322 95Q331 109 321 126Q307 123 278 135C302 118 270 103 288 91Q303 83 281 56Z',pale,outline,7)
    else:
        g.path('M67 52Q80 46 97 43Q110 88 88 166L66 159Q87 94 67 52Z',pale,outline,5.5)
        g.path('M166 25Q181 23 204 28Q185 88 197 169Q181 174 153 176C155 151 155 126 140 119C117 110 119 83 145 79Q162 71 166 25Z',pale,outline,6)
        g.path('M297 65L318 74Q314 97 317 126L295 130Q300 99 297 65Z',pale,outline,5)
    g.path('M103 103Q121 76 156 101Q153 137 109 138Z','#ED8B2D',outline,3)
    for i in range(5):g.line(111,105+i*4,145-3*i,100+i*8,'#B76529',1.7)
    g.path('M58 111Q64 122 53 137','none','#995329',2.4)
    g.oval(49,87,18,18,'#D58025',outline,3)
    g.dot(49,87,13,outline);g.dot(45,81,4.8,'#FFF6E3')
    g.path('M13 109Q23 114 34 109','none',outline,3.5)
    g.end()

def snowflake():
    g=Canvas('snowflake','Anemonefish with the Snowflake phenotype have expanded white bars',482)
    g.label(500,49,'White bars in clownfish',40)
    for x,key,lab,change in [(254,False,'Wild type','Smooth edges'),(746,True,'Snowflake','Wider, wavy bars')]:
        g.label(x,124,lab,34)
        fish(g,x-217,164,key)
        g.label(x,434,change,32,False)
    return g

def zebrafish():
    g=Canvas('kinocilia','Shorter kinocilia and larger lateral-line hair cells in prdm1a mutants',590)
    g.label(500,48,'Zebrafish lateral-line hair cells',38)
    for x,mut,id in [(262,False,'sibling'),(738,True,'mutant')]:
        g.label(x,111,'prdm1a mutant' if mut else 'Sibling control',31)
        g.start(id,f'translate({x} 331)')
        size=1.16 if mut else 1
        g.start(id+'-soma',f'scale({size})')
        g.path('M-44 0C-43 33 -96 57 -78 111Q-59 153 0 152Q61 153 78 111C92 73 44 33 44 0Z','#CCE7F1','#397095',3.5)
        g.path('M-56 60C-89 130 7 155 60 103Q35 148 -12 144Q-79 139 -67 86Z','#92C9DC')
        for j in range(5):
            z=(j-2)*12
            g.oval(z*1.8,45+j%2*9,9,4,'#6FA3C1',rot=j*35)
        g.oval(4,96,37,33,'#9687BA','#5D568D',2.3)
        g.oval(-4,91,13,11,'#ADA0CF')
        g.oval(0,0,49,11,'#568EAF','#325B7F',2.4)
        for j in range(5):
            xx=-33+j*11
            g.path(f'M{xx} -3l-1 {-14-j*6}','none','#447899',7)
        g.end()
        top=-89 if mut else -169
        g.path(f'M{30*size} -4 Q{35*size} {top*.46} {26*size} {top}','none','#93451D',9)
        g.path(f'M{29*size} -4 Q{34*size} {top*.46} {25*size} {top}','none','#E8923E',4.7)
        g.end()
        g.label(x,559,'12 µm' if mut else '23 µm',35,True,'#8A431E')
    g.label(514,183,'Kinocilium',28,False,'#8A431E')
    g.path('M431 178L347 178L297 194M602 178L694 178L762 247','none','#97562B',2.5)
    g.label(500,386,'Cell body',27,False)
    g.line(431,380,330,393,INK,2);g.line(570,380,662,393,INK,2)
    g.label(500,557,'Mean length',27,False)
    return g

# Arrow identifiers are also group identifiers in the editable artwork.
# Each comparison has a reference, an observation and its experimental context.
STUDIES = {
'root':('mechanism','10917740','10.1038/s41467-024-46482-7',
 '在盐梯度中，拟南芥野生型幼根向低盐一侧弯曲。smb-3突变体的弯曲减弱，根尖AUX1表达也较低。',
 'Halotropic root response assay;ChIP assay;Confocal microscopy and quantification',
 '根部弯曲和转录调控分别有实验依据。DR5是生长素响应报告信号，图中未将它画成直接测得的生长素浓度。盐区、根长、角度均为示意。',
 [
 (1,'b–d','intervention','Col-0与smb-3','wild-root mutant-root wild-salt mutant-salt','同一分区琼脂实验包含无盐对照和盐梯度。野生型根偏离盐区，突变体趋避减弱。图中只并列盐梯度下的两种基因型。'),
 (3,'a–d','observation','低盐侧与高盐侧','', '野生型DR5报告信号在远盐侧增强。突变体的侧向差异减弱。'),
 (4,'g–i','intervention','SMB与AUX1启动子','wild-root mutant-root', 'ChIP检测到SMB在AUX1启动子特定区域富集。根尖定量PCR显示突变体AUX1表达下降。'),
 (4,'j–k','observation','Col-0与smb-3','wild-root mutant-root', '侧根冠中，野生型远盐侧的AUX1融合蛋白信号高于近盐侧。与野生型相比，smb-3两侧信号均减弱。正文与图注对荧光标签的记载有差异，图中仅标AUX1。'),
 (4,'a–d','inference','根尖响应与弯曲','', '遗传比较和定位支持AUX1参与趋避反应。图中省略未经直接测量的生长素运输路线。')]),
'follicle':('mechanism','11929845','10.1038/s41467-025-58150-5',
 '成年小鼠皮肤上皮急性缺失Mcl-1后，脱毛区的毛发再生受阻。同时删除Trp53的两个等位基因可恢复再生。',
 'Mice;Histology and immunofluorescent staining',
 '比较的是不同基因型的成年小鼠。图中毛干表示脱毛后第30天的外观，皮下剖面只为解剖定位。组织学和外观观察时间分别为第9天和第30天。',
 [
 (4,'A–C','intervention','同窝对照与上皮Mcl-1缺失','control loss','脱毛后对照重新长毛，单独删除Mcl-1时再生受阻。'),
 (4,'D–J','observation','毛囊干细胞与对照','', '组织学和流式分析支持活化毛囊干细胞丢失。'),
 (6,'C–E','intervention','单删与双删','', '双基因删除经过转录水平核对。第9天切片显示同时删除两份Trp53等位基因可改善再生缺陷。'),
 (6,'F','rescue','Mcl-1缺失与同时删除Trp53','control loss rescue','第15天双删组的再生接近同窝对照，延续至第30天。该分图每个基因型每时点3只小鼠。'),
 (6,'G–H','observation','基因重组和蛋白检查','', '免疫染色支持毛囊内发生重组。遗传挽救的结果没有画成蛋白直接结合。')]),
'gelmap':('method','10555834','10.1038/s41592-023-02001-y',
 'GelMap把荧光网格引入膨胀凝胶，用网格交点校正局部形变。U2OS细胞示例中，按10 µm间距校正后，平均残余误差从0.76 µm降至0.07 µm。',
 'Photomask design;Image analysis',
 '数值来自该研究的微管通道验证，依次为0.76 ± 0.30和0.07 ± 0.05 µm，均值 ± SD。参考图像用于验证。图示将膨胀视野等比例缩小展示，网格形变和细胞纹理均为示意。',
 [
 (1,'a–b','procedure','玻片图案到凝胶内参','reference expansion expanded','荧光网格随样本进入凝胶并共同膨胀。第一支箭头表示制样和膨胀。'),
 (2,'c–d','procedure','膨胀后图像到校正图像','expanded correction corrected','用网格交点配准，按薄板样条变换校正微管通道。第二支箭头表示图像坐标变换。'),
 (2,'e–f','comparison','线性对齐与网格非线性校正','error-change','与膨胀前微管参考图比较，10 µm网格降低残余误差。下方箭头按正文报告的均值标示变化，未把空间测点当作独立样本。'),
 (2,'g','observation','不同测量距离','', '残余位移与成对距离测量误差的定义不同，图中只显示前者。')]),
'itomei':('method','8748589','10.1038/s42003-021-02955-9',
 '在相同共聚焦采集条件下，拟南芥叶片经iTOMEI透明化后，在30 µm深度仍可辨认H2B-GFP标记的细胞核。PBS对照中的信号很弱。',
 'Measurements of fluorescence intensity;Optical clearing of A. thaliana by iTOMEI',
 '图中选取PBS对照与iTOMEI两种条件。原文还比较TOMEI-II和ClearSee。颜色、细胞排布和光路仅作示意，30 µm指成像深度。',
 [
 (1,'a–b','procedure','叶绿素与荧光保留','', '作者筛选适合去除叶绿素的处理条件，作为后续透明化方法的一部分。'),
 (4,'a–b','comparison','不同透明化方式','', '对照多种透明化方式的外观与GFP荧光保留情况。'),
 (4,'c','comparison','PBS与iTOMEI','pbs cleared','在相同光学条件下从叶片近轴面向远轴面成像，比较30 µm处的细胞核可见性。'),
 (4,'d–e','observation','远轴表皮气孔细胞核','', '另以每项48个细胞核测量信号强度和信噪比。细胞核数与独立植株数分开解释。')]),
'snowflake':('phenotype','13031650','10.1038/s41467-026-69524-8',
 '与野生型眼斑双锯鱼相比，Snowflake突变体白带覆盖面积更大，黑色边缘更厚，轮廓起伏更明显。',
 'Phenotypic comparison during development;SNV confirmation',
 '仅展示眼斑双锯鱼的体色表型。鱼体长度和色带面积是定性示意，省略其他物种的验证和作者提出的边界张力模型。',
 [
 (1,'A–C','comparison','同胞野生型与Snowflake','wild snowflake','野生型23尾、Snowflake突变体35尾。身体颜色面积分析显示白色和黑色所占面积增加。'),
 (1,'D','observation','发育期花纹边界','', '随发育追踪躯干白带边缘，突变体轮廓起伏明显。'),
 (1,'E–F','association','基因型和体色','', '变异分析指向gja5b。主图只画体色差异。'),
 (2,'A–D','intervention','基因扰动与花纹变化','', '独立干预支持该基因参与花纹形成。嵌合鱼两侧的表型差异未画成两尾独立个体。')]),
'kinocilia':('phenotype','12361438','10.1038/s41467-025-62942-0',
 '与同胞对照相比，prdm1a突变斑马鱼侧线毛细胞的动纤毛较短，细胞体积较大，顶端角质板面积也较大。',
 'Kinocilia length quantification;Cell body measurements;Cuticular plate measurements',
 '动纤毛平均长度按正文近似值标示。对照为11个神经丘的89根，突变组为21个神经丘的117根。细胞体积另测，图形不表示体积比。引线只用于定位。',
 [
 (2,'a–d','observation','突变体与同胞对照','', '单细胞转录组提示毛细胞分化状态改变。图中聚焦直接观察的形态。'),
 (4,'a–c','comparison','同胞对照与突变侧线毛细胞','sibling mutant','同一报告系统下测量动纤毛长度，正文报告对照约23 µm，突变体约12 µm。'),
 (4,'f–i','comparison','细胞体积与角质板','sibling-soma mutant-soma','三维掩膜排除动纤毛后测得突变体细胞体积增大。另以鬼笔环肽标记测得角质板面积增大。'),
 (4,'j','observation','极性对照','', '细胞极性未见改变，两幅示意保持一致方向。'),
 (5,'a–e','inference','与内耳毛细胞比较','', '跨组织比较用于解释分化状态。本图只画侧线毛细胞，不把推测的命运转变画成解剖迁移。')])
}

def digest(blob):
    return hashlib.sha256(blob.encode() if isinstance(blob,str) else blob).hexdigest()


def plain(node):
    return ' '.join(''.join(node.itertext()).split()) if node is not None else ''


def evidence(g, folder):
    kind,pmc,doi,claim,methods,scope,edges=STUDIES[g.name]
    meta=dict(type=kind,pmcid='PMC'+pmc,doi=doi,url='https://doi.org/'+doi,claim=claim,scope=scope,
              illustration='原创矢量示意图，未复制论文图像。',methods=methods.split(';'),
              marks=g.tags,arrow_ids=g.arrows,relations=[],verification='unverified_snapshot')
    article=None
    if folder:
        blob=(Path(folder)/(pmc+'.xml')).read_bytes()
        article=ET.fromstring(blob)
        ids={n.get('pub-id-type'):plain(n) for n in article.findall('./front/article-meta/article-id')}
        if ids.get('doi')!=doi or ids.get('pmcid','').replace('PMC','')!=pmc:
            raise ValueError('Incorrect article '+doi)
        meta.update(title=plain(article.find('./front/article-meta/title-group/article-title')),
                    journal=plain(article.find('./front/journal-meta/journal-title-group/journal-title')),
                    source_sha256=digest(blob),verification='article_caption_and_method_anchors')
        meta['method_checks']=[]
        for phrase in meta['methods']:
            sec=next((s for s in article.findall('.//body//sec') if phrase in plain(s.find('title'))),None)
            if sec is None or len(plain(sec))<70:
                raise ValueError('Missing method '+phrase)
            meta['method_checks'].append(dict(name=plain(sec.find('title')),sha256=digest(plain(sec))))
    for k,p,t,link,marks,basis in edges:
        if not set(marks.split())<=set(g.tags):
            raise ValueError('Unknown SVG object '+marks)
        e=dict(figure=f'Fig{k}',panels=p,kind=t,comparison=link,objects=marks.split(),basis=basis,
               url=f'https://pmc.ncbi.nlm.nih.gov/articles/PMC{pmc}/#Fig{k}')
        if article is not None:
            cap=plain(article.find(f'.//fig[@id="Fig{k}"]/caption'))
            if len(cap)<20:
                raise ValueError('Missing caption '+e['url'])
            e.update(caption_sha256=digest(cap))
        meta['relations'].append(e)
    for key in g.arrows:
        if sum(key in r['objects'] for r in meta['relations'])!=1:
            raise ValueError('Arrow must have exactly one reference '+key)
    return meta


def save(g,output,xml,fonts,mm):
    import resvg_py
    import pymupdf as pdf
    import struct, zlib
    if mm<60 or mm>350:raise ValueError("Check physical proof width")
    target=output/g.name
    target.mkdir(parents=True,exist_ok=True)
    story=evidence(g,xml)
    def path(ext):return target/(g.name+ext)
    svg=g.svg(story,mm)
    ET.fromstring(svg)
    path('.svg').write_text(svg,encoding='utf8')
    path('.json').write_text(json.dumps(story,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    fontpaths={ (b,i):str(fonts/('arial'+s+'.ttf')) for b,i,s in [(False,False,''),(True,False,'bd'),(False,True,'i'),(True,True,'bi')] }
    face={key:pdf.Font(fontfile=f) for key,f in fontpaths.items() if Path(f).is_file()}
    for level,npx in [('.png',round(mm*600/25.4)),('-360.png',360)]:
        png=resvg_py.svg_to_bytes(svg_string=svg,width=npx,dpi=96,background=WHITE,skip_system_fonts=True,font_files=[fontpaths[k] for k in face])
        if struct.unpack('>I',png[16:20])[0]!=npx:raise ValueError("Raster width mismatch")
        if level=='.png':
            # Express the physical print scale in the PNG itself.
            start=8; chunks=[]
            while start<len(png):
                length=struct.unpack('>I',png[start:start+4])[0]
                block=png[start:start+12+length]
                if block[4:8]!=b'pHYs':chunks.append(block)
                start+=12+length
            ppm=round(600/.0254)
            data=b'pHYs'+struct.pack('>IIB',ppm,ppm,1)
            chunks.insert(1,struct.pack('>I',9)+data+struct.pack('>I',zlib.crc32(data)))
            png=png[:8]+b''.join(chunks)
        path(level).write_bytes(png)
    # Keep labels as text in the PDF. Route artwork through MuPDF's vector reader.
    zoom=mm*72/25.4/1000
    sheet=pdf.open()
    page=sheet.new_page(width=1000*zoom,height=g.h*zoom)
    with pdf.open('svg',g.svg().encode('utf8')) as art, pdf.open('pdf',art.convert_to_pdf()) as graphics:
        page.show_pdf_page(page.rect,graphics,0)
    boxes=[]
    for x,y,t,sz,b,c,anchor,it in g.labels:
        f=face[b,it]
        left=x-f.text_length(t,fontsize=sz)*{'middle':.5,'start':0,'end':1}[anchor]
        box=pdf.Rect(left,y-.8*sz,left+f.text_length(t,fontsize=sz),y+.18*sz)
        if box.x0<0 or box.y0<0 or box.x1>1000 or box.y1>g.h:
            raise ValueError('Label past edge '+t)
        if any(box.intersects(o) for o in boxes):
            raise ValueError('Overlapping label '+t)
        boxes.append(box)
        color=tuple(a/255 for a in bytes.fromhex(c[1:]))
        page.insert_text((left*zoom,y*zoom),t,fontfile=fontpaths[b,it],fontname='Arial'+str(int(b))+str(int(it)),fontsize=sz*zoom,color=color)
    sheet.subset_fonts()
    sheet.save(path('.pdf'),deflate=True,garbage=4)
    sheet.close()
    with pdf.open(path('.pdf')) as doc:
        text=' '.join(doc[0].get_text().split()).replace('\u00ad','-').replace('\u03bc','µ')
        if any(t not in text for _,_,t,*_ in g.labels):
            raise ValueError('PDF label mismatch '+text)
        n=len(doc[0].get_drawings())
        if n<8 or doc[0].get_images():raise ValueError('Missing vector artwork')
    return dict(case=g.name,type=story['type'],doi=story['doi'],width_mm=mm,width_px=round(mm*600/25.4),proof_px=360,
                pdf_paths=n,text_labels=len(g.labels),arrow_bindings=len(g.arrows),source_check=story['verification'],
                sha256={p.name:digest(p.read_bytes()) for p in sorted(target.glob(g.name+'*')) if p.is_file()})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--xml',type=Path)
    p.add_argument('--fonts',type=Path,default=Path('C:/Windows/Fonts'))
    p.add_argument('--width-mm',type=float,default=178)
    a=p.parse_args()
    report=[]
    for build in (root,hair,grid,clearing,snowflake,zebrafish):
        g=build()
        report.append(save(g,a.output,a.xml,a.fonts,a.width_mm))
        print(g.name,report[-1]['pdf_paths'])
    (a.output/'index.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
