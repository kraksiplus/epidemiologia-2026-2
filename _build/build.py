#!/usr/bin/env python3
"""Genera el sitio de Epidemiología y Salud Pública (Certamen 2).

Lee las guías Markdown desde ../Epidemiologia/Certamenes/C2/fuentes/ y escribe
las páginas HTML en la raíz del repositorio.

Uso:
    python3 _build/build.py            # guías, índice del certamen y portada
    python3 _build/build.py --page c2-03
"""
import argparse
import html
import json
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
SRC = ROOT.parent / "Epidemiologia" / "Certamenes" / "C2" / "fuentes"
QUIZ = ROOT.parent / "Epidemiologia" / "Certamenes" / "C2" / "Epidemiología C2 - Cuestionario.json"

CSS = (BUILD / "theme.css").read_text(encoding="utf-8")
JS = (BUILD / "theme.js").read_text(encoding="utf-8")
TPL = (BUILD / "template.html").read_text(encoding="utf-8")
PAGES = json.loads((BUILD / "manifest.json").read_text(encoding="utf-8"))["pages"]

EMDASH = "\u2014"


def slide_count(diapos: str) -> int:
    """Cuenta diapositivas desde un rango tipo 1-109."""
    nums = [int(n) for n in re.findall(r"\d+", diapos)]
    return max(nums) if nums else 0


def total_slides() -> int:
    return sum(slide_count(p["diapos"]) for p in PAGES)


def quiz_total() -> int:
    if QUIZ.exists():
        return len(json.loads(QUIZ.read_text(encoding="utf-8"))["preguntas"])
    return 0


SITE = "Epidemiología y Salud Pública · UBB 2026-2"


def clean(text: str) -> str:
    """Sin em dash: celdas vacías pasan a "No aplica" y el resto a coma."""
    text = re.sub(r"(?<=\|)\s*(?:\*\*)?[\u2014\u2013](?:\*\*)?\s*(?=\|)", " No aplica ", text)
    text = text.replace(EMDASH, ", ")
    text = re.sub(r",\s*,+", ",", text)
    text = re.sub(r"\(\s*,\s*", "(", text)
    text = re.sub(r",\s*\)", ")", text)
    text = re.sub(r",\s*([.;:!?])", r"\1", text)
    return text


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:64] or "seccion"


def pandoc(md: str) -> str:
    proc = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
        input=md, capture_output=True, text=True, check=True,
    )
    return proc.stdout


def citations(md: str) -> str:
    return re.sub(
        r"\[diapo\s*([0-9][0-9\s,\-]*?)\]",
        lambda m: f'<span class="cite">diapo {m.group(1).strip()}</span>',
        md,
        flags=re.IGNORECASE,
    )


def inline(md: str) -> str:
    out = pandoc(citations(clean(md))).strip()
    return re.sub(r"^<p>|</p>$", "", out)


def text_of(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def table_wrap(fragment: str, label: str) -> str:
    def repl(match):
        return (
            f'<div class="table-wrap" role="region" aria-label="Tabla: {html.escape(label)}" '
            f'tabindex="0">{match.group(0)}</div>'
        )
    return re.sub(r"<table>.*?</table>", repl, fragment, flags=re.S)


def diapo_range(fragment: str) -> str:
    nums = []
    for m in re.findall(r'<span class="cite">diapo\s*([0-9][0-9,\- ]*)</span>', fragment):
        nums += [int(n) for n in re.findall(r"\d+", m)]
    if not nums:
        return ""
    lo, hi = min(nums), max(nums)
    return f"diapo {lo}" if lo == hi else f"diapos {lo}-{hi}"


def section_title(fragment: str) -> str:
    m = re.search(r"<h2[^>]*>(.*?)</h2>", fragment, re.S)
    return text_of(m.group(1)) if m else ""


def process_section(fragment: str, idx: int, title: str) -> str:
    sid = f"sec-{idx:02d}-{slug(title)}"
    fragment = re.sub(r"<h2[^>]*>", "<h2>", fragment, count=1)
    fragment = table_wrap(fragment, title)
    fragment = re.sub(r"<th([^>]*)>\s*</th>", r"<th\1>Característica</th>", fragment)
    fragment = re.sub(r"<p>(Fuente:)", r'<p class="small table-source">\1', fragment)

    low = title.lower()
    if "lo esencial" in low:
        kicker = '<div class="section-kicker"><span class="n">★</span> Repaso rápido</div>'
        fragment = fragment.replace(
            "<ul>", '<div class="keybox"><span class="box-title">Si solo te llevas estas ideas</span><ul>', 1
        )
        fragment = fragment.replace("</ul>", "</ul></div>", 1)
    elif "alcance" in low:
        sid = "alcance"
        kicker = '<div class="section-kicker"><span class="n">00</span> Alcance y método</div>'
    elif "preguntas probables" in low:
        kicker = '<div class="section-kicker"><span class="n">?</span> Autoevaluación</div>'
        fragment = re.sub(r"<ol[^>]*>", '<ol class="exam-list">', fragment, count=1)
    else:
        rng = diapo_range(fragment)
        kicker = f'<div class="section-kicker"><span class="n">{idx:02d}</span> {html.escape(rng) if rng else "Sección"}</div>'

    return f'<section id="{sid}" class="card">\n{kicker}\n{fragment}\n</section>'


def build_body(page: dict) -> tuple[str, dict]:
    md = clean((SRC / page["source"]).read_text(encoding="utf-8"))
    body = pandoc(citations(md))
    body = re.sub(r"<h1[^>]*>.*?</h1>", "", body, count=1, flags=re.S)

    parts = re.split(r"(?=<h2\b)", body)
    head = parts[0].strip()
    raw = [p for p in parts[1:] if p.strip()]

    sections, titles = [], []
    for i, frag in enumerate(raw, 1):
        title = section_title(frag)
        sections.append(process_section(frag, i, title))
        titles.append(title)

    joined = "".join(sections)
    stats = {
        "cites": len(re.findall(r'<span class="cite">', joined)),
        "tables": len(re.findall(r"<table>", joined)),
        "rows": len(re.findall(r"<tr", joined)),
        "sections": len(sections),
        "titles": titles,
        "questions": len(re.findall(r'<ol class="exam-list">', joined)),
    }
    return head + joined, stats


def hero_html(page: dict, stats: dict) -> str:
    meta = [
        ("Guía", f"{page['num']:02d} de {page['of']:02d}"),
        ("Diapositivas", page["diapos"]),
        ("Citas", str(stats["cites"])),
        ("Filas de tabla", str(stats["rows"])),
        ("Fuente", page["short"]),
        ("Ramo", SITE),
    ]
    meta_html = "".join(
        f"<div><span>{html.escape(k)}</span><strong>{html.escape(v)}</strong></div>" for k, v in meta
    )
    lede = (
        f"Guía {page['num']:02d} de {page['of']:02d}. {page['lede']} "
        f"{stats['cites']} citas por diapositiva y {stats['rows']} filas de tabla."
    )
    return f"""<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">Certamen 2 · Epidemiología y Salud Pública</p>
    <h1>{html.escape(page['title'])}</h1>
    <p class="lede">{html.escape(lede)}</p>
    <div class="meta-grid">{meta_html}</div>
    <div class="hero-actions">
      <button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>
      <button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>
      <a class="btn" href="#alcance">Empezar por el alcance</a>
    </div>
  </div>
</header>"""


def toc_html(stats: dict) -> str:
    items = []
    for i, title in enumerate(stats["titles"], 1):
        sid = "alcance" if "alcance" in title.lower() else f"sec-{i:02d}-{slug(title)}"
        items.append(f'<li><a href="#{sid}">{html.escape(title)}</a></li>')
    return "\n".join("        " + x for x in items)


def nav_html(page: dict) -> str:
    siblings = sorted([p for p in PAGES], key=lambda p: p["num"])
    links = ['<a href="index.html" title="Índice C2">Índice C2</a>']
    for s in siblings:
        if s["id"] == page["id"]:
            continue
        if abs(s["num"] - page["num"]) == 1:
            links.append(
                f'<a href="{Path(s["file"]).name}" title="{html.escape(s["title"])}">{s["num"]:02d}</a>'
            )
    links.append('<a href="../repaso/index.html" title="Repaso general">Repaso</a>')
    return "\n        ".join(links)


def build_page(page: dict) -> Path:
    body, stats = build_body(page)
    title = f"{page['title']} · Epidemiología UBB"
    desc = f"{page['title']}. Guía del Certamen 2 con citas por diapositiva."
    out = TPL
    for key, val in {
        "%%TITLE%%": html.escape(title),
        "%%DESC%%": html.escape(desc),
        "%%CSS%%": CSS,
        "%%HERO%%": hero_html(page, stats),
        "%%TOC%%": toc_html(stats),
        "%%NAV%%": nav_html(page),
        "%%BODY%%": body,
        "%%JS%%": JS,
        "%%FOOTNOTE%%": '<a href="index.html">Índice del Certamen 2</a> &nbsp;·&nbsp; <a href="../index.html">Portada</a>',
    }.items():
        out = out.replace(key, val)
    if EMDASH in out:
        raise SystemExit(f"Em dash detectado en {page['file']}")
    dest = ROOT / page["file"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")
    print(f"{page['id']}: {dest.relative_to(ROOT)} ({stats['cites']} citas, {stats['rows']} filas)")
    return dest


def page_html(title: str, desc: str, hero: str, toc: list[tuple[str, str]], body: str, footnote: str) -> str:
    out = TPL
    toc_html_ = "\n".join(f'        <li><a href="#{a}">{html.escape(t)}</a></li>' for t, a in toc)
    for key, val in {
        "%%TITLE%%": html.escape(title),
        "%%DESC%%": html.escape(desc),
        "%%CSS%%": CSS,
        "%%HERO%%": hero,
        "%%TOC%%": toc_html_,
        "%%NAV%%": '<a href="index.html">Portada</a>',
        "%%BODY%%": body,
        "%%JS%%": JS,
        "%%FOOTNOTE%%": footnote,
    }.items():
        out = out.replace(key, val)
    return out


def simple_hero(eyebrow: str, h1: str, lede: str, meta: list[tuple[str, str]], actions: list[str]) -> str:
    meta_html = "".join(f"<div><span>{html.escape(k)}</span><strong>{html.escape(v)}</strong></div>" for k, v in meta)
    acts = "".join(actions)
    return f"""<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">{html.escape(eyebrow)}</p>
    <h1>{h1}</h1>
    <p class="lede">{html.escape(lede)}</p>
    <div class="meta-grid">{meta_html}</div>
    <div class="hero-actions">{acts}</div>
  </div>
</header>"""


BTN = (
    '<button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>'
    '<button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>'
)


def index_c2() -> None:
    chapters = sorted(PAGES, key=lambda p: p["num"])
    cards = []
    for p in chapters:
        topics = ", ".join(p.get("topics", [])[:4])
        cards.append(f"""    <a href="{Path(p['file']).name}">
      <span class="gn">{p['num']:02d}</span>
      <h3>{html.escape(p['title'])}</h3>
      <p>{html.escape(topics)}</p>
      <div class="badges"><span>{html.escape(p['diapos'])} diap.</span><span>con citas</span></div>
    </a>""")
    slides_total = total_slides()
    questions_total = quiz_total()
    body = f"""<section id="guias" class="card">
  <div class="section-kicker"><span class="n">01</span> Material</div>
  <h2>Las clases del certamen</h2>
  <div class="guide-grid">
{chr(10).join(cards)}
  </div>
</section>

<section id="repaso" class="card">
  <div class="section-kicker"><span class="n">02</span> Cierre</div>
  <h2>Repaso y autoevaluación</h2>
  <p>Preguntas generales por clase, con respuesta y cita, más un integrador que cruza todas las clases.
  También puedes descargar el cuestionario de {questions_total} preguntas en formato QuestApp.</p>
  <p><a class="btn primary" href="../repaso/index.html">Abrir el repaso</a>
     <a class="btn" href="https://kraksiplus.github.io/QuestApp/" target="_blank" rel="noopener">Practicar en QuestApp</a>
     <a class="btn" href="cuestionario.json" download>Descargar cuestionario .json</a></p>
</section>

<section id="orden" class="card">
  <div class="section-kicker"><span class="n">03</span> Método</div>
  <h2>Orden de estudio</h2>
  <ol>
    <li><strong>Promoción:</strong> fija Alma-Ata, Ottawa y los 4 espacios; es la clase con más definiciones.</li>
    <li><strong>Diagnóstico:</strong> memoriza las 4 etapas y los 6 componentes; el caso Ñuble sirve para fijarlos.</li>
    <li><strong>Vigilancia:</strong> domina las 4 categorías del DS N°7/2019 con sus plazos y conteos.</li>
    <li><strong>Indicadores:</strong> practica los cálculos de tasas, incidencia, prevalencia y letalidad; son los más rentables en el certamen.</li>
    <li><strong>Diseños:</strong> ordena descriptivos, transversal, casos y controles, cohortes y experimental con las dos preguntas de clasificación.</li>
    <li><strong>Cierre:</strong> resuelve el integrador, los ejercicios de cálculo y el canal endémico sin mirar.</li>
  </ol>
  <div class="keybox"><span class="box-title">Offline</span>
    Cada guía es un HTML autocontenido: se abre sin internet, guarda el tema claro u oscuro y se imprime o exporta a PDF.
  </div>
</section>

<section id="cobertura" class="card">
  <div class="section-kicker"><span class="n">04</span> Verificación</div>
  <h2>Cobertura y citas</h2>
  <table>
    <thead><tr><th>Clase</th><th>Diapositivas</th><th>Fuente</th></tr></thead>
    <tbody>
{''.join(f"      <tr><td>{html.escape(p['title'])}</td><td>{html.escape(p['diapos'])}</td><td>{html.escape(p['short'])}</td></tr>{chr(10)}" for p in chapters)}    </tbody>
  </table>
  <p class="small">{slides_total} de {slides_total} diapositivas revisadas. Las diapositivas de portada, separadores, enlaces y referencias no tienen contenido evaluable. Las que no tenían texto extraíble se resolvieron por lectura visual y quedan citadas.</p>
</section>

<section id="fuentes" class="card">
  <div class="section-kicker"><span class="n">05</span> Fuentes</div>
  <h2>Trazabilidad</h2>
  <ul>
    <li>Clases del Certamen 2 de Epidemiología y Salud Pública, Medicina UBB 2026-2, {slides_total} diapositivas.</li>
    <li>DS N°7/2019 del MINSAL, Código Sanitario (DFL 725/1967), Reglamento Sanitario Internacional (2005), ENS y ENCAVI, citados a través de las clases.</li>
    <li>No se publican los PDF ni los PPT originales. Material docente, no una recomendación clínica.</li>
  </ul>
</section>"""
    hero = simple_hero(
        "Epidemiología y Salud Pública · Certamen 2",
        "Certamen 2<br>Salud pública aplicada",
        f"{len(chapters)} clases, {slides_total} diapositivas y {questions_total} preguntas: promoción, diagnóstico, vigilancia, indicadores y diseños de estudio.",
        [
            ("Guías", str(len(chapters))),
            ("Diapositivas", str(slides_total)),
            ("Preguntas", str(questions_total)),
            ("Citas", "todas por diapositiva"),
            ("Ramo", SITE),
        ],
        [BTN, '<a class="btn" href="../index.html">Portada</a>'],
    )
    out = page_html(
        "Certamen 2 · Epidemiología UBB",
        "Índice del Certamen 2: promoción, diagnóstico, vigilancia, indicadores y diseños de estudio epidemiológico.",
        hero,
        [("Guías del certamen", "guias"), ("Repaso", "repaso"), ("Orden de estudio", "orden"),
         ("Cobertura", "cobertura"), ("Fuentes", "fuentes")],
        body,
        '<a href="../index.html">Portada</a>',
    )
    if EMDASH in out:
        raise SystemExit("Em dash en índice C2")
    (ROOT / "c2" / "index.html").write_text(out, encoding="utf-8")
    print("c2/index.html")


def root_index() -> None:
    slides_total = total_slides()
    questions_total = quiz_total()
    guide_count = len(PAGES)
    repaso_temas = 8
    body = f"""<section id="certamen" class="card">
  <div class="section-kicker"><span class="n">01</span> Material</div>
  <h2>Elige el certamen</h2>
  <div class="cert-grid">
    <a class="cert-card" href="c2/index.html">
      <p class="eyebrow">Certamen 2</p>
      <div class="big">02</div>
      <h3>Salud pública aplicada</h3>
      <p>Promoción, diagnóstico, vigilancia, indicadores demográficos y los diseños de estudio epidemiológico, con notificación obligatoria.</p>
      <div class="badges"><span>{guide_count} guías</span><span>{slides_total} diapositivas</span><span>con citas por diapositiva</span><span>{questions_total} preguntas</span></div>
    </a>
    <a class="cert-card" href="repaso/index.html">
      <p class="eyebrow">Repaso</p>
      <div class="big">R</div>
      <h3>Preguntas y respuestas</h3>
      <p>Preguntas generales por clase con respuesta razonada y cita, más un integrador que cruza todas las clases.</p>
      <div class="badges"><span>{repaso_temas} temas</span><span>integrador</span><span>respuesta con cita</span></div>
    </a>
  </div>
</section>

<section id="orden" class="card">
  <div class="section-kicker"><span class="n">02</span> Método</div>
  <h2>Cómo usar el sitio</h2>
  <ol>
    <li><strong>Primera pasada:</strong> lee "Lo esencial en 60 segundos" de cada guía.</li>
    <li><strong>Segunda pasada:</strong> estudia por sección y usa las tablas comparativas para fijar diferencias.</li>
    <li><strong>Cierre:</strong> contesta el repaso sin mirar y luego el cuestionario de {questions_total} preguntas.</li>
  </ol>
  <div class="keybox"><span class="box-title">Offline</span>
    Cada guía es un HTML autocontenido: se abre sin internet, guarda el tema elegido y se imprime o exporta a PDF.
  </div>
</section>

<section id="fuentes" class="card">
  <div class="section-kicker"><span class="n">03</span> Fuentes</div>
  <h2>Trazabilidad</h2>
  <ul>
    <li>{guide_count} clases del Certamen 2 de Epidemiología y Salud Pública, Medicina UBB 2026-2 ({slides_total} diapositivas).</li>
    <li>DS N°7/2019, Código Sanitario, Reglamento Sanitario Internacional (2005), ENS 2016-2017 y ENCAVI 2023-2024, citados a través de las clases.</li>
    <li>Cada afirmación del sitio lleva la diapositiva de origen. No se publican los PDF originales.</li>
    <li>Material docente, no una recomendación clínica.</li>
  </ul>
</section>"""
    hero = simple_hero(
        "Medicina UBB · 2026-2",
        "Epidemiología<br>y Salud Pública",
        f"El Certamen 2 en {guide_count} guías y un repaso: promoción, diagnóstico, vigilancia, indicadores y diseños de estudio.",
        [
            ("Certamen", "2"),
            ("Guías", str(guide_count)),
            ("Diapositivas", str(slides_total)),
            ("Preguntas", str(questions_total)),
            ("Fuente", "Clases + normas"),
            ("Ramo", SITE),
        ],
        [BTN],
    )
    out = page_html(
        "Epidemiología y Salud Pública · UBB 2026-2",
        "Material de estudio del Certamen 2 de Epidemiología y Salud Pública: promoción, diagnóstico, vigilancia, indicadores y diseños de estudio.",
        hero,
        [("Elige el certamen", "certamen"), ("Cómo usar el sitio", "orden"), ("Fuentes", "fuentes")],
        body,
        '<a href="c2/index.html">Certamen 2</a> &nbsp;·&nbsp; <a href="repaso/index.html">Repaso</a>',
    )
    if EMDASH in out:
        raise SystemExit("Em dash en portada")
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print("index.html")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", help="id de una sola página")
    ap.add_argument("--indexes", action="store_true", help="solo índices y portada")
    args = ap.parse_args()

    if args.page:
        page = next(p for p in PAGES if p["id"] == args.page)
        build_page(page)
        return
    if args.indexes:
        index_c2()
        root_index()
        return
    for page in PAGES:
        build_page(page)
    index_c2()
    root_index()
    if QUIZ.exists():
        (ROOT / "c2" / "cuestionario.json").write_text(QUIZ.read_text(encoding="utf-8"), encoding="utf-8")
        print("c2/cuestionario.json")


if __name__ == "__main__":
    main()
