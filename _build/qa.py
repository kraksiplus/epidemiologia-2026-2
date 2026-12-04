#!/usr/bin/env python3
"""Control de calidad del sitio: enlaces, anclas, citas y cobertura."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUIZ = ROOT.parent / "Epidemiologia" / "Certamenes" / "C2" / "Epidemiología C2 - Cuestionario.json"
MANIFEST = json.loads((ROOT / "_build" / "manifest.json").read_text(encoding="utf-8"))["pages"]

errors = []
warnings = []

pages = sorted(p for p in ROOT.rglob("*.html") if "_build" not in p.parts)
if not pages:
    sys.exit("No hay HTML generado")

ids_by_file = {}
hrefs = []
for page in pages:
    html = page.read_text(encoding="utf-8")
    ids_by_file[page] = set(re.findall(r'\sid="([^"]+)"', html))
    hrefs += [(page, h) for h in re.findall(r'href="([^"]+)"', html)]
    if "\u2014" in html:
        errors.append(f"{page.name}: em dash")
    if 'class="cite"' not in html and page.name not in {"index.html"}:
        warnings.append(f"{page.name}: sin citas")

for page, href in hrefs:
    if href.startswith(("http://", "https://", "mailto:", "data:")):
        continue
    target, _, anchor = href.partition("#")
    if target:
        dest = (page.parent / target).resolve()
        if not dest.exists():
            errors.append(f"{page.relative_to(ROOT)}: enlace roto -> {href}")
            continue
    else:
        dest = page
    if anchor and dest.exists() and dest.suffix == ".html":
        if anchor not in ids_by_file.get(dest, set()):
            errors.append(f"{page.relative_to(ROOT)}: ancla inexistente -> {href}")

cite_total = 0
for p in MANIFEST:
    path = ROOT / p["file"]
    html = path.read_text(encoding="utf-8")
    cites = len(re.findall(r'class="cite"', html))
    cite_total += cites
    spans = re.findall(r'class="cite">diapo\s*([0-9][0-9,\s\-]*)', html)
    nums = set()
    for span in spans:
        for part in re.findall(r"\d+(?:\s*-\s*\d+)?", span):
            if "-" in part:
                a, b = (int(x) for x in part.split("-"))
                nums.update(range(a, b + 1))
            else:
                nums.add(int(part))
    total_slides = max(int(n) for n in re.findall(r"\d+", p["diapos"]))
    covered = len([n for n in nums if 1 <= n <= total_slides])
    print(f"{p['id']}: {cites} citas, {covered}/{total_slides} diapositivas citadas, "
          f"{html.count('<table>')} tablas")
    if cites < 20:
        errors.append(f"{p['id']}: pocas citas ({cites})")

if QUIZ.exists():
    data = json.loads(QUIZ.read_text(encoding="utf-8"))
    qs = data["preguntas"]
    if len(qs) != 100:
        errors.append(f"cuestionario: {len(qs)} preguntas")
    ids = [q["id"] for q in qs]
    if ids != [f"c2-{i:02d}" for i in range(1, 101)]:
        errors.append("cuestionario: ids no correlativos")
    for q in qs:
        if q["tipo"] == "verdadero-falso":
            if len(q["alternativas"]) != 2:
                errors.append(f"{q['id']}: {len(q['alternativas'])} alternativas V/F")
            if q["respuesta"] not in (0, 1):
                errors.append(f"{q['id']}: respuesta V/F fuera de rango")
        else:
            if len(q["alternativas"]) != 5:
                errors.append(f"{q['id']}: {len(q['alternativas'])} alternativas")
            if not 0 <= q["respuesta"] <= 4:
                errors.append(f"{q['id']}: respuesta fuera de rango")
        if q["tipo"] not in {"directa", "suficiencia", "todas-ninguna", "verdadero-falso"}:
            errors.append(f"{q['id']}: tipo {q['tipo']}")
    from collections import Counter
    alt_qs = [q for q in qs if q["tipo"] != "verdadero-falso"]
    vf_qs = [q for q in qs if q["tipo"] == "verdadero-falso"]
    letters = Counter(chr(65 + q["respuesta"]) for q in alt_qs)
    vf_letters = Counter(chr(65 + q["respuesta"]) for q in vf_qs)
    print(f"cuestionario: {len(qs)} preguntas, {len(set(q['tipo'] for q in qs))} tipos, "
          f"alternativas {dict(sorted(letters.items()))}, V/F {dict(sorted(vf_letters.items()))}")
    if max(letters.values()) - min(letters.values()) > 3:
        errors.append("cuestionario: respuestas desbalanceadas")
    if max(vf_letters.values()) - min(vf_letters.values()) > 2:
        errors.append("cuestionario: V/F desbalanceadas")
else:
    warnings.append("cuestionario.json no encontrado")

print(f"\nTotal: {len(pages)} páginas HTML, {cite_total} citas")
for w in warnings:
    print(f"AVISO: {w}")
if errors:
    for e in errors:
        print(f"ERROR: {e}")
    sys.exit(1)
print("QA OK")
