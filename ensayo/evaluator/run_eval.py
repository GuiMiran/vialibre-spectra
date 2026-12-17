"""Ejecuta la batería de aceptación y genera results.json y results.md (cubre AC-011).

Uso:
    python run_eval.py [--candidate DIR] [--out DIR] [-- <args extra de pytest>]

Estados por prueba y por criterio:
    pasa         todas las pruebas del criterio pasaron
    falla        al menos una prueba del criterio falló (aserción o error durante la prueba)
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
SPECS = Path(os.environ.get("SPECS_DIR", str(AQUI.parent / "specs")))
ACS = [f"AC-{i:03d}" for i in range(1, 11)]


def leer_criterios():
    txt = (SPECS / "11-acceptance-criteria.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^### (AC-\d{3}): (.+?)$(.*?)(?=^### |\Z)", txt, re.S | re.M):
        cuerpo = m.group(3)

        def campo(nombre):
            mm = re.search(rf"\*\*{nombre}\*\*\s*(.+)", cuerpo)
            return mm.group(1).strip() if mm else None

        out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": campo("Dado"),
                           "cuando": campo("Cuando"), "entonces": campo("Entonces")}
    return out


def leer_junit(path):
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
                msg = (hijo.get("message") or "")
                # error en preparación (fixture) => no hay evidencia; error en la propia prueba => falla
                if "setup" in msg or "fixture" in msg:
                    estado, detalle = "sin evidencia", msg[:800]
                else:
                    estado, detalle = "falla", msg[:800]
            elif hijo.tag == "skipped":
                estado, detalle = "sin evidencia", (hijo.get("message") or "")[:800]
        res[nombre] = {"estado": estado, "detalle": detalle, "duracion_s": float(tc.get("time") or 0)}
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
    if all(e == "pasa" for e in estados):
        return "pasa"
    return "sin evidencia"


def compacto(v, n=400):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = s.replace("|", "\\|").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", default=os.environ.get("CANDIDATE_DIR", str(Path(__file__).resolve().parents[2] / "app")))
    ap.add_argument("--out", default=str(AQUI))
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    junit = out / "junit.xml"
    evid = out / "evidence.jsonl"
    for f in (junit, evid):
        if f.exists():
            f.unlink()

    env = dict(os.environ, CANDIDATE_DIR=str(Path(a.candidate).resolve()), EVAL_EVIDENCE=str(evid))
    cmd = [sys.executable, "-m", "pytest", str(AQUI / "test_acceptance.py"), "-q", "-rA",
           "-p", "no:cacheprovider", f"--junitxml={junit}", *a.pytest_args]
    proc = subprocess.run(cmd, cwd=str(AQUI), env=env, capture_output=True, text=True)
    (out / "pytest.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")

    criterios = leer_criterios()
    resultados = leer_junit(junit)
    evidencias = leer_evidencias(evid)

    filas = []
    for ac in ACS:
        pruebas = []
        for nombre, r in sorted(resultados.items()):
            m = re.match(r"test_ac(\d{3})", nombre)
            if not m or f"AC-{m.group(1)}" != ac:
                continue
            e = evidencias.get(nombre, {})
            pruebas.append({"prueba": nombre, "estado": r["estado"], "entrada": e.get("entrada"),
                            "esperado": e.get("esperado"), "observado": e.get("observado") or None,
                            "detalle": r["detalle"]})
        c = criterios.get(ac, {})
        filas.append({"ac": ac, "titulo": c.get("titulo"), "dado": c.get("dado"), "cuando": c.get("cuando"),
                      "entonces": c.get("entonces"), "estado": agregar([p["estado"] for p in pruebas]),
                      "pruebas": pruebas})

    # AC-011: cada resultado registra criterio, entrada, esperado y observado; pendiente si falta ejecución.
    completos = all(
        f["pruebas"] and all(p["entrada"] is not None and p["esperado"] is not None
                             and (p["observado"] is not None or p["estado"] == "sin evidencia")
                             for p in f["pruebas"])
        for f in filas)
    c11 = criterios.get("AC-011", {})
    ejecutado = any(f["estado"] != "sin evidencia" for f in filas)
    filas.append({"ac": "AC-011", "titulo": c11.get("titulo"), "dado": c11.get("dado"), "cuando": c11.get("cuando"),
                  "entonces": c11.get("entonces"),
                  "estado": ("pasa" if completos else "falla") if ejecutado else "sin evidencia",
                  "pruebas": [{"prueba": "run_eval.registro", "estado": ("pasa" if completos else "falla") if ejecutado else "sin evidencia",
                               "entrada": "pruebas del evaluador separadas (evaluator/) + reserved/ + specs congeladas",
                               "esperado": "cada criterio AC-001..AC-010 con entrada, esperado, observado y estado",
                               "observado": {f["ac"]: f["estado"] for f in filas},
                               "detalle": None if completos else "Algún criterio carece de registro completo"}]})

    resumen = {e: sum(1 for f in filas if f["estado"] == e) for e in ("pasa", "falla", "sin evidencia")}
    doc = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "candidato": env["CANDIDATE_DIR"],
           "pytest_codigo_salida": proc.returncode, "resumen": resumen, "criterios": filas}
    (out / "results.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md = ["# Resultados de la evaluación independiente (AG-002)", "",
          f"- Candidato: `{doc['candidato']}`", f"- Generado: {doc['generado']}",
          f"- Resumen: {resumen['pasa']} pasa · {resumen['falla']} falla · {resumen['sin evidencia']} sin evidencia",
          "", "| AC | Criterio | Estado | Prueba | Datos de entrada | Esperado | Observado |", "|---|---|---|---|---|---|---|"]
    for f in filas:
        for p in f["pruebas"] or [{"prueba": "—", "estado": "sin evidencia", "entrada": None, "esperado": None,
                                   "observado": None, "detalle": None}]:
            obs = p["observado"]
            if p.get("detalle") and p["estado"] != "pasa":
                obs = {"observado": obs, "motivo": p["detalle"]}
            md.append(f"| {f['ac']} | {f['titulo'] or ''} | **{f['estado']}** ({p['estado']}) | `{p['prueba']}` | "
                      f"{compacto(p['entrada'] or '—')} | {compacto(p['esperado'] or '—')} | {compacto(obs or '—')} |")
    md += ["", "Detalle completo en `results.json`; salida de pytest en `pytest.log`."]
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"pasa={resumen['pasa']} falla={resumen['falla']} sin_evidencia={resumen['sin evidencia']}  -> {out/'results.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
