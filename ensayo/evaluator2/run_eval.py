"""Ejecuta la suite de la fase 2 (AC-012..AC-016) y, como regresión, la suite de la fase 1
(AC-001..AC-010) contra el mismo candidato. Genera results.json y results.md para AC-001..AC-016.

Uso:
    python run_eval.py [--candidate DIR] [--out DIR] [--solo-fase2] [-- <args extra de pytest>]

Estados por prueba y por criterio (mismos que la fase 1):
    pasa           todas las pruebas del criterio pasaron
    falla          al menos una prueba falló (aserción o error durante la prueba)
    sin evidencia  no se ejecutó (sin candidato, error de preparación, omitida) o no hay pruebas
AC-011 se calcula sobre AC-001..AC-016: pasa si cada criterio tiene registro completo.
La suite de la fase 1 se ejecuta sin modificarla (PYTHONDONTWRITEBYTECODE, sin caché de pytest).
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
ENSAYO = AQUI.parent
FASE1 = Path(os.environ.get("FASE1_DIR", str(ENSAYO / "evaluator")))
SPECS = [ENSAYO / "specs" / "11-acceptance-criteria.md", ENSAYO / "specs-fase2" / "13-vigilancia.md"]
ACS = [f"AC-{i:03d}" for i in range(1, 17) if i != 11]


def leer_criterios():
    out = {}
    for path in SPECS:
        if not path.exists():
            continue
        txt = path.read_text(encoding="utf-8")
        for m in re.finditer(r"^### (AC-\d{3}): (.+?)$(.*?)(?=^### |^## |\Z)", txt, re.S | re.M):
            cuerpo = m.group(3)

            def campo(nombre):
                mm = re.search(rf"\*\*{nombre}\*\*\s*(.+)", cuerpo)
                return mm.group(1).strip() if mm else None

            out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": campo("Dado"), "cuando": campo("Cuando"),
                               "entonces": campo("Entonces"), "fuente": path.name}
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
    env = dict(os.environ, CANDIDATE_DIR=candidato, EVAL_EVIDENCE=str(evid), PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-q", "-rA", "-p", "no:cacheprovider",
           f"--junitxml={junit}", *extra]
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
    (out / f"pytest_{etiqueta}.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    return proc.returncode, leer_junit(junit, etiqueta), leer_evidencias(evid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", default=os.environ.get("CANDIDATE_DIR", str(Path(__file__).resolve().parents[2] / "app")))
    ap.add_argument("--out", default=str(AQUI))
    ap.add_argument("--solo-fase2", action="store_true", help="no ejecutar la regresión de la fase 1")
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    candidato = str(Path(a.candidate).resolve())

    codigos, resultados, evidencias = {}, {}, {}
    c, r, e = ejecutar(AQUI / "test_vigilancia.py", AQUI, out, "fase2", candidato, a.pytest_args)
    codigos["fase2"] = c
    resultados.update(r)
    evidencias.update(e)
    if not a.solo_fase2:
        c, r, e = ejecutar(FASE1 / "test_acceptance.py", out, out, "fase1", candidato, a.pytest_args)
        codigos["fase1_regresion"] = c
        resultados.update(r)
        evidencias.update(e)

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

    completos = all(f["pruebas"] and all(p["entrada"] is not None and p["esperado"] is not None
                                         and (p["observado"] is not None or p["estado"] == "sin evidencia")
                                         for p in f["pruebas"]) for f in filas)
    ejecutado = any(f["estado"] != "sin evidencia" for f in filas)
    est11 = ("pasa" if completos else "falla") if ejecutado else "sin evidencia"
    c11 = criterios.get("AC-011", {})
    fila11 = {"ac": "AC-011", "titulo": c11.get("titulo"), "dado": c11.get("dado"), "cuando": c11.get("cuando"),
              "entonces": c11.get("entonces"), "estado": est11,
              "pruebas": [{"prueba": "run_eval.registro", "suite": "run_eval", "estado": est11,
                           "entrada": "evaluator2/ (fase 2) + evaluator/ (fase 1, regresión) + reserved/ + specs congeladas",
                           "esperado": "cada criterio AC-001..AC-016 con entrada, esperado, observado y estado",
                           "observado": {f["ac"]: f["estado"] for f in filas},
                           "detalle": None if completos else "Algún criterio carece de registro completo"}]}
    filas.insert(10, fila11)

    resumen = {s: sum(1 for f in filas if f["estado"] == s) for s in ("pasa", "falla", "sin evidencia")}
    doc = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "candidato": candidato,
           "pytest_codigos_salida": codigos, "resumen": resumen, "criterios": filas}
    (out / "results.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md = ["# Resultados de la evaluación independiente, fase 2 (AC-001..AC-016)", "",
          f"- Candidato: `{candidato}`", f"- Generado: {doc['generado']}",
          f"- Suites: fase 2 `evaluator2/test_vigilancia.py` (AC-012..AC-016); regresión fase 1 "
          f"`evaluator/test_acceptance.py` (AC-001..AC-010){' — no ejecutada' if a.solo_fase2 else ''}",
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
    md += ["", "Detalle completo en `results.json`; salida de pytest en `pytest_fase2.log` y `pytest_fase1.log`."]
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"pasa={resumen['pasa']} falla={resumen['falla']} sin_evidencia={resumen['sin evidencia']}  -> {out / 'results.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
