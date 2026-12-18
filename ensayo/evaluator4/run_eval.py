"""Ejecuta la suite del paquete 004 (AC-028..AC-030, rutas de Rodalies clicables) y genera
results.json y results.md con el formato de evaluator3/run_eval.py.

Uso:
    python run_eval.py [--candidate DIR] [--out DIR] [-- <args extra de pytest>]

Estados por prueba y por criterio:
    pasa           todas las pruebas del criterio pasaron
    falla          al menos una prueba falló (aserción o error durante la prueba)
    sin evidencia  no se ejecutó (sin candidato, error de preparación, omitida) o no hay pruebas
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
SPEC = REPO / "specs" / "004-rutas-rodalies" / "spec.md"
ACS = ["AC-028", "AC-029", "AC-030"]


def leer_criterios():
    out = {}
    if SPEC.exists():
        for m in re.finditer(r"^- \*\*(AC-\d{3})\*\*:\s*(.+)$", SPEC.read_text(encoding="utf-8"), re.M):
            out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": None, "cuando": None,
                               "entonces": m.group(2).strip(), "fuente": SPEC.name}
    return out


def leer_junit(path, suite):
    res = {}
    if not path.exists():
        return res
    for tc in ET.parse(path).getroot().iter("testcase"):
        nombre = tc.get("name")
        estado, detalle = "pasa", None
        for hijo in tc:
            if hijo.tag == "failure":
                estado, detalle = "falla", (hijo.get("message") or "")[:800]
            elif hijo.tag == "error":
                msg = hijo.get("message") or ""
                estado = "sin evidencia" if ("setup" in msg or "fixture" in msg) else "falla"
                detalle = msg[:800]
            elif hijo.tag == "skipped":
                estado, detalle = "sin evidencia", (hijo.get("message") or "")[:800]
        res[nombre] = {"estado": estado, "detalle": detalle, "suite": suite, "duracion_s": float(tc.get("time") or 0)}
    return res


def leer_evidencias(path):
    ev = {}
    if path.exists():
        for linea in path.read_text(encoding="utf-8").splitlines():
            if linea.strip():
                d = json.loads(linea)
                ev[d["prueba"]] = d
    return ev


def agregar(estados):
    if not estados:
        return "sin evidencia"
    if "falla" in estados:
        return "falla"
    return "pasa" if all(e == "pasa" for e in estados) else "sin evidencia"


def compacto(v, n=400):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    s = s.replace("|", "\\|").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def ejecutar(test_file, cwd, out, etiqueta, candidato, extra):
    junit, evid = out / f"junit_{etiqueta}.xml", out / f"evidence_{etiqueta}.jsonl"
    for f in (junit, evid):
        if f.exists():
            f.unlink()
    env = dict(os.environ, CANDIDATE_DIR=str(candidato), EVAL_EVIDENCE=str(evid), PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-q", "-rA", "-p", "no:cacheprovider",
           f"--junitxml={junit}", *extra]
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
    (out / f"pytest_{etiqueta}.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    return proc.returncode, leer_junit(junit, etiqueta), leer_evidencias(evid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", default=os.environ.get("CANDIDATE_DIR", str(REPO / "app")))
    ap.add_argument("--out", default=str(AQUI))
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    candidato = Path(a.candidate).resolve()

    codigo, resultados, evidencias = ejecutar(AQUI / "test_rutas.py", AQUI, out, "rutas", candidato, a.pytest_args)

    criterios = leer_criterios()
    filas = []
    for ac in ACS:
        pruebas = []
        for nombre, res in sorted(resultados.items()):
            m = re.match(r"test_ac(\d{3})", nombre)
            if not m or f"AC-{m.group(1)}" != ac:
                continue
            ev = evidencias.get(nombre, {})
            pruebas.append({"prueba": nombre, "suite": res["suite"], "estado": res["estado"],
                            "entrada": ev.get("entrada"), "esperado": ev.get("esperado"),
                            "observado": ev.get("observado") or None, "detalle": res["detalle"]})
        cr = criterios.get(ac, {})
        filas.append({"ac": ac, "titulo": cr.get("titulo"), "dado": cr.get("dado"), "cuando": cr.get("cuando"),
                      "entonces": cr.get("entonces"), "estado": agregar([p["estado"] for p in pruebas]),
                      "pruebas": pruebas})

    resumen = {s: sum(1 for f in filas if f["estado"] == s) for s in ("pasa", "falla", "sin evidencia")}
    doc = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "candidato": str(candidato),
           "pytest_codigos_salida": {"rutas": codigo}, "resumen": resumen, "criterios": filas}
    (out / "results.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md = ["# Resultados de la evaluación independiente, paquete 004 (AC-028..AC-030)", "",
          f"- Candidato: `{candidato}`", f"- Generado: {doc['generado']}",
          "- Suite: `evaluator4/test_rutas.py` (AC-028..AC-030) con el caso `evaluator4/reserved/rutas.json`",
          f"- Resumen: {resumen['pasa']} pasa · {resumen['falla']} falla · {resumen['sin evidencia']} sin evidencia",
          "", "| AC | Criterio | Estado | Prueba | Entrada | Esperado | Observado |", "|---|---|---|---|---|---|---|"]
    for f in filas:
        for p in f["pruebas"] or [{"prueba": "—", "estado": "sin evidencia", "entrada": None, "esperado": None,
                                   "observado": None, "detalle": None}]:
            obs = p["observado"]
            if p.get("detalle") and p["estado"] != "pasa":
                obs = {"motivo": p["detalle"], "observado": obs}
            md.append(f"| {f['ac']} | {f['titulo'] or ''} | **{f['estado']}** ({p['estado']}) | `{p['prueba']}` | "
                      f"{compacto(p['entrada'] or '—')} | {compacto(p['esperado'] or '—')} | {compacto(obs or '—')} |")
    md += ["", "Detalle completo en `results.json`; salida de pytest en `pytest_rutas.log`."]
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"pasa={resumen['pasa']} falla={resumen['falla']} sin_evidencia={resumen['sin evidencia']}  -> {out / 'results.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
