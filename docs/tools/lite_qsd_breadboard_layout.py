# Breadboard layout generator for the rig-iq Lite QSD breadboard (830-point board).
import json
X0, DX = 30, 17
ROWY = {'T+':28,'T-':44, 'a':78,'b':95,'c':112,'d':129,'e':146, 'f':184,'g':201,'h':218,'i':235,'j':252, 'B+':286,'B-':302}
def xy(p):
    r, c = p
    return X0 + (c-1)*DX, ROWY[r]

# (kind, ref, value, a, b, net-class)
P = []
def add(kind, ref, val, a, b, cls): P.append((kind, ref, val, a, b, cls))
# --- chips are drawn separately
# U1 power/control
add('w','','',('d',20),('T+',20),'pw')      # pin16 VCC
add('c','C','0.1µ',('c',20),('T-',19),'k')  # VCC decoupling
add('w','','',('d',21),('T+',21),'pw')      # pin15 2OE high
add('w','','',('g',20),('B-',20),'k')       # pin1 1OE low
add('w','','',('j',27),('B-',27),'k')       # pin8 GND
# sampling caps
for col,ref in ((22,'C7'),(23,'C6'),(24,'C5'),(25,'C4')):
    add('c','','',('j',col),('B-',col),'k')
# I channel
add('r','','2.2k',('g',24),('g',14),'ii')
add('r','','2.2k',('h',23),('h',13),'ii')
add('r','','22k',('i',14),('B+',14),'ii')   # +INA to Vref
add('r','Rf','22k',('j',12),('j',13),'ii')
add('c','C10','10µ',('h',12),('h',7),'ii')
# Q channel: jumpers across the gap to intermediate columns
add('w','','',('h',22),('d',18),'qq')       # 1B4 -> Q+ node c18 top
add('w','','',('i',25),('d',17),'qq')       # 1B1 -> Q- node c17 top
add('r','','2.2k',('c',18),('c',15),'qq')   # Q+ -> +INB
add('r','','2.2k',('b',17),('b',14),'qq')   # Q- -> -INB
add('r','','22k',('a',15),('a',16),'qq')    # +INB -> Vref top (c16)
add('w','','',('d',16),('B+',16),'pw')      # Vref to c16 top
add('r','Rf','22k',('a',13),('a',14),'qq')
add('c','C11','10µ',('d',13),('d',7),'qq')
# U2 power
add('w','','',('d',12),('T+',12),'pw')
add('c','C','0.1µ',('c',12),('T-',11),'k')
add('w','','',('g',15),('B-',15),'k')
# RF input chain
add('r','','150',('h',44),('B-',44),'rf')
add('r','','39',('g',44),('g',41),'rf')
add('r','','150',('h',41),('B-',41),'rf')
add('c','','220p',('i',41),('B-',42),'rf')
add('l','L1','1.5µH',('f',41),('f',37),'rf')
add('c','','680p',('h',37),('B-',37),'rf')
add('l','L2','1.5µH',('g',37),('g',34),'rf')   # stand this one upright
add('c','','220p',('h',34),('B-',34),'rf')
add('c','C1','0.1µ',('i',34),('i',30),'rf')
add('w','','',('j',30),('j',26),'rf')
add('r','R3','10k',('h',26),('B+',26),'pw')
# Vref divider in column 50
add('r','','10k',('a',50),('T+',50),'pw')
add('w','','',('e',50),('f',50),'pw')
add('r','','10k',('h',50),('B-',50),'pw')
add('w','','',('j',50),('B+',50),'pw')
add('c','','100µ',('B+',54),('B-',54),'pw')
# ground rails tied
add('w','','',('T-',2),('B-',2),'k')
add('w','','',('T-',62),('B-',62),'k')
# jack wiring (jack breakout in columns 1-4 top half)

json.dump(P, open('parts.json','w'), ensure_ascii=False)

out=[]
W = X0 + 62*DX + 30
out.append(f'<svg viewBox="0 0 {W} 340" role="img" aria-label="Breadboard layout">')
out.append(f'<rect x="8" y="8" width="{W-16}" height="324" rx="8" class="bb"/>')
# rails
for r,cls in (('T+','rp'),('T-','rg'),('B+','rv'),('B-','rg')):
    y=ROWY[r]; out.append(f'<line x1="{X0-8}" y1="{y}" x2="{X0+62*DX+8}" y2="{y}" class="{cls}"/>')
out.append(f'<text x="{X0+62*DX+12}" y="{ROWY["T+"]+4}" class="rl">+5V</text>')
out.append(f'<text x="{X0+62*DX+12}" y="{ROWY["T-"]+4}" class="rl">GND</text>')
out.append(f'<text x="{X0+62*DX+12}" y="{ROWY["B+"]+4}" class="rl">Vref</text>')
out.append(f'<text x="{X0+62*DX+12}" y="{ROWY["B-"]+4}" class="rl">GND</text>')
# holes
for c in range(1,64):
    x=X0+(c-1)*DX
    for r in 'abcdefghij':
        out.append(f'<circle cx="{x}" cy="{ROWY[r]}" r="2.2" class="hole"/>')
    for r in ('T+','T-','B+','B-'):
        out.append(f'<circle cx="{x}" cy="{ROWY[r]}" r="1.8" class="hole"/>')
    if c%5==0 or c==1:
        out.append(f'<text x="{x}" y="{ROWY["e"]+21}" class="cn">{c}</text>')
for r in 'abcdefghij':
    out.append(f'<text x="{X0-18}" y="{ROWY[r]+4}" class="rn">{r}</text>')
# chips
def chip(c0,n,label):
    x1,_=xy(('e',c0)); x2,_=xy(('e',c0+n-1))
    out.append(f'<rect x="{x1-7}" y="{ROWY["e"]-7}" width="{x2-x1+14}" height="{ROWY["f"]-ROWY["e"]+14}" rx="3" class="chip"/>')
    out.append(f'<circle cx="{x1-2}" cy="{(ROWY["e"]+ROWY["f"])/2}" r="3" class="notch"/>')
    out.append(f'<text x="{(x1+x2)/2}" y="{(ROWY["e"]+ROWY["f"])/2+4}" class="cl">{label}</text>')
chip(20,8,'U1 CBT3253')
chip(12,4,'U2 6022')
# parts
for kind,ref,val,a,b,cls in P:
    (x1,y1),(x2,y2)=xy(a),xy(b)
    mx,my=(x1+x2)/2,(y1+y2)/2
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="lead {cls}"/>')
    out.append(f'<circle cx="{x1}" cy="{y1}" r="3" class="end {cls}"/><circle cx="{x2}" cy="{y2}" r="3" class="end {cls}"/>')
    if kind=='w': continue
    if kind=='r':
        out.append(f'<rect x="{mx-9}" y="{my-4}" width="18" height="8" rx="2" class="body res {cls}" transform="rotate({__import__("math").degrees(__import__("math").atan2(y2-y1,x2-x1))} {mx} {my})"/>')
    elif kind=='c':
        out.append(f'<circle cx="{mx}" cy="{my}" r="5" class="body cap {cls}"/>')
    elif kind=='l':
        out.append(f'<rect x="{mx-10}" y="{my-5}" width="20" height="10" rx="5" class="body ind {cls}" transform="rotate({__import__("math").degrees(__import__("math").atan2(y2-y1,x2-x1))} {mx} {my})"/>')
    lab=(ref+' ' if ref else '')+val
    out.append(f'<text x="{mx}" y="{my-8}" class="pl">{lab}</text>')
# off-board labels
x,y=xy(('e',22)); out.append(f'<text x="{x}" y="{ROWY["a"]-14}" class="ext">a22 = S0 ← Si5351 CLK0 · i21 = S1 ← CLK1</text>')
x,y=xy(('j',22)); out.append(f'<text x="{x}" y="{ROWY["j"]+17}" class="pl">C7 C6 C5 C4 · 15n</text>')
x,y=xy(('i',44)); out.append(f'<text x="{x+12}" y="{ROWY["i"]+4}" class="ext">← SMA center (i44), shield → GND rail</text>')
x,y=xy(('e',2)); out.append(f'<text x="{x}" y="{ROWY["e"]+4}" class="ext">jack</text>')
out.append('</svg>')
open('bb.svg','w').write('\n'.join(out))
print(len(P),'parts')
