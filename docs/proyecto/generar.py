# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
# ruff: noqa: E501
"""Genera «Proyecto: SE-cli» con la plantilla Proyecto (devenv/docs/plantillas/proyecto/); --check no escribe.

Fuentes:
- datos/plan.json: meta, fases y las secciones de la plantilla con dato verificable.
- app/plan-se-cli.html: el plan interactivo del artifact (fases con criterios tildables, referencia de comandos,
  equivalencias con el MCP y riesgos). Se edita ahí; este generador lo incrusta como sección propia dentro de un
  shadow root (ids, CSS y JS aislados de la plantilla) con los tokens del tema. La salida es proyecto.html.
"""

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DEVENV = Path(os.environ.get("DEVENV_DIR") or Path.home() / "workspace" / "devenv")
PROYECTO = DEVENV / "docs" / "plantillas" / "proyecto" / "generar_ejemplo.py"
APP = AQUI / "app" / "plan-se-cli.html"
DATOS = AQUI / "datos" / "plan.json"
SALIDA = AQUI / "proyecto.html"
NAV_EXTRA = '<li><a href="#plan-interactivo">Plan interactivo y referencia</a></li>'

# Tokens de la app apuntando a los del tema. La terminal de ejemplo conserva su fondo oscuro propio.
AJUSTES = """\
:host{display:block;--ink:var(--fg);--ink-2:var(--muted);--ink-3:var(--muted);--surface-2:var(--raise);\
--line-2:var(--line-strong);--accent-ink:var(--accent);--ok:var(--hecho);--ok-soft:var(--hecho-bg);\
--warn:var(--parcial);--warn-soft:var(--parcial-bg);--crit:var(--alto);--crit-soft:var(--alto-bg);\
--term-bg:#0f1620;--term-fg:#d5dde6;--term-dim:#7d8b9b;--term-ok:#86c79c;--shadow:none;\
--f-body:var(--sans);--f-mono:var(--mono)}
[hidden]:not([hidden=until-found i]){display:none!important}
.raiz{color:var(--ink);font:400 15px/1.6 var(--sans);min-width:0}
.wrap{padding:0;max-width:none}
"""


def _cargar_modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(f"no se puede cargar {ruta}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = mod
    spec.loader.exec_module(mod)
    return mod


def _reglas_css(css):
    reglas, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        prof, k = 1, j + 1
        while k < n and prof:
            prof += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        reglas.append((css[i:j].strip(), css[j + 1 : k - 1]))
        i = k
    return reglas


def _sustituir(texto, viejo, nuevo, veces=1):
    if texto.count(viejo) != veces:
        raise ValueError(
            f"la app cambió: se esperaba {veces} vez de {viejo!r} y hay {texto.count(viejo)}"
        )
    return texto.replace(viejo, nuevo)


def css_de_la_app(css):
    """Quita los tokens y el modo oscuro propios (los pone el tema) y lo que dependía de ser la página."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    salida = []
    for pre, cuerpo in _reglas_css(css):
        if pre.startswith(":root") or pre == "body":
            continue
        if pre.startswith("@media") and "prefers-color-scheme" in pre:
            continue
        salida.append(f"{pre}{{{cuerpo}}}")
    return "\n".join(salida).replace(".title-block h1", ".title-block h2.t1")


def seccion_plan(app_html):
    ini = app_html.index("<style>", app_html.index("</style>"))
    css = css_de_la_app(app_html[ini + 7 : app_html.index("</style>", ini)])
    cuerpo = app_html[app_html.index('<div class="wrap">') : app_html.index("<script>")].strip()
    cuerpo = _sustituir(
        cuerpo, "<h1>Plan <code>se-cli</code></h1>", '<h2 class="t1">Plan <code>se-cli</code></h2>'
    )
    cuerpo = f'<div class="raiz">{cuerpo}</div>'
    js = app_html[app_html.index("<script>", ini) + 8 : app_html.rindex("</script>")]

    js = js.replace("document.getElementById", "RAIZ.getElementById")
    js = _sustituir(js, 'document.querySelectorAll(".cmd")', 'RAIZ.querySelectorAll(".cmd")')
    # La URL es de la página: la fase actual vive en una variable (el hash solo se lee al arrancar).
    js = _sustituir(
        js,
        'function route(){const h=(location.hash||"").slice(1);'
        'renderSheet(PHASES.some(p=>p.id===h)?h:"f0")}',
        'let curF=(function(){const h=(location.hash||"").slice(1);'
        'return PHASES.some(p=>p.id===h)?h:"f0"})();\n'
        "function route(){renderSheet(curF)}",
    )
    js = _sustituir(
        js,
        "function renderSheet(id){\n  const i=",
        "function renderSheet(id){\n  curF=id;\n  const i=",
    )
    js = _sustituir(js, "if(b){location.hash=b.dataset.id}", "if(b){renderSheet(b.dataset.id)}")
    js = _sustituir(js, 'cur=ids.indexOf((location.hash||"#f0").slice(1))', "cur=ids.indexOf(curF)")
    js = _sustituir(js, "location.hash=nx;setTimeout", "renderSheet(nx);setTimeout")
    js = _sustituir(
        js,
        'renderTabs((location.hash||"#f0").slice(1)||"f0");progress()',
        "renderTabs(curF);progress()",
    )
    js = _sustituir(js, 'window.addEventListener("hashchange",route);\n', "")
    js = (
        'const HOST=document.getElementById("se-host");\n'
        'const RAIZ=HOST.shadowRoot||HOST.attachShadow({mode:"open"});\n'
        'RAIZ.appendChild(document.getElementById("se-plantilla").content.cloneNode(true));\n' + js
    )
    return (
        '<section id="plan-interactivo" aria-labelledby="h-plan-interactivo">\n'
        '<h2 id="h-plan-interactivo">Plan interactivo y referencia</h2>\n'
        '<div id="se-host"></div>\n'
        f'<template id="se-plantilla"><style>\n{css}\n{AJUSTES}</style>\n{cuerpo}</template>\n'
        f"<script>\n(function(){{\n{js}\n}})();\n</script>\n"
        "</section>\n"
    )


def construir():
    mod = _cargar_modulo("plantilla_proyecto", PROYECTO)
    datos = json.loads(DATOS.read_text(encoding="utf-8"))
    return mod.construir(datos, seccion_plan(APP.read_text(encoding="utf-8")), NAV_EXTRA)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="sale 1 si el HTML en disco no coincide")
    args = ap.parse_args()
    try:
        nuevo = construir()
    except (FileNotFoundError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.check:
        actual = SALIDA.read_bytes().decode("utf-8") if SALIDA.exists() else ""
        if actual != nuevo:
            print("proyecto.html no está al día: correr uv run docs/proyecto/generar.py")
            return 1
        print("proyecto.html al día")
        return 0
    SALIDA.write_text(nuevo, encoding="utf-8", newline="\n")
    print(f"escrito {SALIDA.name} ({len(nuevo.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
