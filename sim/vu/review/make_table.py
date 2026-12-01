import json, numpy as np
db=lambda x:20*np.log10(abs(x))
qs=json.load(open('data/qs_study_L41.2.json')); me=json.load(open('data/indep_numbers.json'))
m50=me['50.0 ohm line (FEM)']; m479=me['3-D line 47.9 ohm']
def d3(path):
    d=np.load(path,allow_pickle=True); return d['f']/1e6, d['S']
def at(f,S,fm): i=int(np.argmin(abs(f-fm))); return S[i]
def band(f,S):
    sel=((f>=144)&(f<=148))|((f>=420)&(f<=450)); return (db(S[sel,2])-db(S[sel,3])).min()
names={'plain':'b0_plain41','0.1':'b0_cap0.1_41','0.2':'b0_cap0.2_41','0.3':'b0_cap0.3_41'}
mkey={'plain':'C0.000','0.1':'C0.100','0.2':'C0.200','0.3':'C0.300'}
f47,S47=d3('data/rv_b0_cap0.2_R47.9.npz')
rows=[]
def fmt(a,b,nd=1): return ('%.'+str(nd)+'f / %.'+str(nd)+'f')%(a,b)
for tag in ('plain','0.1','0.2','0.3'):
    f,S=d3('../em3d/data/%s.npz'%names[tag]); s1=at(f,S,144); s4=at(f,S,450)
    q=qs[tag]; a=m50[mkey[tag]]; b=m479[mkey[tag]]
    print('###',tag)
    print(' coupling S31   QS',fmt(*q['S31']),' 3D',fmt(db(s1[2]),db(s4[2])),' mine50',fmt(a['S31_144'],a['S31_450']),' mine47.9',fmt(b['S31_144'],b['S31_450']))
    print(' isolation S41  QS',fmt(*q['S41']),' 3D',fmt(db(s1[3]),db(s4[3])),' mine50',fmt(a['S41_144'],a['S41_450']),' mine47.9',fmt(b['S41_144'],b['S41_450']))
    print(' D              QS',fmt(*q['D']),' 3D',fmt(db(s1[2])-db(s1[3]),db(s4[2])-db(s4[3])),' mine50',fmt(a['D144'],a['D450']),' mine47.9',fmt(b['D144'],b['D450']))
    print(' Dmin(band)     QS %.1f 3D %.1f mine50 %.1f mine47.9 %.1f'%(q['Dmin'],band(f,S),a['Dmin'],b['Dmin']))
    print(' -S21 (IL raw)  QS',fmt(*q['IL'],3),' 3D',fmt(-db(s1[1]),-db(s4[1]),3),' mine50',fmt(a['IL144'],a['IL450'],3),' mine47.9',fmt(b['IL144'],b['IL450'],3))
    print(' RL             QS',fmt(*q['RL']),' 3D',fmt(-db(s1[0]),-db(s4[0])),' mine50',fmt(a['RL144'],a['RL450']),' mine47.9',fmt(b['RL144'],b['RL450']))
s1=at(f47,S47,144); s4=at(f47,S47,450)
print('### 3-D ports 47.9 (0.2 pF): S31',fmt(db(s1[2]),db(s4[2])),'S41',fmt(db(s1[3]),db(s4[3])),'D',fmt(db(s1[2])-db(s1[3]),db(s4[2])-db(s4[3])),'Dmin %.1f'%band(f47,S47),'-S21',fmt(-db(s1[1]),-db(s4[1]),3),'RL',fmt(-db(s1[0]),-db(s4[0])))
print('Copt: QS %.3f (Dmin %.1f)  mine50 %.3f (%.1f)  mine47.9 %.3f (%.1f)'%(qs['C_opt'],qs['Dopt'],m50['C_opt_pF'],m50['Dmin_at_opt'],m479['C_opt_pF'],m479['Dmin_at_opt']))
# 3-D optimum from sweep (parabola through top three of Dmin)
cs=[0.1,0.15,0.175,0.2,0.225,0.25,0.3]; ds=[band(*d3('../em3d/data/b0_cap%s_41.npz'%c)) for c in cs]
fine=np.linspace(0.1,0.3,401); import numpy.polynomial.polynomial as P
i=int(np.argmax(ds)); sl=slice(max(i-1,0),i+2); co=np.polyfit(cs[sl],ds[sl],2); print('3-D (ports 50) Dmin by C',dict(zip(cs,np.round(ds,1))),'parabolic peak C=%.3f Dmin=%.1f'%(-co[1]/(2*co[0]),np.polyval(co,-co[1]/(2*co[0]))))
