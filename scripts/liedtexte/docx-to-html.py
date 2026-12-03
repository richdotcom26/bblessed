"""Liedblatt (Word-docx) -> eigenstaendige, neutrale Mitsing-Seite (eine HTML-Datei).

Aufruf:
    python scripts/liedtexte/docx-to-html.py "<pfad>/Kinderlieder.docx" public/2026-kinderlieder.html ["Seitentitel"]

Erkennung:
  - Ein Lied beginnt mit einer Absatzzeile "N.<Tab>Titel", deren Titel in TITLES steht
    (Strophennummern sehen im docx genauso aus, daher die feste Titelliste).
  - "Ref.:", "Ref:.", "Refrain:" bzw. "1." am Zeilenanfang beginnen einen neuen Block.
  - Ein Refrain-Label, nachdem der Refrain schon einmal ausgeschrieben wurde, wird zum
    Wiederholungshinweis (repeat).
  - Leerzeilen beenden einen Block; ein unbeschrifteter Block direkt nach dem ersten
    Refrain gehoert noch zum Refrain (z. B. "Es schneit").
  - Tabulatoren mitten in der Zeile (Ruf/Antwort) werden zu " – ".
Die HTML-Datei liegt in public/ und hat keinen Bezug zur Band-Seite (kein Layout,
kein Logo, noindex). Kleine Korrekturen gern direkt in der HTML-Datei.
"""

import importlib.util
import os
import re
import sys
import zipfile

TITLES = {
    1: "Mach die Türen auf",
    2: "Dicke rote Kerzen",
    3: "Kling, Glöckchen, klingelingeling",
    4: "Schneeflöckchen, Weißröckchen",
    5: "In der Weihnachtsbäckerei",
    6: "Es schneit",
    7: "O Tannenbaum",
}

# Traditionell (gemeinfrei, Ernst Anschütz 1824) – im docx uneinheitlich umbrochen.
OVERRIDES = {
    7: [
        {"label": "1.", "lines": ["O Tannenbaum, o Tannenbaum,", "wie treu sind deine Blätter!",
                                  "Du grünst nicht nur zur Sommerzeit,", "nein, auch im Winter, wenn es schneit.",
                                  "O Tannenbaum, o Tannenbaum,", "wie treu sind deine Blätter!"]},
        {"label": "2.", "lines": ["O Tannenbaum, o Tannenbaum,", "du kannst mir sehr gefallen!",
                                  "Wie oft hat nicht zur Weihnachtszeit", "ein Baum von dir mich hoch erfreut!",
                                  "O Tannenbaum, o Tannenbaum,", "du kannst mir sehr gefallen!"]},
        {"label": "3.", "lines": ["O Tannenbaum, o Tannenbaum,", "dein Kleid will mich was lehren:",
                                  "Die Hoffnung und Beständigkeit", "gibt Mut und Kraft zu jeder Zeit.",
                                  "O Tannenbaum, o Tannenbaum,", "dein Kleid will mich was lehren!"]},
    ],
}

PAGE_TITLE = "Lieder für die Glühweinbude"

# Design (CSS, Grafiken, HTML) liegt in design.py, gemeinsam mit anderen Seiten.
_spec = importlib.util.spec_from_file_location(
    "design", os.path.join(os.path.dirname(os.path.abspath(__file__)), "design.py"))
design = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(design)
render_html = design.render_html


LABEL_RE = re.compile(r"^(?:(Ref(?:rain)?)\s*[.:]+|(\d+)\.)\s*(.*)$")


def paragraphs(xml: str):
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        out = ""
        for m in re.finditer(r"<w:t(?: [^>]*)?>([^<]*)</w:t>|<w:br/>|<w:tab/>", p):
            if m.group(1) is not None:
                out += m.group(1)
            elif "br" in m.group(0):
                out += "\n"
            else:
                out += "\t"
        out = (out.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
               .replace("&quot;", '"').replace("&apos;", "'"))
        yield out


def clean(line: str) -> str:
    line = line.strip()
    line = re.sub(r"\s*\t+\s*", " – ", line)
    return re.sub(r" {2,}", " ", line).strip()


def main(src: str, dst: str, title: str = PAGE_TITLE):
    with zipfile.ZipFile(src) as z:
        xml = z.read("word/document.xml").decode("utf-8")

    title_by_text = {t: n for n, t in TITLES.items()}
    songs: dict[int, list[dict]] = {}
    cur = None  # Liste der Bloecke des aktuellen Lieds
    block = None

    def end_block():
        nonlocal block
        block = None

    for para in paragraphs(xml):
        m = re.match(r"^\s*(\d+)\.\s*(.+?)\s*$", para.replace("\t", " "))
        if m and m.group(2) in title_by_text and int(m.group(1)) == title_by_text[m.group(2)]:
            cur = songs.setdefault(int(m.group(1)), [])
            end_block()
            continue
        if cur is None:
            continue
        if not para.strip():
            end_block()
            continue
        for raw in para.split("\n"):
            if not raw.strip():
                continue
            lm = LABEL_RE.match(raw.strip())
            if lm:
                rest = clean(lm.group(3))
                if lm.group(1):
                    has_refrain = any(b.get("label") == "Refrain" and not b.get("repeat") for b in cur)
                    if has_refrain:
                        block = {"label": "Refrain", "repeat": True, "lines": []}
                        cur.append(block)
                        block = None  # Folgezeilen gehoeren nicht zum Hinweis
                        continue
                    block = {"label": "Refrain", "lines": []}
                else:
                    block = {"label": f"{lm.group(2)}.", "lines": []}
                cur.append(block)
                if rest:
                    block["lines"].append(rest)
                continue
            text = clean(raw)
            if not text:
                continue
            if block is None:
                prev = cur[-1] if cur else None
                if prev and prev.get("label") == "Refrain" and not prev.get("repeat") \
                        and sum(1 for b in cur if b.get("label") == "Refrain") == 1 and prev is cur[-1] \
                        and not prev.get("_cont"):
                    prev["lines"].append("")  # Absatz innerhalb des Refrains
                    prev["_cont"] = True
                    block = prev
                else:
                    block = {"lines": []}
                    cur.append(block)
            block["lines"].append(text)

    result = []
    for n in sorted(TITLES):
        blocks = OVERRIDES.get(n) or [
            {k: v for k, v in b.items() if not k.startswith("_")} for b in songs.get(n, [])
        ]
        result.append({"nr": n, "title": TITLES[n], "blocks": blocks})

    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_html(title, result))

    # Nur Struktur ausgeben (Kontrolle), keine Texte.
    for s in result:
        print(s["nr"], "|", " ".join(
            f"[{b.get('label', '-')}{'R' if b.get('repeat') else ''}:{len(b['lines'])}]" for b in s["blocks"]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
