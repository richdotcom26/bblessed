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

import base64
import html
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

RED, GREEN, GOLD = "#b3261e", "#1f6b3d", "#c9a227"
BAUBLES = [RED, GOLD, GREEN, "#2f5f9e", "#8e1b4f"]

# Zierschrift "Great Vibes" (SIL Open Font License 1.1, via @fontsource) – wird
# eingebettet, damit die Seite eine einzige Datei bleibt und nichts von Google lädt.
FONT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "great-vibes-latin-400.woff2")

CSS = """
@font-face{font-family:"Great Vibes";src:url(data:font/woff2;base64,__FONT__) format("woff2");font-display:swap}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:#fff;color:#222;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;line-height:1.55}
main{max-width:40rem;margin:0 auto;padding:0 1rem 4rem;font-size:calc(1rem * var(--s,1.15))}
.script{font-family:"Great Vibes",cursive;font-weight:400;letter-spacing:0}
header{text-align:center;padding-top:.5rem}
header .girlande{display:block;width:calc(100% + 2rem);margin:0 -1rem;height:auto}
header .baum{display:block;width:8.5rem;height:auto;margin:.25rem auto 0}
h1{font-size:2.9em;line-height:1.05;margin:.4rem 0 .2rem;color:#b3261e}
.unter{margin:0 0 1.5rem;font-size:.7em;letter-spacing:.3em;text-transform:uppercase;color:#1f6b3d;font-weight:600}
.toc{list-style:none;margin:0;padding:0;display:grid;gap:.5rem;text-align:left}
@media(min-width:40rem){.toc{grid-template-columns:1fr 1fr}}
.toc a{display:flex;align-items:center;gap:.75rem;padding:.7rem 1rem;border:1px solid #e2d6b8;border-radius:.7rem;color:inherit;text-decoration:none;font-size:.9em;background:#fffdf7}
.toc a:active,.toc a:hover{border-color:#1f6b3d;background:#f4faf5}
.toc svg{flex:0 0 auto;width:1.1em;height:1.6em}
.nr{color:#b3261e;font-weight:700}
.bar{position:sticky;top:0;z-index:5;display:flex;justify-content:flex-end;gap:.5rem;margin:1rem -1rem 0;padding:.5rem 1rem;background:rgba(255,255,255,.92);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.bar button{width:2.75rem;height:2.75rem;border:1px solid #d8c9a3;border-radius:50%;background:#fff;color:#1f6b3d;font:700 1rem system-ui,sans-serif;cursor:pointer}
.bar button:disabled{opacity:.3}
.deko{display:block;width:100%;max-width:22rem;height:auto;margin:2.5rem auto .5rem}
section{scroll-margin-top:4rem}
h2{font-size:2.3em;line-height:1.1;margin:0 0 1rem;color:#1f6b3d;text-align:center}
h2 .nr{font-family:system-ui,sans-serif;font-size:.45em;vertical-align:.35em;margin-right:.35em}
.b{display:flex;gap:.6rem;margin:0 0 1.2rem}
.l{flex:0 0 1.6em;color:#1f6b3d;font-weight:700}
.b p{margin:0;padding-left:1.2em;text-indent:-1.2em}
.gap{height:.7em}
.ref{border-left:3px solid #b3261e;padding:.1rem 0 .1rem .75rem;background:linear-gradient(90deg,#fdf3f2,transparent)}
.ref .tag,.rep{font-size:.7em;letter-spacing:.15em;text-transform:uppercase;color:#b3261e;font-weight:700}
.ref .tag{display:block;margin-bottom:.2rem}
.rep{margin:0 0 1.2rem;font-style:italic}
.top{display:inline-block;font-size:.75em;color:#999;text-decoration:none;margin-top:.25rem}
footer{text-align:center;margin-top:3rem}
footer p{font-size:2.4em;color:#b3261e;margin:.2rem 0 0}
footer svg{width:4.5rem;height:auto}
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

# Wiederverwendbare Grafiken (selbst gezeichnet).
SYMBOLS = f"""<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="kugel" viewBox="0 0 30 40">
<rect x="11" y="0" width="8" height="5" rx="1" fill="{GOLD}"/>
<circle cx="15" cy="23" r="13" fill="currentColor"/>
<path d="M3.5 21 Q15 27 26.5 21" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="1.6"/>
<path d="M3 25.5 Q15 31.5 27 25.5" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1"/>
<ellipse cx="9.5" cy="17.5" rx="3" ry="4.5" fill="#fff" fill-opacity=".5" transform="rotate(25 9.5 17.5)"/>
</symbol>
<symbol id="stern" viewBox="0 0 20 20">
<path d="M10 1 12.6 7 19 7.4 14 11.6 15.6 18 10 14.5 4.4 18 6 11.6 1 7.4 7.4 7Z" fill="{GOLD}"/>
</symbol>
</svg>"""


def baum_svg(cls: str) -> str:
    kugeln = [(52, 50, RED), (69, 62, GOLD), (44, 78, GOLD), (74, 86, RED), (60, 76, "#2f5f9e"),
              (36, 106, RED), (56, 104, GOLD), (84, 108, "#2f5f9e"), (68, 46, "#2f5f9e")]
    balls = "".join(f'<circle cx="{x}" cy="{y}" r="4.2" fill="{c}"/>'
                    f'<circle cx="{x - 1.4}" cy="{y - 1.4}" r="1.2" fill="#fff" fill-opacity=".6"/>'
                    for x, y, c in kugeln)
    return (f'<svg class="{cls}" viewBox="0 0 120 142" aria-hidden="true">'
            f'<rect x="52" y="118" width="16" height="16" rx="2" fill="#7a4a2a"/>'
            f'<path d="M60 22 84 56H73L96 86H80L106 120H14L40 86H24L47 56H36Z" fill="{GREEN}"/>'
            f'<path d="M40 58Q60 68 80 56M30 88Q62 98 90 84M22 120" fill="none" stroke="{GOLD}" '
            f'stroke-width="1.6" stroke-dasharray="1 3.2" stroke-linecap="round"/>'
            f'{balls}<use href="#stern" x="48" y="4" width="24" height="24"/></svg>')


def girlande_svg() -> str:
    # Tannengirlande mit hängenden Kugeln über die ganze Breite.
    out = ['<svg class="girlande" viewBox="0 0 400 82" preserveAspectRatio="xMidYMin meet" aria-hidden="true">',
           f'<path d="M-5 6Q100 30 200 10T405 6" fill="none" stroke="{GREEN}" stroke-width="7" stroke-linecap="round"/>',
           f'<path d="M-5 6Q100 30 200 10T405 6" fill="none" stroke="#2e8a52" stroke-width="3" '
           f'stroke-dasharray="2 5" stroke-linecap="round"/>']
    for k, (x, y, h) in enumerate([(30, 14, 18), (95, 22, 32), (160, 16, 14), (240, 12, 30), (310, 12, 16), (370, 8, 26)]):
        c = BAUBLES[k % len(BAUBLES)]
        out.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + h}" stroke="{GOLD}" stroke-width="1"/>')
        out.append(f'<use href="#kugel" x="{x - 9}" y="{y + h}" width="18" height="24" style="color:{c}"/>')
    out.append("</svg>")
    return "".join(out)


def deko_svg(i: int) -> str:
    # Trenner zwischen den Liedern: Zweig mit drei Kugeln und Sternen, Farben je Lied versetzt.
    cs = [BAUBLES[(i + k) % len(BAUBLES)] for k in range(3)]
    return ('<svg class="deko" viewBox="0 0 240 64" aria-hidden="true">'
            f'<path d="M20 10Q120 26 220 10" fill="none" stroke="{GREEN}" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M20 10Q120 26 220 10" fill="none" stroke="#2e8a52" stroke-width="2" stroke-dasharray="2 4" stroke-linecap="round"/>'
            f'<line x1="75" y1="15" x2="75" y2="24" stroke="{GOLD}"/><line x1="120" y1="18" x2="120" y2="34" stroke="{GOLD}"/>'
            f'<line x1="165" y1="15" x2="165" y2="24" stroke="{GOLD}"/>'
            f'<use href="#kugel" x="64" y="24" width="22" height="30" style="color:{cs[0]}"/>'
            f'<use href="#kugel" x="107" y="34" width="26" height="30" style="color:{cs[1]}"/>'
            f'<use href="#kugel" x="154" y="24" width="22" height="30" style="color:{cs[2]}"/>'
            '<use href="#stern" x="24" y="22" width="14" height="14"/><use href="#stern" x="202" y="22" width="14" height="14"/>'
            '</svg>')


def render_html(title: str, songs: list[dict]) -> str:
    e = html.escape
    with open(FONT_FILE, "rb") as f:
        font = base64.b64encode(f.read()).decode("ascii")
    out = [
        "<!doctype html>",
        '<html lang="de">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="robots" content="noindex, nofollow">',
        '<meta name="theme-color" content="#ffffff">',
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22%3E'
        '%3Ctext y=%22.9em%22 font-size=%2290%22%3E%F0%9F%8E%84%3C/text%3E%3C/svg%3E">',
        f"<title>{e(title)}</title>",
        f"<style>{CSS.strip().replace('__FONT__', font)}</style>",
        "</head>",
        "<body>",
        SYMBOLS,
        "<main>",
        f'<header id="top">{girlande_svg()}{baum_svg("baum")}',
        f'<h1 class="script">{e(title)}</h1>',
        '<p class="unter">Zum Mitsingen</p>',
        '<ol class="toc">',
    ]
    for k, s in enumerate(songs):
        c = BAUBLES[k % len(BAUBLES)]
        out.append(f'<li><a href="#lied-{s["nr"]}"><svg style="color:{c}"><use href="#kugel"/></svg>'
                   f'<span class="nr">{s["nr"]}</span>{e(s["title"])}</a></li>')
    out += ["</ol>", "</header>",
            '<div class="bar"><button id="dn" type="button" aria-label="Schrift kleiner">A−</button>'
            '<button id="up" type="button" aria-label="Schrift größer">A+</button></div>']
    for k, s in enumerate(songs):
        out.append(f'<section id="lied-{s["nr"]}">')
        out.append(deko_svg(k))
        out.append(f'<h2 class="script"><span class="nr">{s["nr"]}.</span>{e(s["title"])}</h2>')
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
    out += [f'<footer>{deko_svg(len(songs))}<p class="script">Frohe Weihnachten!</p></footer>',
            "</main>", f"<script>{JS.strip()}</script>", "</body>", "</html>", ""]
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
