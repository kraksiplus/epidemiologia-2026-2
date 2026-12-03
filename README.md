# Epidemiología y Salud Pública UBB 2026-2

Material de estudio del Certamen 2 de Epidemiología y Salud Pública (Medicina UBB), en un solo sitio.

Publicado en https://kraksiplus.github.io/epidemiologia-2026-2/

## Contenido

| Sección | Qué incluye |
|---|---|
| [Certamen 2](c2/index.html) | 3 guías: promoción de la salud, diagnóstico de situación de salud y vigilancia epidemiológica |
| [Repaso](repaso/index.html) | Preguntas por clase con respuesta razonada y cita, más un integrador transversal |

Cada guía es un HTML autocontenido: funciona sin internet, guarda el tema claro u oscuro y se imprime o exporta a PDF desde el navegador.

## Cobertura

- 143 diapositivas de las tres clases del Certamen 2.
- Cada afirmación lleva `[diapo N]`, con el número de página del PDF original.
- 9 diapositivas sin texto extraíble se resolvieron por lectura visual y quedan citadas.
- Cuestionario de 45 preguntas en formato QuestApp: [`c2/cuestionario.json`](c2/cuestionario.json).

## Fuentes

- `Promoción de la Salud y Participación Comunitaria 19.10.2026.pdf`, 53 diapositivas.
- `DIAGNÓSTICO DE SALUD POBLAC Y COMUNITARIO 20.10.2026.pdf`, 25 diapositivas.
- `VIGILANCIA EPIDEMIOLÓGICA Y NOTIFICACIÓN OBLIGATORIA DE ENFERMEDADES 01.12.2026.pdf`, 65 diapositivas.
- DS N°7/2019, Código Sanitario (DFL 725/1967) y Reglamento Sanitario Internacional (2005), citados a través de las clases.

No se publican los PDF originales. Material docente, no una recomendación clínica.

## Estructura

```
index.html          Portada
c2/                 Certamen 2: índice, 3 guías y cuestionario.json
repaso/             Repaso por clase e integrador
_build/             Plantilla, estilos, manifiesto y generadores
```

Para regenerar el HTML:

```bash
python3 _build/build.py
python3 _build/build_repaso.py
python3 _build/qa.py
```

El generador lee las guías Markdown desde `../Epidemiologia/Certamenes/C2/fuentes/`, fuera de este repositorio. El repositorio publicado solo contiene el HTML final.
