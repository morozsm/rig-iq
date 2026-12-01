import sys, numpy as np
db=lambda x:20*np.log10(abs(x))
def show(path, label=None):
    d=np.load(path,allow_pickle=True); f=d['f']/1e6; S=d['S']
    print(label or path)
    for fm in (144,148,222,420,435,450):
        i=int(np.argmin(abs(f-fm)))
        if S.shape[1]>3:
            print('  %3d MHz S11 %6.1f S21 %7.3f S31 %6.2f S41 %6.2f  D %5.2f'%(fm,db(S[i,0]),db(S[i,1]),db(S[i,2]),db(S[i,3]),db(S[i,2])-db(S[i,3])))
        else:
            print('  %3d MHz S11 %6.1f S21 %7.3f'%(fm,db(S[i,0]),db(S[i,1])))
if __name__=="__main__":
    for p in sys.argv[1:]: show(p)
