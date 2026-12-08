#!/usr/bin/env python3
"""Look up LCSC numbers for the Lite BOM on the jlcsearch community API.

Prints the candidates for each query; nothing is written to the design.  A number
goes into lite_sch_gen.py only when MPN and package match exactly.

    python3 kicad/tools/lite_lcsc_lookup.py QUERY [QUERY ...]

An argument of the form Cnnnn reads the LCSC product page of that number instead.
"""
import json
import re
import sys
import urllib.parse
import urllib.request


def product_page(code):
    req = urllib.request.Request(f"https://www.lcsc.com/product-detail/{code}.html",
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        html = r.read().decode("utf-8", "replace")
    out = {}
    for key in ("productModel", "brandNameEn", "encapStandard", "productIntroEn", "productDescEn", "stockNumber"):
        m = re.search(f'"{key}":"?([^",}}]+)', html)
        out[key] = m.group(1) if m else None
    m = re.search(r"<title>([^<]+)</title>", html)
    out["title"] = m.group(1) if m else None
    return out


for query in sys.argv[1:]:
    if re.fullmatch(r"C\d+", query):
        try:
            print(query, product_page(query))
        except Exception as e:
            print(f"{query}: FAILED {e}")
        continue
    url = "https://jlcsearch.tscircuit.com/api/search?" + urllib.parse.urlencode({"q": query, "limit": 5})
    req = urllib.request.Request(url, headers={"User-Agent": "bom-lookup"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            found = json.load(r)["components"]
    except Exception as e:  # report and go on with the next query
        print(f"{query}: FAILED {e}")
        continue
    print(f"{query}:" + ("" if found else " no match"))
    for c in found:
        print(f"    C{c['lcsc']}  {c['mfr']}  {c['package']}  stock {c['stock']}  basic {c.get('is_basic')}")
