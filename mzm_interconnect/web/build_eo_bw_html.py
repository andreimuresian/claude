"""Build the standalone EO BW tuning page: web/EO_BW_tuning.html (one file, works offline).

Inlines the core (eo_bw_core.js), the default touchstones (Lisboa 6LS0001 median D1/D2 lines, MACOM MAOM-25407
driver) and the default mask (chain.DEFAULT_MASK) into eo_bw_tuning.template.html.
Check the core against the Python engine with check_core.js (see its header)."""
import json
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(H))
sys.path.insert(0, ROOT)


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def main():
    from mzm_interconnect.chain import DEFAULT_MASK
    mask = {"name": DEFAULT_MASK["name"], "lower": [[float(a), float(b)] for a, b in DEFAULT_MASK["lower"]],
            "upper": [[float(a), float(b)] for a, b in DEFAULT_MASK["upper"]]}
    avg = os.path.join(ROOT, "docs", "measurements", "Lisboa v0", "average")
    comp = os.path.join(ROOT, "docs", "measurements", "rf_chain_components")
    page = read(H, "eo_bw_tuning.template.html")
    core = read(H, "eo_bw_core.js")
    for key, text in (("/*__CORE__*/", core),
                      ("/*__D1__*/", read(avg, "Lisboa_6LS0001_D1_median.s2p")),
                      ("/*__D2__*/", read(avg, "Lisboa_6LS0001_D2_median.s2p")),
                      ("/*__MACOM__*/", read(comp, "MAOM_25407_MaxGain_MaxPeaking_T90C.s4p")),
                      ("/*__MASK__*/null", json.dumps(mask))):
        assert key in page, key
        assert "</script" not in text.lower(), key
        page = page.replace(key, text)
    out = os.path.join(H, "EO_BW_tuning.html")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print(f"written {out} ({os.path.getsize(out) / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
