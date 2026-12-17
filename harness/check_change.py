"""INV-SDD-001 · Puerta de orden y trazas para Vía libre.

Uso: python3 -I harness/check_change.py <base_sha> <head_sha>

Solo lee objetos Git confirmados; no ejecuta nada del cambio. Comprueba:
1. El primer commit que crea un paquete specs/NNN-*/ añade spec.md, plan.md y tasks.md juntos
   y no toca nada fuera de ese directorio.
2. Ningún fichero de implementación (app/, rele/) cambia antes del commit de planificación
   del paquete que lo cubre, salvo paquetes marcados como retrospectivos.
3. Si cambia implementación, el paquete tiene evidence.md, sin marcadores de plantilla,
   y cita cada requisito (FR-xxx, AC-xxx, SC-xxx) de su spec.md.
4. Los ficheros que deciden quién juzga un cambio (harness/, .github/, AGENTS.md, CLAUDE.md,
   .specify/memory/) se listan en la sección «Cambios protegidos» de evidence.md.
No juzga el significado: eso es de la revisión humana.
"""
import re
import subprocess
import sys

IMPL = re.compile(r"^(app|rele)/")
PROTECTED = re.compile(r"^(harness/|\.github/|\.specify/memory/|(.*/)?(AGENTS|CLAUDE)\.md$)")
PACKET = re.compile(r"^specs/(\d{3}-[a-z0-9-]+)/")
REQ = re.compile(r"\b((?:FR|AC|SC)-\d{3})\b")
TEMPLATE = re.compile(r"\[(FEATURE NAME|NEEDS CLARIFICATION|###-feature-name|DATE)\]|ACTION REQUIRED")


def git(*a):
    return subprocess.check_output(["git", *a]).decode()


def fail(msg):
    raise SystemExit("INV-SDD-001: " + msg)


def show(rev, path):
    try:
        return git("show", f"{rev}:{path}")
    except subprocess.CalledProcessError:
        return None


def main(base, head):
    commits = git("rev-list", "--reverse", f"{base}..{head}").split()
    if not commits:
        print("INV-SDD-001: sin commits nuevos")
        return
    planned, retro, touched_impl, touched_prot, packets = {}, set(), [], [], set()
    for c in commits:
        files = git("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c).split()
        new = [p for p in files if PACKET.match(p)]
        for name in {PACKET.match(p).group(1) for p in new}:
            packets.add(name)
            if name not in planned and show(f"{c}^", f"specs/{name}/spec.md") is None:
                need = {f"specs/{name}/{f}" for f in ("spec.md", "plan.md", "tasks.md")}
                if not need <= set(files):
                    fail(f"{c[:8]}: el paquete {name} debe crear spec.md, plan.md y tasks.md en el mismo commit")
                spec = show(c, f"specs/{name}/spec.md") or ""
                if re.search(r"(?im)^\**Retrospectivo\**:\s*s[ií]", spec):
                    retro.add(name)
                elif any(not p.startswith(f"specs/{name}/") for p in files):
                    fail(f"{c[:8]}: el commit de planificación de {name} solo puede contener su paquete")
                planned[name] = c
        for p in files:
            if IMPL.match(p):
                touched_impl.append((c, p))
            if PROTECTED.match(p):
                touched_prot.append(p)
    if touched_impl:
        if not packets:
            fail("hay cambios de implementación sin paquete specs/NNN-*/ en este rango")
        first_plan = min(commits.index(planned[n]) for n in planned) if planned else None
        for c, p in touched_impl:
            if first_plan is not None and commits.index(c) < first_plan and not retro:
                fail(f"{c[:8]}: {p} cambia antes del commit de planificación")
    for name in sorted(packets):
        spec, ev = show(head, f"specs/{name}/spec.md"), show(head, f"specs/{name}/evidence.md")
        if spec is None:
            fail(f"falta specs/{name}/spec.md")
        if TEMPLATE.search(spec):
            fail(f"specs/{name}/spec.md conserva marcadores de plantilla")
        if touched_impl:
            if ev is None:
                fail(f"falta specs/{name}/evidence.md")
            missing = sorted(set(REQ.findall(spec)) - set(REQ.findall(ev)))
            if missing:
                fail(f"evidence.md de {name} no cita: {', '.join(missing)}")
            if touched_prot:
                sect = ev.split("## Cambios protegidos", 1)
                if len(sect) < 2:
                    fail(f"evidence.md de {name} necesita la sección «## Cambios protegidos»")
                for p in sorted(set(touched_prot)):
                    if p not in sect[1]:
                        fail(f"evidence.md de {name} no lista el cambio protegido {p}")
    print(f"INV-SDD-001: OK · {len(commits)} commits · paquetes {sorted(packets)} · retrospectivos {sorted(retro)}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        fail("uso: check_change.py <base> <head>")
    main(sys.argv[1], sys.argv[2])
