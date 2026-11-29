"""Scarica le fonti ufficiali elencate in sources.json e le salva in sources/.

Per ogni fonte prova i candidati in ordine, accetta il primo che risponde 200
con un contenuto plausibile (non una pagina di blocco/challenge), e registra
URL, data, dimensione e SHA-256 in sources/MANIFEST.json. Dove possibile
produce anche una versione .txt per la consultazione e la ricerca.
"""
import hashlib, json, os, subprocess, sys, time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sources")
os.makedirs(OUT, exist_ok=True)

BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.5",
}
MIN_BYTES = {".html": 50_000, ".pdf": 100_000}


def plausible(path_ext, resp, min_bytes=None):
    body = resp.content
    if path_ext == ".bin":
        return (resp.status_code == 200 and len(body) >= (min_bytes or 1000)), f"status {resp.status_code}, {len(body)} byte"
    if resp.status_code != 200:
        return False, f"status {resp.status_code}"
    if path_ext == ".pdf" and not body.startswith(b"%PDF"):
        return False, "non e' un PDF"
    if len(body) < (min_bytes or MIN_BYTES.get(path_ext, 1_000)):
        return False, f"troppo piccolo ({len(body)} byte)"
    lowered = body[:5000].lower()
    if b"challenge" in lowered or b"captcha" in lowered or b"access denied" in lowered:
        return False, "pagina di challenge/blocco"
    return True, "ok"


def to_text(path, ext):
    txt_path = os.path.splitext(path)[0] + ".txt"
    if ext == ".html":
        soup = BeautifulSoup(open(path, "rb").read(), "html.parser")
        for t in soup(["script", "style"]):
            t.decompose()
        text = soup.get_text("\n")
        text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        open(txt_path, "w", encoding="utf-8").write(text)
        return txt_path
    if ext == ".pdf":
        try:
            r = subprocess.run(["pdftotext", "-layout", path, txt_path], capture_output=True)
        except FileNotFoundError:
            return None
        return txt_path if r.returncode == 0 else None
    return None


def main():
    sources = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf-8"))
    manifest_path = os.path.join(OUT, "MANIFEST.json")
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    failures = 0
    for s in sources:
        ext = os.path.splitext(s["file"])[1]
        dest = os.path.join(OUT, s["file"])
        entry = {"title": s["title"], "attempts": []}
        ok_resp = None
        for cand in s["candidates"]:
            headers = dict(BASE_HEADERS)
            headers.update(cand.get("headers", {}))
            resp, ok, why = None, False, "non tentato"
            for attempt in range(4):  # il WAF di EUR-Lex risponde a volte 202: si riprova
                try:
                    resp = requests.get(cand["url"], headers=headers, timeout=90, allow_redirects=True)
                    ok, why = plausible(ext, resp, s.get("min_bytes"))
                except Exception as e:  # rete, timeout
                    resp, ok, why = None, False, f"errore: {e}"
                if ok or (resp is not None and resp.status_code not in (202, 429, 500, 502, 503)):
                    break
                time.sleep(6)
            entry["attempts"].append({"url": cand["url"], "result": why})
            print(s["id"], cand["url"], why, flush=True)
            if ok:
                ok_resp = (cand["url"], resp)
                break
            time.sleep(2)
        if ok_resp:
            url, resp = ok_resp
            open(dest, "wb").write(resp.content)
            txt = to_text(dest, ext)
            entry.update({
                "content_type": resp.headers.get("Content-Type"),
                "file": s["file"],
                "text_file": os.path.basename(txt) if txt else None,
                "source_url": url,
                "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "bytes": len(resp.content),
                "sha256": hashlib.sha256(resp.content).hexdigest(),
            })
        elif os.path.exists(dest) and manifest.get(s["id"], {}).get("file"):
            entry = manifest[s["id"]]  # nuovo tentativo fallito: si conserva la copia precedente
            entry.setdefault("attempts_last_failed", [a for a in entry.get("attempts", [])])
        elif os.path.exists(dest):
            data = open(dest, "rb").read()
            entry.update({"file": s["file"], "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                          "note": "copia gia' presente nel repository; manifest ricostruito"})
        else:
            entry["file"] = None
            failures += 1
        manifest[s["id"]] = entry
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"fatto: {len(sources) - failures}/{len(sources)} fonti scaricate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
