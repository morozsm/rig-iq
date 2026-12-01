"""Post-process data/*.npz -> data/summary.json, plots/*.png, tables.md (pasted into RESULTS.md).
Two geometry families:  'lead3' = secondary stays parallel/straight 3 mm beyond the coupled section before bending away (names cap*_41, plain41)
                        'bend0' = secondary bends away (90 deg) right at the ends of the coupled section (names b0_cap*_41, b0_plain41)"""
import os, json, glob, re, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
KEYF = [144, 148, 222, 420, 435, 450]
db = lambda x: 20 * np.log10(np.abs(x) + 1e-30)
BANDS = lambda f: ((f >= 144) & (f <= 148)) | ((f >= 420) & (f <= 450))
COND_DB = {144: 0.034, 450: 0.0717}   # QS-model conductor loss of the 41 mm coupler (key_numbers.json P_cond / P_in)

def load(name):
    p = os.path.join(HERE, 'data', name + '.npz')
    if not os.path.exists(p): return None
    d = np.load(p, allow_pickle=True)
    return dict(name=name, f=d['f'] / 1e6, S=d['S'], Cc=float(d['Cc_pF']), sma=float(d['sma_pF']), L=float(d['L']), through=bool(d['through']))

def val(c, fm, j): return db(c['S'][int(np.argmin(abs(c['f'] - fm))), j])
def Dcurve(c): return db(c['S'][:, 2]) - db(c['S'][:, 3])
def cond_loss(fm): return COND_DB[144] * (fm / 144.0) ** (np.log(COND_DB[450] / COND_DB[144]) / np.log(450 / 144))

def summary(c):
    f = c['f']; four = c['S'].shape[1] > 3
    D = Dcurve(c) if four else np.zeros_like(f); b = BANDS(f)
    o = dict(Dmin_bands=float(D[b].min()), Dmin_2m=float(D[(f >= 144) & (f <= 148)].min()), Dmin_70=float(D[(f >= 420) & (f <= 450)].min()))
    for fm in KEYF + [100, 300, 500]:
        i = int(np.argmin(abs(f - fm)))
        o[str(fm)] = dict(S11=float(db(c['S'][i, 0])), S21=float(db(c['S'][i, 1])), S31=float(db(c['S'][i, 2])) if four else None,
                          S41=float(db(c['S'][i, 3])) if four else None, D=float(D[i]) if four else None)
    return o

def shade(ax):
    ax.axvspan(144, 148, color='y', alpha=.25); ax.axvspan(420, 450, color='y', alpha=.25); ax.grid(True, alpha=.3); ax.set_xlabel('MHz')

def family_plots(tag, title, cap, plains, ref, C, qs):
    cmap = plt.cm.viridis(np.linspace(0, 0.9, max(len(cap), 1)))
    big = lambda c: abs(c['Cc'] - 0.1) < 1e-9 or abs(c['Cc'] - 0.2) < 1e-9 or abs(c['Cc'] - 0.3) < 1e-9
    P = lambda n: os.path.join(HERE, 'plots', f'{tag}_{n}.png')
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for k, (n, c) in enumerate(cap.items()):
        for a, j in ((ax[0], 2), (ax[1], 3)):
            a.plot(c['f'], db(c['S'][:, j]), color=cmap[k], lw=2.0 if big(c) else 0.8, label=f"C = {c['Cc']:g} pF")
    for n, st in plains:
        if n in C:
            for a, j in ((ax[0], 2), (ax[1], 3)): a.plot(C[n]['f'], db(C[n]['S'][:, j]), st, label=f"plain {C[n]['L']:g} mm")
    ax[0].set_title(f'Coupling |S31| - {title}'); ax[1].set_title('Isolation |S41|'); ax[0].set_ylabel('dB')
    ax[0].axhline(-30, color='gray', ls=':'); ax[0].axhline(-18, color='r', ls=':')
    for a in ax: shade(a); a.legend(fontsize=7, ncol=2)
    plt.tight_layout(); plt.savefig(P('coupling_isolation'), dpi=110); plt.close()
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for k, (n, c) in enumerate(cap.items()): ax[0].plot(c['f'], Dcurve(c), color=cmap[k], lw=2.0 if big(c) else 0.8, label=f"C = {c['Cc']:g} pF")
    for n, st in plains:
        if n in C: ax[0].plot(C[n]['f'], Dcurve(C[n]), st, label=f"plain {C[n]['L']:g} mm")
    if qs:
        for cc_, col in (('0.1', 'C0'), ('0.2', 'C3'), ('0.3', 'C2')): ax[0].plot(KEYF, [v[2] for v in qs[cc_]], 'x', color=col, ms=7, mew=2, label=f'quasi-static, {cc_} pF')
    ax[0].set_title(f'Directivity |S41|-|S31| [dB] - {title}'); ax[0].set_ylabel('dB'); ax[0].axhline(20, color='g', ls=':'); ax[0].axhline(30, color='g', ls=':'); ax[0].legend(fontsize=6, ncol=2); shade(ax[0]); ax[0].set_ylim(0, 45)
    if cap:
        cc = [c['Cc'] for c in cap.values()]; ss = [summary(c) for c in cap.values()]
        ax[1].plot(cc, [s['Dmin_bands'] for s in ss], 'o-', label='min over 144-148 & 420-450'); ax[1].plot(cc, [s['Dmin_2m'] for s in ss], 's--', label='min over 144-148'); ax[1].plot(cc, [s['Dmin_70'] for s in ss], '^--', label='min over 420-450')
        pl = [n for n, _ in plains if n in C]
        if pl: ax[1].axhline(summary(C[pl[0]])['Dmin_bands'], color='k', ls=':', label='plain, same length')
        ax[1].set_xlabel('bridging C per end [pF]'); ax[1].set_ylabel('dB'); ax[1].set_title('Worst-case directivity vs bridge C'); ax[1].grid(True, alpha=.3); ax[1].legend(fontsize=8)
    plt.tight_layout(); plt.savefig(P('directivity'), dpi=110); plt.close()
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    if ref is not None:
        ax[0].plot(ref['f'], -db(ref['S'][:, 1]), 'k', lw=2, label='through line only (same leads)'); ax[1].plot(ref['f'], -db(ref['S'][:, 0]), 'k', lw=2, label='through line only')
    for k, (n, c) in enumerate(cap.items()):
        ax[0].plot(c['f'], -db(c['S'][:, 1]), color=cmap[k], lw=2.0 if big(c) else 0.8, label=f"C = {c['Cc']:g} pF"); ax[1].plot(c['f'], -db(c['S'][:, 0]), color=cmap[k], lw=2.0 if big(c) else 0.8, label=f"C = {c['Cc']:g} pF")
    for n, st in plains:
        if n in C: ax[0].plot(C[n]['f'], -db(C[n]['S'][:, 1]), st, label=f"plain {C[n]['L']:g} mm"); ax[1].plot(C[n]['f'], -db(C[n]['S'][:, 0]), st, label=f"plain {C[n]['L']:g} mm")
    ax[0].set_title(f'Through loss -|S21| [dB] (dielectric only, PEC Cu) - {title}'); ax[1].set_title('Return loss -|S11| [dB] (port 1)'); ax[1].set_ylim(10, 60)
    for a in ax: shade(a); a.legend(fontsize=6, ncol=2)
    plt.tight_layout(); plt.savefig(P('IL_RL'), dpi=110); plt.close()

def main():
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(HERE, 'data', '*.npz')))
    C = {n: load(n) for n in names}; C = {n: c for n, c in C.items() if c is not None}
    summ = {n: summary(c) for n, c in C.items() if c['S'].shape[1] == 4}
    json.dump(summ, open(os.path.join(HERE, 'data', 'summary.json'), 'w'), indent=1)
    os.makedirs(os.path.join(HERE, 'plots'), exist_ok=True)
    qsp = os.path.join(HERE, 'data', 'qs_reference.json'); qs = json.load(open(qsp)) if os.path.exists(qsp) else None
    ref = C.get('through41')
    fam = {'lead3': (r'cap[\d.]+_41$', [('plain41', 'k--'), ('plain57', 'r--')], 'secondary straight 3 mm past the section'),
           'bend0': (r'b0_cap[\d.]+_41$', [('b0_plain41', 'k--')], 'secondary bends away at the section ends')}
    out = []
    def row(n, label):
        c = C.get(n)
        if c is None or c['S'].shape[1] < 4: return
        s = summ[n]
        out.append(f"| {label} | " + " | ".join(f"{s[str(fm)]['S31']:.1f} / {s[str(fm)]['S41']:.1f} / **{s[str(fm)]['D']:.1f}**" for fm in KEYF) + f" | {s['Dmin_bands']:.1f} |")
    def row2(n, label):
        c = C.get(n)
        if c is None: return
        s = summary(c); out.append(f"| {label} | " + " | ".join(f"{-s[str(fm)]['S21']:.3f} / {-s[str(fm)]['S11']:.1f}" for fm in KEYF) + " |")
    hdr = "| case | " + " | ".join(f"{fm} MHz" for fm in KEYF) + " | D min (144-148, 420-450) |"; sep = "|---|" + "---|" * (len(KEYF) + 1)
    for tag, (pat, plains, title) in fam.items():
        cap = {n: c for n, c in C.items() if re.match(pat, n)}; cap = dict(sorted(cap.items(), key=lambda kv: kv[1]['Cc']))
        if not cap: continue
        family_plots(tag, title, cap, plains, ref, C, qs)
        out.append(f"\n### Geometry family `{tag}`: {title}\n\nCoupling S31 / isolation S41 / directivity D (dB), ideal 50 ohm lumped ports:\n"); out.append(hdr); out.append(sep)
        for n, st in plains: row(n, f"plain, L = {C[n]['L']:g} mm" if n in C else n)
        for n, c in cap.items(): row(n, f"bridge {c['Cc']:g} pF/end, L = 41 mm")
        out.append("\nThrough loss -S21 [dB] / return loss RL [dB] (port 1 side):\n"); out.append("| case | " + " | ".join(f"{fm}" for fm in KEYF) + " |"); out.append("|---|" + "---|" * len(KEYF))
        row2('through41', 'through line only (same leads, no coupler)')
        for n, st in plains: row2(n, f"plain {C[n]['L']:g} mm" if n in C else n)
        for n, c in cap.items(): row2(n, f"bridge {c['Cc']:g} pF")
        if ref is not None:
            out.append("\nEstimated total through loss of the 41 mm coupler, IL_est = (|S21|_3D - 0.18*|S21|_through) * f/300 MHz + QS conductor loss (0.034 dB @144, 0.072 dB @450); 0.18 removes the 9 mm of leads; kappa of the 3-D model is matched to tan-delta at 300 MHz so its dielectric loss is scaled with f:\n")
            out.append("| case | 144 MHz | 222 MHz | 450 MHz |"); out.append("|---|---|---|---|")
            for n, lab in [(p, 'plain') for p, _ in plains] + [(n, f"{c['Cc']:g} pF") for n, c in cap.items() if c['Cc'] in (0.1, 0.2, 0.3)]:
                if n not in C: continue
                vals = [f"{(-val(C[n], fm, 1) - 0.18 * -val(ref, fm, 1)) * fm / 300.0 + cond_loss(fm):.3f}" for fm in (144, 222, 450)]
                out.append(f"| {lab} | " + " | ".join(vals) + " |")
            out.append("| quasi-static model (0.2 pF, 41.2 mm) | 0.054 | - | 0.154 |")
    # SMA
    smas = sorted(n for n in C if 'sma' in n and not n.startswith('through'))
    if smas:
        out.append("\n### SMA edge-launch approximation (shunt C at both main-line connector reference planes)\n"); out.append(hdr); out.append(sep)
        for n in smas:
            if C[n]['S'].shape[1] == 4: row(n, n)
        out.append("\n-S21 / RL [dB]:\n"); out.append("| case | " + " | ".join(f"{fm}" for fm in KEYF) + " |"); out.append("|---|" + "---|" * len(KEYF))
        for n in smas + ['through41_sma0.4']: row2(n, n)
    dg = sorted(n for n in C if n.startswith('diag'))
    if dg:
        out.append("\n### Diagnostics at C = 0.2 pF (lead3 family)\n"); out.append(hdr); out.append(sep)
        row('cap0.2_41', 'reference (ny=6, nz=6, hx=1.0, yp=-8, lead=3)')
        for n in dg: row(n, n)
    open(os.path.join(HERE, 'tables.md'), 'w').write("\n".join(out) + "\n")
    print("\n".join(out))
    # SMA plots, one per family (C = 0.2 pF)
    for pre, tag in (('', 'lead3'), ('b0_', 'bend0')):
        capb = sorted(n for n in C if re.match(pre + r'cap[\d.]+_sma', n)); base = pre + 'cap0.2_41'
        if not capb or base not in C: continue
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.5)); c0 = C[base]
        ax[0].plot(c0['f'], Dcurve(c0), 'k', lw=2, label='ideal ports'); ax[1].plot(c0['f'], -db(c0['S'][:, 0]), 'k', lw=2, label='ideal ports'); ax[2].plot(c0['f'], -db(c0['S'][:, 1]), 'k', lw=2, label='ideal ports')
        for n in capb:
            c = C[n]; lab = f"+ launch shunt {c['sma']:g} pF"; ax[0].plot(c['f'], Dcurve(c), label=lab); ax[1].plot(c['f'], -db(c['S'][:, 0]), label=lab); ax[2].plot(c['f'], -db(c['S'][:, 1]), label=lab)
        ax[1].plot(ref['f'], -db(ref['S'][:, 0]), 'k:', label='through line, ideal ports')
        ax[0].set_title(f'Directivity, 0.2 pF bridge, SMA-pad approximation ({tag})'); ax[1].set_title('Return loss -|S11|'); ax[2].set_title('Through loss -|S21|'); ax[0].set_ylim(0, 45); ax[1].set_ylim(10, 50)
        for a_ in ax: shade(a_); a_.legend(fontsize=7)
        plt.tight_layout(); plt.savefig(os.path.join(HERE, 'plots', f'sma_approx_{tag}.png'), dpi=110); plt.close()

if __name__ == '__main__':
    main()
