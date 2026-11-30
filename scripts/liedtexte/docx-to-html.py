"""Liedblatt (Word-docx) -> eigenstaendige, neutrale Mitsing-Seite (eine HTML-Datei).

Aufruf:
    python scripts/liedtexte/docx-to-html.py "<pfad>/Kinderlieder.docx" public/2026-kinderlieder.html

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

import html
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

CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:#fff;color:#1a1a1a;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;line-height:1.55}
main{max-width:40rem;margin:0 auto;padding:1.5rem 1rem 6rem;font-size:calc(1rem * var(--s,1.15))}
h1{font-size:1.75em;line-height:1.2;margin:.5rem 0 1.25rem}
.toc{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
@media(min-width:40rem){.toc{grid-template-columns:1fr 1fr}}
.toc a{display:flex;gap:.75rem;padding:.75rem 1rem;border:1px solid #ddd;border-radius:.6rem;color:inherit;text-decoration:none;font-size:.9em}
.toc a:active,.toc a:hover{border-color:#999;background:#f6f6f6}
.nr{color:#b3261e;font-weight:700}
.bar{position:sticky;top:0;z-index:5;display:flex;justify-content:flex-end;gap:.5rem;margin:1rem -1rem 0;padding:.5rem 1rem;background:rgba(255,255,255,.92);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.bar button{width:2.75rem;height:2.75rem;border:1px solid #ccc;border-radius:50%;background:#fff;color:#1a1a1a;font:600 1rem system-ui,sans-serif;cursor:pointer}
.bar button:disabled{opacity:.3}
section{margin-top:2.5rem;scroll-margin-top:4rem}
h2{display:flex;gap:.6rem;font-size:1.4em;line-height:1.25;margin:0 0 1rem;padding-bottom:.4rem;border-bottom:1px solid #e3e3e3}
.b{display:flex;gap:.6rem;margin:0 0 1.2rem}
.l{flex:0 0 1.6em;color:#888;font-weight:600}
.b p{margin:0;padding-left:1.2em;text-indent:-1.2em}
.gap{height:.7em}
.ref{border-left:3px solid #b3261e;padding-left:.75rem}
.ref .tag,.rep{font-size:.7em;letter-spacing:.15em;text-transform:uppercase;color:#b3261e;font-weight:600}
.ref .tag{display:block;margin-bottom:.2rem}
.rep{margin:0 0 1.2rem;font-style:italic}
.top{display:inline-block;font-size:.75em;color:#888;text-decoration:none;margin-top:.25rem}
"""

JS = """
(function(){
  var S=[1,1.15,1.3,1.5,1.75],K="liedtexte-size",i=1;
  try{var v=localStorage.getItem(K);if(v!==null&&S[+v])i=+v;}catch(e){}
  var m=document.querySelector("main"),dn=document.getElementById("dn"),up=document.getElementById("up");
  function set(n){i=Math.max(0,Math.min(S.length-1,n));m.style.setProperty("--s",S[i]);
    dn.disabled=i===0;up.disabled=i===S.length-1;try{localStorage.setItem(K,i);}catch(e){}}
  dn.onclick=function(){set(i-1)};up.onclick=function(){set(i+1)};set(i);
  // Bildschirm nicht abschalten, solange die Seite offen ist.
  if("wakeLock" in navigator){var lock=function(){if(document.visibilityState==="visible")
    navigator.wakeLock.request("screen").catch(function(){});};lock();
    document.addEventListener("visibilitychange",lock);}
})();
"""


def render_html(title: str, songs: list[dict]) -> str:
    e = html.escape
    out = [
        "<!doctype html>",
        '<html lang="de">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="robots" content="noindex, nofollow">',
        '<meta name="theme-color" content="#ffffff">',
        '<link rel="icon" href="data:,">',
        f"<title>{e(title)}</title>",
        f"<style>{CSS.strip()}</style>",
        "</head>",
        "<body>",
        "<main>",
        f'<h1 id="top">{e(title)}</h1>',
        '<ol class="toc">',
    ]
    for s in songs:
        out.append(f'<li><a href="#lied-{s["nr"]}"><span class="nr">{s["nr"]}</span>{e(s["title"])}</a></li>')
    out += ["</ol>",
            '<div class="bar"><button id="dn" type="button" aria-label="Schrift kleiner">A−</button>'
            '<button id="up" type="button" aria-label="Schrift größer">A+</button></div>']
    for s in songs:
        out.append(f'<section id="lied-{s["nr"]}">')
        out.append(f'<h2><span class="nr">{s["nr"]}.</span>{e(s["title"])}</h2>')
        for b in s["blocks"]:
            if b.get("repeat"):
                out.append('<p class="rep">↻ Refrain</p>')
                continue
            lines = "".join(f"<p>{e(l)}</p>" if l else '<div class="gap"></div>' for l in b["lines"])
            if b.get("label") == "Refrain":
                out.append(f'<div class="b"><div class="ref"><span class="tag">Refrain</span>{lines}</div></div>')
            elif b.get("label"):
                out.append(f'<div class="b"><span class="l">{e(b["label"])}</span><div>{lines}</div></div>')
            else:
                out.append(f'<div class="b"><div>{lines}</div></div>')
        out.append('<a class="top" href="#top">↑ Liederliste</a>')
        out.append("</section>")
    out += ["</main>", f"<script>{JS.strip()}</script>", "</body>", "</html>", ""]
    return "\n".join(out)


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


def main(src: str, dst: str):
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
        f.write(render_html(PAGE_TITLE, result))

    # Nur Struktur ausgeben (Kontrolle), keine Texte.
    for s in result:
        print(s["nr"], "|", " ".join(
            f"[{b.get('label', '-')}{'R' if b.get('repeat') else ''}:{len(b['lines'])}]" for b in s["blocks"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
