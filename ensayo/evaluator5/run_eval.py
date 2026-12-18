"""Ejecuta la batería del paquete 010 (AC-031..AC-035) y, como regresión AC-036, las de evaluator3
(AC-001..AC-023, que a su vez ejecuta evaluator/ y evaluator2/) y evaluator4 (AC-028..AC-030) contra el
mismo candidato. Genera results.json y results.md para AC-001..AC-036 con el formato de evaluator3.

Uso:
    python run_eval.py [--candidate DIR] [--out DIR] [--solo-010] [--estricto-036] [-- <args extra de pytest>]

Estados por prueba y por criterio (mismos que evaluator3):
    pasa           todas las pruebas del criterio pasaron
    falla          al menos una prueba falló (aserción o error durante la prueba)
    sin evidencia  no se ejecutó (sin candidato, error de preparación, omitida) o no hay pruebas
AC-001..AC-023 se toman tal cual del results.json de evaluator3 (incluidos los agregados AC-011 y AC-023);
AC-028..AC-030, del de evaluator4. AC-024..AC-027 (paquete 003: servidor local, proxy y CORS del Worker)
no tienen batería de caja negra en ensayo/ y quedan «sin evidencia».
AC-036 (regresión) pasa si pasan AC-001..AC-030 salvo los agregados AC-011/AC-023 y salvo AC-024..AC-027,
que no son evaluables aquí; con --estricto-036 también se exigen AC-024..AC-027 (quedaría «sin evidencia»).
Las suites de regresión se ejecutan sin modificarlas, cada una con su propio run_eval.py y su --out.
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
EVAL3 = Path(os.environ.get("EVAL3_DIR", str(ENSAYO / "evaluator3")))
EVAL4 = Path(os.environ.get("EVAL4_DIR", str(ENSAYO / "evaluator4")))
SPEC = REPO / "specs" / "010-retrasos-rodalies" / "spec.md"
SPEC3 = REPO / "specs" / "003-conectividad-local" / "spec.md"
ACS_010 = [f"AC-{i:03d}" for i in range(31, 36)]
SIN_BATERIA = [f"AC-{i:03d}" for i in range(24, 28)]


def leer_criterios():
    out = {}
    if SPEC.exists():
        for m in re.finditer(r"^- \*\*(AC-\d{3}) · (.+?)\*\*:\s*(.+)$", SPEC.read_text(encoding="utf-8"), re.M):
            cuerpo = m.group(3)
            dado = re.search(r"Dad[oa]s? (.+?)(?:, cuando|, entonces|$)", cuerpo)
            cuando = re.search(r"cuando (.+?)(?:, entonces|$)", cuerpo)
            entonces = re.search(r"entonces (.+)$", cuerpo)
            out[m.group(1)] = {"titulo": m.group(2).strip(), "dado": dado and dado.group(1),
                               "cuando": cuando and cuando.group(1),
                               "entonces": entonces.group(1) if entonces else cuerpo, "fuente": SPEC.name}
    if SPEC3.exists():
        for m in re.finditer(r"^- \*\*(AC-\d{3})\*\*:\s*(.+)$", SPEC3.read_text(encoding="utf-8"), re.M):
            out.setdefault(m.group(1), {"titulo": m.group(2).strip(), "dado": None, "cuando": None,
                                        "entonces": m.group(2).strip(), "fuente": "003/" + SPEC3.name})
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


def regresion(run_eval, out, candidato, etiqueta):
    """Ejecuta el run_eval.py de otra fase con su propio --out y devuelve sus filas de criterio."""
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("CANDIDATE_DIR", None)
    proc = subprocess.run([sys.executable, str(run_eval), "--candidate", candidato, "--out", str(out)],
                          cwd=str(run_eval.parent), env=env, capture_output=True, text=True)
    (out / f"run_eval_{etiqueta}.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    res = out / "results.json"
    if proc.returncode != 0 or not res.exists():
        return proc.returncode, []
    filas = json.loads(res.read_text(encoding="utf-8"))["criterios"]
    for f in filas:
        for p in f["pruebas"]:
            p["suite"] = f"{etiqueta}/{p.get('suite')}"
    return proc.returncode, filas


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
    ap.add_argument("--solo-010", action="store_true", help="no ejecutar la regresión (evaluator3 y evaluator4)")
    ap.add_argument("--estricto-036", action="store_true", help="AC-036 exige también AC-024..AC-027")
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    candidato = str(Path(a.candidate).resolve())
    criterios = leer_criterios()

    codigos = {}
    c, resultados, evidencias = ejecutar(AQUI / "test_retrasos.py", AQUI, out, "010", candidato, a.pytest_args)
    codigos["010"] = c

    previas = {}
    if not a.solo_010:
        for etiqueta, d in (("evaluator3", EVAL3), ("evaluator4", EVAL4)):
            codigo, filas_r = regresion(d / "run_eval.py", out / f"regresion-{etiqueta}", candidato, etiqueta)
            codigos[etiqueta] = codigo
            for f in filas_r:
                previas.setdefault(f["ac"], f)

    filas = []
    for i in range(1, 31):
        ac = f"AC-{i:03d}"
        if ac in previas:
            filas.append(previas[ac])
            continue
        if ac in SIN_BATERIA:
            motivo = "Sin batería de caja negra en ensayo/ (paquete 003: servidor local, proxy y CORS del Worker)"
        else:
            motivo = "Regresión no ejecutada (--solo-010)" if a.solo_010 else "La suite de regresión no produjo resultado"
        filas.append(fila_derivada(criterios, ac, "sin evidencia", "—", None, None, None, motivo))

    for ac in ACS_010:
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

    # AC-036: regresión AC-001..AC-030 (sin los agregados AC-011/AC-023; AC-024..027 solo con --estricto-036).
    excluidos = {"AC-011", "AC-023"} | (set() if a.estricto_036 else set(SIN_BATERIA))
    prev = {f["ac"]: f["estado"] for f in filas if int(f["ac"][3:]) <= 30 and f["ac"] not in excluidos}
    if a.solo_010:
        est36, det36 = "sin evidencia", "Regresión no ejecutada (--solo-010)"
    else:
        est36 = agregar(list(prev.values()))
        det36 = None if est36 == "pasa" else "Algún criterio previo no pasa: " + ", ".join(
            f"{k} ({v})" for k, v in prev.items() if v != "pasa")
    nota = ("AC-024..AC-027 incluidos (--estricto-036)" if a.estricto_036 else
            "AC-024..AC-027 excluidos: sin batería de caja negra en ensayo/")
    filas.append(fila_derivada(criterios, "AC-036", est36, "run_eval.regresion",
                               "evaluator3/run_eval.py (AC-001..AC-023) + evaluator4/run_eval.py (AC-028..AC-030) "
                               "contra el mismo candidato; " + nota,
                               "AC-001..AC-030 en «pasa» salvo AC-011/AC-023 (agregados)" +
                               ("" if a.estricto_036 else " y AC-024..AC-027"), prev, det36))

    resumen = {s: sum(1 for f in filas if f["estado"] == s) for s in ("pasa", "falla", "sin evidencia")}
    doc = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "candidato": candidato,
           "pytest_codigos_salida": codigos, "resumen": resumen, "criterios": filas}
    (out / "results.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    md = ["# Resultados de la evaluación independiente, paquete 010 (AC-001..AC-036)", "",
          f"- Candidato: `{candidato}`", f"- Generado: {doc['generado']}",
          "- Suites: paquete 010 `evaluator5/test_retrasos.py` (AC-031..AC-035); regresión AC-036 con "
          "`evaluator3/run_eval.py` (AC-001..AC-023) y `evaluator4/run_eval.py` (AC-028..AC-030)"
          f"{' — no ejecutada' if a.solo_010 else ''}; AC-024..AC-027 sin batería de caja negra",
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
    md += ["", "Detalle completo en `results.json`; salida de pytest en `pytest_010.log`; regresión en "
               "`regresion-evaluator3/` y `regresion-evaluator4/` (cada una con su results.md y sus logs)."]
    (out / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"pasa={resumen['pasa']} falla={resumen['falla']} sin_evidencia={resumen['sin evidencia']}  -> {out / 'results.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
