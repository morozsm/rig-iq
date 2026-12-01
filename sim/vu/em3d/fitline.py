"""Extract line impedance and eps_eff of a reciprocal symmetric 2-port from S11/S21 (50 ohm reference) via ABCD."""
import sys, numpy as np
C0 = 299792458.0
def extract(f, S11, S21, ell):
    B = 50 * ((1 + S11) ** 2 - S21 ** 2) / (2 * S21)
    C = ((1 - S11) ** 2 - S21 ** 2) / (2 * S21 * 50)
    A = ((1 + S11) * (1 - S11) + S21 ** 2) / (2 * S21)
    Z = np.sqrt(B / C)
    gl = np.arccosh(A)                     # gamma*ell
    ee = (np.imag(gl) / ell * C0 / (2 * np.pi * f)) ** 2
    return Z, ee, np.real(gl) * 8.686
if __name__ == '__main__':
    d = np.load(sys.argv[1], allow_pickle=True); ell = float(sys.argv[2]) * 1e-3
    f = d['f']; Z, ee, a = extract(f, d['S'][:, 0], d['S'][:, 1], ell)
    for fm in (100, 200, 300, 450):
        i = int(np.argmin(abs(f - fm * 1e6))); print(fm, 'Z=%.2f eps_eff=%.3f loss=%.3f dB' % (Z[i].real, ee[i], a[i]))
