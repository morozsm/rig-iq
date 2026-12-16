"""Temperature rise of the HF through line (100 W continuous, worst case SWR 3). numpy only.

    python3 sim/vu/t7_hf_line_heat.py

Current: 100 W forward into 50 ohm = 1.41 A rms; at SWR 3 (|Gamma| 0.5) the current maximum is 1.5 x = 2.12 A.
Resistance: at 1.8 MHz the skin depth (49 um) exceeds the copper, so DC resistance (hot) x 1.15; at 54 MHz the
conductor loss of REVIEW-em3d-vs-qs.md (1.21 dB/m at 450 MHz) scaled by sqrt(f), x 1.1 for roughness.
Two estimates: (a) the Brooks-Adam curve fit of the IPC-2152 external-trace data (no plane) times a plane
correction of 0.5 (the usual reading of the IPC-2152 plane charts for a plane about 0.2 mm away: an
approximation, not a table value); (b) 2-D steady conduction through the real stack, 10 W/m2K on both faces.
"""
import numpy as np

np.seterr(all='ignore')
I = 1.5 * np.sqrt(100 / 50)
RHO = 2.0e-8                                   # copper at about 70 C
T_CU, H_CONV, W_BOARD = 0.035e-3, 10.0, 0.100


def resistance(w, f):
    dc = RHO / (w * 1e-3 * T_CU) * 1.15
    skin = 2 * (1.21 / 8.686) * 50 * np.sqrt(f / 450e6) * 1.1 * (0.34 / w)
    return max(dc, skin)


def ipc2152(w, current):
    return 215.3 * current ** 2 * (w / 0.0254) ** -1.15 * (35 / 25.4) ** -1.0


def edges(marks, fine, ratio=1.15):
    out = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        left, right, step = [a], [b], fine
        while left[-1] + step < right[-1] - step:
            left.append(left[-1] + step)
            right.append(right[-1] - step)
            step *= ratio
        out += (left + right[::-1])[1:]
    return np.array(out)


def conduction(w, power, gap=1.0, void=None):
    """peak strip temperature rise, K. void: half width of the L2 removal under the strip (None = L2 solid), mm"""
    half = W_BOARD / 2 * 1e3
    xs = edges([-half, -w / 2 - gap, -w / 2, w / 2, w / 2 + gap, half], 0.03) * 1e-3
    # layers from the bottom: L4, prepreg, L3, core, L2, prepreg, L1
    z = [0, 0.035, 0.2454, 0.2606, 1.3256, 1.3408, 1.5512, 1.5862]
    ys = edges(z, 0.008) * 1e-3
    dx, dy = np.diff(xs), np.diff(ys)
    xc, yc = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    X, Y = np.meshgrid(xc * 1e3, yc * 1e3, indexing='ij')
    kx, ky = np.full(X.shape, 0.8), np.full(X.shape, 0.35)           # FR4 in plane / through
    for lo, hi, k in ((0, 0.035, 280), (0.2454, 0.2606, 350), (1.3256, 1.3408, 380)):
        sel = (Y > lo) & (Y < hi)
        if void is not None and lo > 1.0:                             # L2 removed under the strip: resin
            sel &= np.abs(X) >= void
        kx[sel] = ky[sel] = k                                         # pours and planes
    strip = (Y > 1.5512) & (np.abs(X) < w / 2)
    top = (Y > 1.5512) & (strip | (np.abs(X) > w / 2 + gap))
    kx[top] = ky[top] = 390
    kx[(Y > 1.5512) & ~top] = ky[(Y > 1.5512) & ~top] = 0.25          # mask / air in the clearance
    area = dx[:, None] * dy[None, :]
    q = np.where(strip, power / np.sum(area[strip]), 0.0) * area
    nx, ny = len(xs), len(ys)
    gx = np.zeros((nx - 1, ny))
    gx[:, 1:] += kx * dy[None, :] / 2
    gx[:, :-1] += kx * dy[None, :] / 2
    gx /= dx[:, None]
    gy = np.zeros((nx, ny - 1))
    gy[1:, :] += ky * dx[:, None] / 2
    gy[:-1, :] += ky * dx[:, None] / 2
    gy /= dy[None, :]
    src = np.zeros((nx, ny))
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
        src[a:nx - 1 + a, b:ny - 1 + b] += q / 4
    diag = np.zeros((nx, ny))
    diag[:-1, :] += gx
    diag[1:, :] += gx
    diag[:, :-1] += gy
    diag[:, 1:] += gy
    face = np.zeros(nx)
    face[:-1] += dx / 2
    face[1:] += dx / 2
    diag[:, 0] += H_CONV * face
    diag[:, -1] += H_CONV * face
    inv, d = [], []
    for i in range(nx):
        A = np.diag(diag[i]) - np.diag(gy[i], 1) - np.diag(gy[i], -1)
        rhs = src[i].copy()
        if i:
            B = -gx[i - 1]
            A -= B[:, None] * inv[-1] * B[None, :]
            rhs -= B * d[-1]
        inv.append(np.linalg.inv(A))
        d.append(inv[-1] @ rhs)
    t = d[-1]
    peak = t.max()
    for i in range(nx - 2, -1, -1):
        t = d[i] - inv[i] @ (-gx[i] * t)
        peak = max(peak, t.max())
    return float(peak)


def main():
    print('current at the maximum: %.2f A rms' % I)
    for w in (0.34, 0.40, 0.50):
        for f in (1.8e6, 54e6):
            r = resistance(w, f)
            p = I ** 2 * r
            ieq = I * np.sqrt(r / resistance(w, 1.8e6))
            print('w %.2f mm  %4.1f MHz  R %.2f ohm/m  P %.1f W/m  |  IPC-2152 fit %.0f K bare, %.0f K with plane'
                  '  |  2-D conduction %.1f K' % (w, f / 1e6, r, p, ipc2152(w, ieq), 0.5 * ipc2152(w, ieq),
                                                  conduction(w, p)))


if __name__ == '__main__':
    main()
