"""Print S-parameters (dB) at a few frequencies and the directivity for a data/*.npz file."""
import sys, numpy as np
d = np.load(sys.argv[1], allow_pickle=True); f = d['f'] / 1e6; S = d['S']
db = lambda x: 20 * np.log10(abs(x))
print(str(d['name']), 'cols: S11 S21 S31 S41 | D')
for fm in (100, 144, 148, 222, 300, 420, 435, 450, 600):
    i = int(np.argmin(abs(f - fm)))
    print(fm, ' '.join(f'{db(S[i, j]):8.2f}' for j in range(S.shape[1])), ('| %6.2f' % (db(S[i, 2]) - db(S[i, 3]))) if S.shape[1] > 3 else '')
