import subprocess, math, re, sys
def run(pdbm, f):
    pav = 10**(pdbm/10)/1000            # available power W
    vemf = 2*math.sqrt(2*50*pav)        # peak EMF for 50-ohm source
    per = 1/f; tstop = 60*per; tstep = per/200
    net=f"""* two-stage limiter
.include models.lib
V1 src 0 sin(0 {vemf} {f})
Rs src a 50
* stage 1: two antiparallel BAS16 pairs
D1 a 0 BAS16
D2 0 a BAS16
D3 a 0 BAS16
D4 0 a BAS16
R12 a b 10
* stage 2: BAT54S as antiparallel clamp
D5 b 0 BAT54
D6 0 b BAT54
Rload b 0 50
.tran {tstep} {tstop} {40*per} {tstep}
.control
set noaskquit
run
meas tran vpk MAX v(b)
let plw = v(b)*v(b)/50
meas tran pload AVG plw
let pnw = (v(src)-v(a))*v(a)/50
meas tran pin_src AVG pnw
let prw = (v(a)-v(b))*(v(a)-v(b))/10
meas tran pr12 AVG prw
.endc
.end
"""
    open('lim_run.cir','w').write(net)
    out=subprocess.run(['ngspice','-b','lim_run.cir'],capture_output=True,text=True).stdout
    g=lambda k: float(re.search(k+r'\s*=\s*([-\d.eE+]+)',out).group(1))
    vpk=g('vpk'); pin=g('pin_src'); pl=g('pload'); pr=g('pr12')
    pdiodes1 = pin - pr - pl   # power into node a minus what goes on
    return vpk, 10*math.log10(pl*1000) if pl>0 else -999, pdiodes1/4, pr
for f in (1.8e6, 30e6, 54e6):
    for p in (-20,-10,0,10,20,24,30,33):
        vpk,plout,pd,pr=run(p,f)
        print(f"f={f/1e6:5.1f}MHz Pav={p:+3d}dBm -> out_pk={vpk:6.3f}V out={plout:+6.1f}dBm  P/diode(stage1)={pd*1000:7.1f}mW  P(R12)={pr*1000:6.1f}mW")
