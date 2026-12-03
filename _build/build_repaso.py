#!/usr/bin/env python3
"""Genera la sección de repaso del Certamen 2 desde el cuestionario JSON.

Escribe:
    repaso/index.html
    repaso/NN_<Tema>.html
    repaso/99_Integrador.html

Uso:
    python3 _build/build_repaso.py
"""
import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
OUT = ROOT / "repaso"
QUIZ = ROOT.parent / "Epidemiologia" / "Certamenes" / "C2" / "Epidemiología C2 - Cuestionario.json"

CSS = (BUILD / "theme.css").read_text(encoding="utf-8")
JS = (BUILD / "theme.js").read_text(encoding="utf-8")
TPL = (BUILD / "template.html").read_text(encoding="utf-8")

EXTRA_CSS = """
.qa-list{margin:1rem 0}
.qnum{font-variant-numeric:tabular-nums;color:var(--muted);font-weight:700;margin-right:.5rem}
.rep-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:.8rem}
.rep-grid a{display:block;padding:.9rem 1rem;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:inherit;background:var(--surface)}
.rep-grid a:hover{border-color:var(--brand-2)}
.rep-grid .n{font-family:var(--serif);font-size:.85rem;color:var(--muted)}
.rep-grid h3{margin:.15rem 0 .3rem;font-size:1rem}
.rep-grid p{margin:0;font-size:.85rem;color:var(--muted)}
"""

GROUPS = [
    {
        "key": "promocion",
        "num": 1,
        "file": "01_Promocion.html",
        "title": "Promoción de la Salud",
        "subtitle": "Alma-Ata, Ottawa, espacios y buenas prácticas",
        "alcance": "Promoción de la Salud y Participación Comunitaria, 53 diapositivas. Doce preguntas generales.",
        "esqueleto": [
            "Alma-Ata (1978) pone la APS, la meta de salud para todos y el enfoque comunitario e intersectorial.",
            "Ottawa (1986) define la PS y fija 5 líneas: políticas públicas, entornos, participación, habilidades y reorientación de servicios.",
            "Adelaide, Sundsvall, Jakarta, México, Nairobi y Helsinki precisan esas líneas, de las políticas al enfoque de Salud en Todas las Políticas.",
            "En Chile: 1990 restauración, 1998 planes, 1999 EEPS, 2005 DSS, 2007 programa y 2024 estrategia nacional.",
            "La PS es la FESP N° 9: habilidades individuales más empoderamiento comunitario.",
            "Tres metodologías: abogacía, educación y comunicación, participación y empoderamiento; cinco enfoques transversales.",
            "Cuatro espacios: EEPS, IESPS, LTPS y PCPS/MCCS; las buenas prácticas se formulan en 5 pasos.",
        ],
    },
    {
        "key": "diagnostico",
        "num": 2,
        "file": "02_Diagnostico.html",
        "title": "Diagnóstico de la Situación de Salud",
        "subtitle": "Componentes, etapas y caso Ñuble",
        "alcance": "Diagnóstico de la Situación de Salud, 25 diapositivas. Doce preguntas generales.",
        "esqueleto": [
            "El DSS conoce la realidad de un territorio y caracteriza el nivel de salud, sus determinantes y tendencias.",
            "Sirve para conocer, comparar, priorizar y planificar; sustenta PRSP, planes comunales y RISS.",
            "Seis componentes: contexto territorial, determinantes sociales, estilos de vida, morbilidad, mortalidad y oferta sanitaria.",
            "Fuentes: DEIS, INE, ENS y RSH, vigilancia, registros locales y diagnóstico participativo.",
            "Cuatro etapas: descripción, apreciación, explicación y pronóstico.",
            "Seis requisitos: lugar y tiempo, objetivos, responsables, indicadores, instrumentos y organización de datos.",
            "El caso Ñuble muestra las cuatro etapas: contexto, determinantes, mortalidad y planificación estratégica.",
        ],
    },
    {
        "key": "vigilancia",
        "num": 3,
        "file": "03_Vigilancia.html",
        "title": "Vigilancia Epidemiológica",
        "subtitle": "DS N°7/2019, EPIVIGILA y brotes",
        "alcance": "Vigilancia Epidemiológica y Notificación Obligatoria, 65 diapositivas. Doce preguntas generales.",
        "esqueleto": [
            "Vigilancia es información para la acción: sistemática, continua y oportuna.",
            "Ciclo: recolección, análisis, interpretación, difusión y acción, con retroalimentación.",
            "Modalidades: pasiva, activa, centinela, sindrómica, de laboratorio y basada en eventos.",
            "Flujo en Chile: médico, delegado, SEREMI, MINSAL y OPS/OMS, todo en EPIVIGILA.",
            "DS N°7/2019: cuatro categorías con 25, 22, 4 y 5 eventos; la inmediata se dispara con la sospecha.",
            "Las ECNT se vigilan con encuestas, registros y estadísticas vitales, en escalas de años.",
            "Brote: dos casos relacionados, salvo sarampión y polio donde basta uno; siete pasos de investigación.",
            "Nueve atributos evalúan el sistema; la subnotificación es su principal problema.",
        ],
    },
    {
        "key": "integrador",
        "num": 4,
        "file": "99_Integrador.html",
        "title": "Integrador transversal",
        "subtitle": "Promoción, diagnóstico y vigilancia a la vez",
        "alcance": "Cierre del certamen. Preguntas que cruzan las tres clases.",
        "esqueleto": [
            "Las tres clases comparten los determinantes sociales como eje.",
            "La participación comunitaria aparece como estrategia de PS, método del DSS y retroalimentación de la vigilancia.",
            "El DSS aporta las prioridades que la PS interviene y que la vigilancia monitorea.",
            "La notificación obligatoria es fuente de datos del DSS y disparador de la acción de salud pública.",
            "Las ECNT muestran el cambio de escala: de la notificación en horas a la serie temporal en años.",
        ],
    },
]

EMDASH = "\u2014"


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:64] or "seccion"


def citations(md: str) -> str:
    return re.sub(
        r"\[diapo\s*([0-9][0-9\s,\-]*?)\]",
        lambda m: f'<span class="cite">diapo {m.group(1).strip()}</span>',
        md,
        flags=re.IGNORECASE,
    )


def esc(text: str) -> str:
    text = html.escape(text.replace(EMDASH, ", "), quote=False)
    return re.sub(
        r"\[diapo\s*([0-9][0-9\s,\-]*?)\]",
        lambda m: f'<span class="cite">diapo {m.group(1).strip()}</span>',
        text,
        flags=re.IGNORECASE,
    )


def hero(eyebrow: str, h1: str, lede: str, meta: list[tuple[str, str]], back_href: str, back_label: str) -> str:
    meta_html = "".join(f"<div><span>{html.escape(k)}</span><strong>{html.escape(v)}</strong></div>" for k, v in meta)
    return f"""<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">{html.escape(eyebrow)}</p>
    <h1>{h1}</h1>
    <p class="lede">{html.escape(lede)}</p>
    <div class="meta-grid">{meta_html}</div>
    <div class="hero-actions">
      <button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>
      <button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>
      <a class="btn" href="{back_href}">{back_label}</a>
    </div>
  </div>
</header>"""


def render(group: dict, questions: list[dict], total_by_group: dict[str, int]) -> None:
    qas = []
    for i, q in enumerate(questions, 1):
        correct = html.escape(q["alternativas"][q["respuesta"]])
        qas.append(
            f"""<details class="qa">
<summary><span class="qnum">{i:02d}</span> {esc(q['enunciado'])}</summary>
<div class="answer">
<p><strong>Respuesta: {correct}</strong></p>
<p>{esc(q['argumento'])}</p>
<p class="small">Guía C2 §{html.escape(q['fuente'].split('§')[-1])} · {html.escape(q['tipo'])} · dificultad {html.escape(q['dificultad'])}</p>
</div>
</details>"""
        )
    qa_html = "\n".join(qas)

    n = group["num"]
    if group["key"] == "integrador":
        body = f"""<section id="sec-01-alcance" class="card">
  <div class="section-kicker"><span class="n">01</span> Alcance</div>
  <h2>Qué cubre este cierre</h2>
  <blockquote><p>{html.escape(group['alcance'])}</p></blockquote>
</section>
<section id="sec-02-esqueleto" class="card">
  <div class="section-kicker"><span class="n">02</span> Esqueleto</div>
  <h2>Los cruces entre las tres clases</h2>
  <ol type="1">
{''.join(f'    <li>{html.escape(x)}</li>{chr(10)}' for x in group['esqueleto'])}  </ol>
</section>
<section id="sec-03-preguntas" class="card">
  <div class="section-kicker"><span class="n">03</span> Las preguntas</div>
  <h2>Integrador</h2>
  <div class="qa-tools"><button class="openAll" type="button">Abrir todas</button><button class="closeAll" type="button">Cerrar todas</button></div>
  <div class="qa-list">
{qa_html}
  </div>
</section>"""
    else:
        body = f"""<section id="sec-01-alcance" class="card">
  <div class="section-kicker"><span class="n">01</span> Alcance</div>
  <h2>Qué cubre este repaso</h2>
  <blockquote><p>{html.escape(group['alcance'])}</p></blockquote>
</section>
<section id="sec-02-esqueleto" class="card">
  <div class="section-kicker"><span class="n">02</span> Esqueleto</div>
  <h2>La columna del tema</h2>
  <ol type="1">
{''.join(f'    <li>{html.escape(x)}</li>{chr(10)}' for x in group['esqueleto'])}  </ol>
</section>
<section id="sec-03-preguntas" class="card">
  <div class="section-kicker"><span class="n">03</span> Las preguntas</div>
  <h2>Preguntas con respuesta</h2>
  <div class="qa-tools"><button class="openAll" type="button">Abrir todas</button><button class="closeAll" type="button">Cerrar todas</button></div>
  <div class="qa-list">
{qa_html}
  </div>
</section>"""

    h = hero(
        "Epidemiología y Salud Pública · Certamen 2",
        f"{n:02d}. {html.escape(group['title'])}",
        f"{len(questions)} preguntas generales. {group['subtitle']}.",
        [
            ("Preguntas", str(len(questions))),
            ("Fuente", "Clases del Certamen 2"),
            ("Citas", "por diapositiva"),
            ("Tema", f"{n} de 4"),
        ],
        "index.html",
        "Todos los temas",
    )
    toc = [
        ("Alcance", "sec-01-alcance"),
        ("Esqueleto", "sec-02-esqueleto"),
        ("Preguntas", "sec-03-preguntas"),
    ]
    out = TPL
    for key, val in {
        "%%TITLE%%": html.escape(f"{group['title']} · Repaso Epidemiología UBB"),
        "%%DESC%%": html.escape(f"Repaso de {group['title']} con {len(questions)} preguntas y respuesta citada."),
        "%%CSS%%": CSS + EXTRA_CSS,
        "%%HERO%%": h,
        "%%TOC%%": "\n".join(f'        <li><a href="#{a}">{html.escape(t)}</a></li>' for t, a in toc),
        "%%NAV%%": '<a href="index.html">Repaso C2</a>',
        "%%BODY%%": body,
        "%%JS%%": JS,
        "%%FOOTNOTE%%": '<a href="index.html">Repaso C2</a> &nbsp;·&nbsp; <a href="../c2/index.html">Guías del C2</a>',
    }.items():
        out = out.replace(key, val)
    if EMDASH in out:
        raise SystemExit(f"Em dash en {group['file']}")
    (OUT / group["file"]).write_text(out, encoding="utf-8")
    print(f"repaso/{group['file']} ({len(questions)} preguntas)")


def index(total: int) -> None:
    cards = []
    for g in GROUPS:
        cards.append(f"""    <a href="{g['file']}"><span class="n">{g['num']:02d}</span><h3>{html.escape(g['title'])}</h3><p>{html.escape(g['subtitle'])}</p></a>""")
    body = f"""<section id="temas" class="card">
  <div class="section-kicker"><span class="n">01</span> Temas</div>
  <h2>Repaso por clase</h2>
  <div class="rep-grid">
{chr(10).join(cards)}
  </div>
</section>
<section id="metodo" class="card">
  <div class="section-kicker"><span class="n">02</span> Método</div>
  <h2>Cómo usarlo</h2>
  <ol>
    <li>Lee el <strong>esqueleto</strong> del tema: es la columna vertebral en pocas líneas.</li>
    <li>Contesta en voz alta y abre la respuesta solo después de intentarlo.</li>
    <li>Si fallas, vuelve a la guía en la sección que indica la cita.</li>
    <li>Cierra con el <strong>integrador</strong>, que cruza las tres clases.</li>
  </ol>
  <div class="keybox"><span class="box-title">Cuestionario</span>
    El <a href="../c2/cuestionario.json" download>cuestionario de {total} preguntas</a> en formato QuestApp sirve para practicar con alternativas y corrección automática.
    Puedes abrirlo directo en <a href="https://kraksiplus.github.io/QuestApp/" target="_blank" rel="noopener">QuestApp</a>.
  </div>
</section>"""
    h = hero(
        "Epidemiología y Salud Pública · Certamen 2",
        "Repaso general<br>por tema",
        f"{total} preguntas generales con respuesta razonada y cita, más el integrador transversal.",
        [
            ("Temas", "4"),
            ("Preguntas", str(total)),
            ("Fuente", "Clases del Certamen 2"),
            ("Ramo", "Epidemiología y Salud Pública · UBB 2026-2"),
        ],
        "../c2/index.html",
        "Guías del C2",
    )
    toc = [("Temas", "temas"), ("Método", "metodo")]
    out = TPL
    for key, val in {
        "%%TITLE%%": "Repaso · Epidemiología UBB",
        "%%DESC%%": "Repaso del Certamen 2 de Epidemiología con preguntas, respuesta y cita.",
        "%%CSS%%": CSS + EXTRA_CSS,
        "%%HERO%%": h,
        "%%TOC%%": "\n".join(f'        <li><a href="#{a}">{html.escape(t)}</a></li>' for t, a in toc),
        "%%NAV%%": '<a href="../c2/index.html">Guías C2</a>',
        "%%BODY%%": body,
        "%%JS%%": JS,
        "%%FOOTNOTE%%": '<a href="../c2/index.html">Guías del C2</a> &nbsp;·&nbsp; <a href="../index.html">Portada</a>',
    }.items():
        out = out.replace(key, val)
    (OUT / "index.html").write_text(out, encoding="utf-8")
    print("repaso/index.html")


def main() -> None:
    data = json.loads(QUIZ.read_text(encoding="utf-8"))
    questions = data["preguntas"]
    for g in GROUPS:
        subset = [q for q in questions if q["tags"] and q["tags"][0] == g["key"]]
        if not subset:
            raise SystemExit(f"Sin preguntas para {g['key']}")
        render(g, subset, {})
    index(len(questions))


if __name__ == "__main__":
    main()
