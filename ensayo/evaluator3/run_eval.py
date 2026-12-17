"""Ejecuta la suite de la fase 3 (AC-017..AC-022) y, como regresión AC-023, las suites de la fase 1
(evaluator/, AC-001..AC-010) y de la fase 2 (evaluator2/, AC-012..AC-016) contra el mismo candidato.
Genera results.json y results.md para AC-001..AC-023.

Uso:
    python run_eval.py [--candidate DIR] [--out DIR] [--solo-fase3] [-- <args extra de pytest>]

Estados por prueba y por criterio (mismos que las fases 1 y 2):
    pasa           todas las pruebas del criterio pasaron
    falla          al menos una prueba falló (aserción o error durante la prueba)
    sin evidencia  no se ejecutó (sin candidato, error de preparación, omitida) o no hay pruebas
AC-011 se calcula sobre AC-001..AC-022: pasa si cada criterio tiene registro completo.
AC-023 (regresión) pasa si AC-001..AC-016 pasan; falla si alguno falla; si no, sin evidencia.
Las suites de las fases 1 y 2 se ejecutan sin modificarlas (PYTHONDONTWRITEBYTECODE, sin caché de pytest).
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
REPO = ENSAYO.parent
FASE1 = Path(os.environ.get("FASE1_DIR", str(ENSAYO / "evaluator")))
FASE2 = Path(os.environ.get("FASE2_DIR", str(ENSAYO / "evaluator2")))
SPECS = [REPO / ".spectra" / "11-acceptance-criteria.md", REPO / ".spectra" / "13-vigilancia.md",
         ENSAYO / "specs" / "11-acceptance-criteria.md", ENSAYO / "specs-fase2" / "13-vigilancia.md"]
SPEC3 = REPO / "specs" / "002-rodalies-en-vivo" / "spec.md"
ACS = [f"AC-{i:03d}" for i in range(1, 23) if i != 11]


def leer_criterios():
    out = {}
    for path in SPECS:
        if not path.exists():
            continue
        txt = path.read_text(encoding="utf-8")
        for m in re.finditer(r"^### (AC-\d{3}): (.+?)$(.*?)(?=^### |^## |\Z)", txt, re.S | re.M):
            if m.group(1) in out:
                continue
            cuerpo = m.group(3)

            def campo(nombre):
                mm = re.search(rf"\*\*{nombre}\*\*\s*(.+)", cuerpo)
                return mm.group(1).strip() if mm else None

            out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": campo("Dado"), "cuando": campo("Cuando"),
                               "entonces": campo("Entonces"), "fuente": path.name}
    if SPEC3.exists():
        for m in re.finditer(r"^- \*\*(AC-\d{3}) · (.+?)\*\*:\s*(.+)$", SPEC3.read_text(encoding="utf-8"), re.M):
            cuerpo = m.group(3)
            dado = re.search(r"Dad[oa]s? (.+?)(?:, cuando|, entonces|$)", cuerpo)
            cuando = re.search(r"cuando (.+?)(?:, entonces|$)", cuerpo)
            entonces = re.search(r"entonces (.+)$", cuerpo)
            out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": dado and dado.group(1),
                               "cuando": cuando and cuando.group(1),
                               "entonces": entonces.group(1) if entonces else cuerpo, "fuente": SPEC3.name}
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


def fila_derivada(criterios, ac, estado, prueba, entrada, esperado, observado, detalle):
    c = criterios.get(ac, {})
    return {"ac": ac, "titulo": c.get("titulo"), "dado": c.get("dado"), "cuando": c.get("cuando"),
            "entonces": c.get("entonces"), "estado": estado,
            "pruebas": [{"prueba": prueba, "suite": "run_eval", "estado": estado, "entrada": entrada,
                         "esperado": esperado, "observado": observado, "detalle": detalle}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", default=os.environ.get("CANDIDATE_DIR", str(REPO / "app")))
    ap.add_argument("--out", default=str(AQUI))
    ap.add_argument("--solo-fase3", action="store_true", help="no ejecutar la regresión de las fases 1 y 2")
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    candidato = str(Path(a.candidate).resolve())

    codigos, resultados, evidencias = {}, {}, {}
    suites = [("fase3", AQUI / "test_rodalies.py", AQUI)]
    if not a.solo_fase3:
        suites += [("fase2_regresion", FASE2 / "test_vigilancia.py", out),
                   ("fase1_regresion", FASE1 / "test_acceptance.py", out)]
    for etiqueta, fichero, cwd in suites:
        c, r, e = ejecutar(fichero, cwd, out, etiqueta, candidato, a.pytest_args)
        codigos[etiqueta] = c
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

    # AC-023: regresión AC-001..AC-016 (sin AC-011, que es un criterio del propio registro).
    previos = {f["ac"]: f["estado"] for f in filas if int(f["ac"][3:]) <= 16}
    if a.solo_fase3:
        est23, det23 = "sin evidencia", "Regresión no ejecutada (--solo-fase3)"
    else:
        est23 = agregar(list(previos.values()))
        det23 = None if est23 == "pasa" else "Algún criterio AC-001..AC-016 no pasa: " + ", ".join(
            k for k, v in previos.items() if v != "pasa")
    fila23 = fila_derivada(criterios, "AC-023", est23, "run_eval.regresion",
                           "evaluator/test_acceptance.py (AC-001..AC-010) + evaluator2/test_vigilancia.py "
                           "(AC-012..AC-016) contra el mismo candidato",
                           "AC-001..AC-010 y AC-012..AC-016 en «pasa»", previos, det23)

    completos = all(f["pruebas"] and all(p["entrada"] is not None and p["esperado"] is not None
                                         and (p["observado"] is not None or p["estado"] == "sin evidencia")
                                         for p in f["pruebas"]) for f in filas)
    ejecutado = any(f["estado"] != "sin evidencia" for f in filas)
    est11 = ("pasa" if completos else "falla") if ejecutado else "sin evidencia"
    fila11 = fila_derivada(criterios, "AC-011", est11, "run_eval.registro",
                           "evaluator3/ (fase 3) + evaluator2/ y evaluator/ (regresión) + reserved/ de cada fase",
                           "cada criterio AC-001..AC-022 con entrada, esperado, observado y estado",
                           {f["ac"]: f["estado"] for f in filas},
                           None if completos else "Algún criterio carece de registro completo")
    filas.insert(10, fila11)
    filas.append(fila23)

    resumen = {s: sum(1 for f in filas if f["estado"] == s) for s in ("pasa", "falla", "sin evidencia")}
    doc = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "candidato": candidato,
           "pytest_codigos_salida": codigos, "resumen": resumen, "criterios": filas}
    (out / "results.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md = ["# Resultados de la evaluación independiente, fase 3 (AC-001..AC-023)", "",
          f"- Candidato: `{candidato}`", f"- Generado: {doc['generado']}",
          f"- Suites: fase 3 `evaluator3/test_rodalies.py` (AC-017..AC-022); regresión AC-023 con "
          f"`evaluator/test_acceptance.py` (AC-001..AC-010) y `evaluator2/test_vigilancia.py` (AC-012..AC-016)"
          f"{' — no ejecutada' if a.solo_fase3 else ''}",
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
    md += ["", "Detalle completo en `results.json`; salida de pytest en `pytest_fase3.log`, "
               "`pytest_fase2_regresion.log` y `pytest_fase1_regresion.log`."]
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"pasa={resumen['pasa']} falla={resumen['falla']} sin_evidencia={resumen['sin evidencia']}  -> {out / 'results.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
