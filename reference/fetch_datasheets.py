#!/usr/bin/env python3
"""Download the datasheets of the parts rig-iq uses into reference/.

LCSC parts: the datasheet LCSC links for that exact C-number (the part JLC places).
Other parts: the manufacturer's URL. Every file is checked to start with %PDF.
Re-run to refresh; existing files are kept unless --force is given.
"""
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 Chrome/128 Safari/537.36"
ROOT = Path(__file__).resolve().parent

# (subdir, file stem, LCSC C-number or None, direct URL or None, note)
PARTS = [
    # --- v1 board (docs/bom.md) ---
    ("v1", "PE42540_SP4T-switch", "C17553633", None, "U1"),
    ("v1", "MCP6561_comparator", "C144221", None, "U10"),
    ("v1", "CH32X035_datasheet", "C56121189", None, "U30"),
    ("v1", "USBLC6-2SC6_usb-esd", "C7519", None, "U31"),
    ("v1", "TPS7A2033_ldo", "C2862740", None, "U20"),
    ("v1", "XC6206P332MR_ldo-alt", "C5446", None, "U20 alternative"),
    ("v1", "BAV99_diode", "C2500", None, "D1-D4"),
    ("v1", "BAT54S_schottky", "C47546", None, "D5"),
    ("v1", "BAT54C_schottky", "C2135", None, "D11"),
    ("v1", "1N5711W_schottky", "C154843", None, "D10"),
    ("v1", "SMF5.0A_tvs", "C193402", None, "D20"),
    ("v1", "R-2512-200R-1W", "C25474", None, "R1-R4"),
    ("v1", "BWSMA-KE-P001_sma", "C496550", None, "J1-J4"),
    ("v1", "TYPE-C-31-M-12_usb-c", "C165948", None, "J6"),
    ("v1", "tactile-switch_boot", "C221895", None, "SW1"),
    # --- v2 SDR receiver candidates (claude/rig-iq-sdr-options.md) ---
    ("sdr-v2", "ADC3544_14b-125MSPS", None, "https://www.ti.com/lit/ds/symlink/adc3544.pdf", "ADC, option B"),
    ("sdr-v2", "ADC354x_14b-10-65MSPS", None, "https://www.ti.com/lit/ds/symlink/adc3543.pdf", "ADC3543 sibling"),
    ("sdr-v2", "CH32V307_datasheet", "C2943979", None, "MCU, DVP + USB HS"),
    ("sdr-v2", "MS5351M_clock-gen", "C1509083", None, "LO, option A"),
    ("sdr-v2", "PCM1808_audio-adc", "C55513", None, "I/Q ADC, option A"),
    ("sdr-v2", "iCE40UP5K_fpga", "C2678152", None, "glue, option B2"),
    ("sdr-v2", "FT232H_usb-fifo", "C51997", None, "USB FIFO, option B2"),
    ("sdr-v2", "CTS-634-122.88MHz_xo", "C2014652", None, "ADC clock candidate"),
    ("sdr-v2", "PE4312_step-attenuator", None, "https://www.psemi.com/pdf/datasheets/pe4312ds.pdf", "front end"),
    ("sdr-v2", "CH32V30x_reference-manual", None,
     "https://radel.ru/upload/iblock/308/ep6986b5nd94bt1ktv4cuzf4qxky366s.PDF",
     "CH32FV2x_V3xRM-EN V2.2 (mirror; WCH serves it only through its web app): DVP, USBHS"),
    ("sdr-v2", "Si5351A-B_clock-gen", None,
     "https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/data-sheets/Si5351-B.pdf",
     "MS5351M is a drop-in; register-compatible"),
    ("sdr-v2", "AN619_Si5351-register-map", None,
     "https://www.skyworksinc.com/-/media/Skyworks/SL/documents/public/application-notes/AN619.pdf",
     "Si5351/MS5351M register programming"),
    # --- Lite / Lite-Wide daughterboard (kicad/rig-iq-lite) ---
    ("lite", "SN74CBTLV3253", None, "https://www.ti.com/lit/ds/symlink/sn74cbtlv3253.pdf", "U1, U1B, U2"),
    ("lite", "OPA2365", None, "https://www.ti.com/lit/ds/symlink/opa2365.pdf", "U3, U4"),
    ("lite", "TPS61023", None, "https://www.ti.com/lit/ds/symlink/tps61023.pdf", "U12"),
    ("lite", "TPS7A20", None, "https://www.ti.com/lit/ds/symlink/tps7a20.pdf", "U13, U14"),
    ("lite", "SN74AUC2G79", None, "https://www.ti.com/lit/ds/symlink/sn74auc2g79.pdf", "U8"),
    ("lite", "SN74AUC1G04", None, "https://www.ti.com/lit/ds/symlink/sn74auc1g04.pdf", "U9"),
    ("lite", "SN74LVC2G157", None, "https://www.ti.com/lit/ds/symlink/sn74lvc2g157.pdf", "rejected for U10 (single mux)"),
    ("lite", "SN74LVC1G66", None, "https://www.ti.com/lit/ds/symlink/sn74lvc1g66.pdf", "U11"),
    ("lite", "AK5552VN", "C2651617", None, "U5"),
    ("lite", "AD7380", "C578426", None, "U6"),
    ("lite", "SN74LVC157A", None, "https://www.ti.com/lit/ds/symlink/sn74lvc157a.pdf", "U10"),
    ("lite", "PCA9536", None, "https://www.ti.com/lit/ds/symlink/pca9536.pdf", "U16"),
    ("lite", "OPA2356", None, "https://www.ti.com/lit/ds/symlink/opa2356.pdf", "U3, U4 on Lite-Wide"),
    ("lite", "HSMS-286x", None, "https://www.farnell.com/datasheets/89210.pdf", "unused (old D301)"),
    ("lite", "SMS7621", "C74287", None, "D301"),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def lcsc_info(code):
    html = get(f"https://www.lcsc.com/product-detail/{code}.html").decode("utf-8", "replace")
    m = re.search(r'"pdfUrl":"(https://[^"]+\.pdf\?productCode=' + code + r')"', html)
    mpn = re.search(r'"productModel":"([^"]+)"', html)
    brand = re.search(r'"brandNameEn":"([^"]+)"', html)
    return (m.group(1) if m else None,
            mpn.group(1) if mpn else "", brand.group(1) if brand else "")


def main():
    force = "--force" in sys.argv
    index = []
    for sub, stem, code, url, note in PARTS:
        d = ROOT / sub
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{stem}.pdf"
        mpn = brand = ""
        try:
            if code:
                url, mpn, brand = lcsc_info(code)
                if not url:
                    raise RuntimeError("no pdfUrl on the LCSC page")
            if force or not path.exists():
                data = get(url)
                if not data.startswith(b"%PDF"):
                    raise RuntimeError("not a PDF")
                path.write_bytes(data)
            status = "ok"
        except Exception as e:  # keep going, report at the end
            status = f"FAILED: {e}"
        index.append(dict(dir=sub, file=path.name, lcsc=code or "", mpn=mpn, maker=brand,
                          url=url or "", note=note, status=status,
                          size=path.stat().st_size if path.exists() else 0))
        print(f"{status:8.8} {sub}/{path.name} {mpn} {brand}")
    (ROOT / "index.json").write_text(json.dumps(
        {"fetched": date.today().isoformat(), "parts": index}, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
