"""Einfache Textdatei -> eigenständige Mitsing-Seite im Weihnachts-Design (design.py).

Aufruf:
    python scripts/liedtexte/text-to-html.py scripts/liedtexte/kirche2go.txt public/kirche2go.html

Format der Textdatei:
    # Seitentitel
    > Untertitel                    (klein unter dem Titel)
    ## Lied | Titel                 (neuer Abschnitt: kleine Überschrift | Titel)
    1.                              (Zeile nur mit "1." / "1. Strophe" / "Refrain:" = Beschriftung)
    Textzeile
    Textzeile
                                    (Leerzeile = neuer Block)
    [Refrain]                       (Hinweis "↻ Refrain")
    ^12 Text                        (^12 = hochgestellte Versnummer)
    // Kommentar                    (wird ignoriert)
Steht irgendwo "TODO", warnt das Skript (Seite noch nicht fertig).
"""

import importlib.util
import os
import re
import sys

_spec = importlib.util.spec_from_file_location(
    "design", os.path.join(os.path.dirname(os.path.abspath(__file__)), "design.py"))
design = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(design)


def parse(text: str):
    title, subtitle, items = "", "", []
    block = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.startswith("//"):
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            continue
        if line.startswith("> "):
            subtitle = line[2:].strip()
            continue
        if line.startswith("## "):
            kicker, _, t = line[3:].partition("|")
            items.append({"nr": len(items) + 1, "kicker": kicker.strip() if t else "",
                          "title": (t or kicker).strip(), "blocks": []})
            block = None
            continue
        if not items:
            continue
        cur = items[-1]["blocks"]
        if not line.strip():
            block = None
            continue
        s = line.strip()
        if s == "[Refrain]":
            cur.append({"label": "Refrain", "repeat": True, "lines": []})
            block = None
            continue
        if block is None:
            block = {"lines": []}
            cur.append(block)
            m = re.fullmatch(r"(\d+)\.(?:\s*Strophe:?)?", s)
            if m:
                block["label"] = f"{m.group(1)}."
                continue
            if re.fullmatch(r"Refrain:?", s):
                block["label"] = "Refrain"
                continue
        block["lines"].append(s)
    return title, subtitle, items


def main(src: str, dst: str):
    text = open(src, encoding="utf-8").read()
    title, subtitle, items = parse(text)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(design.render_html(title, items, subtitle or "Zum Mitsingen"))
    for it in items:
        print(it["nr"], it["kicker"], "|", it["title"], "|", len(it["blocks"]), "Blöcke")
    if "TODO" in text:
        print("ACHTUNG: Die Textdatei enthält noch TODO-Stellen.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
