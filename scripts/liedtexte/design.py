"""Gemeinsames Weihnachts-Design fuer die Mitsing-Seiten (eine HTML-Datei je Seite).

render_html(title, items, subtitle) – items: [{nr, title, kicker?, blocks:[{label?, repeat?, lines}]}]
In Zeilen wird ^12 zu einer hochgestellten Versnummer.
"""

import base64
import html
import os
import re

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
h2{font-size:2.3em;line-height:1.1;margin:0 0 1rem;color:#1f6b3d}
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
.kicker{margin:0 0 .6rem;text-align:center;font-size:.7em;letter-spacing:.25em;text-transform:uppercase;color:#b3261e;font-weight:700}
.tk{display:block;font-size:.68em;letter-spacing:.15em;text-transform:uppercase;color:#1f6b3d;font-weight:700}
sup{font-size:.6em;color:#b3261e;font-weight:700;margin-right:.15em}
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


def line_html(l: str) -> str:
    return re.sub(r"\^(\d+)\s*", r"<sup>\1</sup>", html.escape(l))


def render_html(title: str, songs: list[dict], subtitle: str = "Zum Mitsingen") -> str:
    e = html.escape
    toc_label = "Liederliste" if not any(s.get("kicker") for s in songs) else "Übersicht"

    # Lieder werden für sich gezählt (Lied 1, Lied 2 …); Lesung/Gebet ohne Nummer.
    lied_nr, n = {}, 0
    for s in songs:
        if (s.get("kicker") or "Lied") == "Lied":
            n += 1
            lied_nr[s["nr"]] = n

    def kick(s):
        k = s.get("kicker") or "Lied"
        return f"{k} {lied_nr[s['nr']]}" if s["nr"] in lied_nr else k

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
        f'<p class="unter">{e(subtitle)}</p>',
        '<ol class="toc">',
    ]
    for k, s in enumerate(songs):
        c = BAUBLES[k % len(BAUBLES)]
        out.append(f'<li><a href="#lied-{s["nr"]}"><svg style="color:{c}"><use href="#kugel"/></svg>'
                   f'<span><small class="tk">{e(kick(s))}</small>{e(s["title"])}</span></a></li>')
    out += ["</ol>", "</header>",
            '<div class="bar"><button id="dn" type="button" aria-label="Schrift kleiner">A−</button>'
            '<button id="up" type="button" aria-label="Schrift größer">A+</button></div>']
    for k, s in enumerate(songs):
        out.append(f'<section id="lied-{s["nr"]}">')
        out.append(deko_svg(k))
        out.append(f'<p class="kicker">{e(kick(s))}</p>')
        out.append(f'<h2 class="script">{e(s["title"])}</h2>')
        for b in s["blocks"]:
            if b.get("repeat"):
                out.append('<p class="rep">↻ Refrain</p>')
                continue
            lines = "".join(f"<p>{line_html(l)}</p>" if l else '<div class="gap"></div>' for l in b["lines"])
            if b.get("label") == "Refrain":
                out.append(f'<div class="b"><div class="ref"><span class="tag">Refrain</span>{lines}</div></div>')
            elif b.get("label"):
                out.append(f'<div class="b"><span class="l">{e(b["label"])}</span><div>{lines}</div></div>')
            else:
                out.append(f'<div class="b"><div>{lines}</div></div>')
        out.append(f'<a class="top" href="#top">↑ {e(toc_label)}</a>')
        out.append("</section>")
    out += [f'<footer>{deko_svg(len(songs))}<p class="script">Frohe Weihnachten!</p></footer>',
            "</main>", f"<script>{JS.strip()}</script>", "</body>", "</html>", ""]
    return "\n".join(out)


