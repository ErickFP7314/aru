"""Mete errores a propósito en las reglas del pilar y exige que alguna prueba los atrape.

Uso: uv run python scripts/mutantes.py
"""

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).parent.parent / "src"
MUTANTES = [
    ("procedencia/_dato.py", "return max(procedencias", "return min(procedencias", "R1"),
    ("procedencia/_dato.py", "mas_debil(self.procedencia, otra)", "self.procedencia", "R1"),
    ("procedencia/_dato.py", "if not condicion(self.valor):", "if False:", "R2"),
    ("procedencia/_dato.py", "self.exigir(Procedencia.TESTIMONIAL)\n", "pass\n", "R3"),
    ("procedencia/_dato.py", "mas_debil(previa, procedencia)", "procedencia", "envolver"),
    ("procedencia/_dato.py", "_NIVEL[self] <= _NIVEL[minimo]", "_NIVEL[self] < 2", "R3"),
    ("aru/interprete.py", "actual.verificar(lambda _: cumple)", "actual", "R2"),
    ("aru/interprete.py", "veces.exigir(Procedencia.TESTIMONIAL)", "veces.valor", "R3"),
    (
        "aru/interprete.py",
        "veces.exigir(Procedencia.TESTIMONIAL)",
        "veces.exigir(Procedencia.NO_TESTIMONIAL)",
        "R3",
    ),
    ("aru/interprete.py", "return supuesto(", "return contado(", "R6"),
    ("aru/interprete.py", "if n is None else contado(", "if n is None else vivido(", "entrada"),
    ("aru/interprete.py", "contado(respuesta.strip())", "vivido(respuesta.strip())", "entrada"),
    ("aru/interprete.py", "if not (_menciona(", "if False and (_menciona(", "R2"),
    ("aru/interprete.py", "self._contar(i)  # un", "pass  # un", "presupuesto"),
    (
        "aru/parser.py",
        "return arbol.Si(inicio, fin, comparacion,",
        "return arbol.Verificar(inicio, fin, 'jakhu', comparacion,",
        "R2",
    ),  # noqa: E501
]


def main() -> int:
    vivos = 0
    for archivo, viejo, nuevo, regla in MUTANTES:
        ruta = RAIZ / archivo
        original = ruta.read_text("utf-8")
        if original.count(viejo) != 1:
            print(f"NO APLICA  {regla}: {viejo}")
            vivos += 1
            continue
        try:
            ruta.write_text(original.replace(viejo, nuevo), "utf-8")
            r = subprocess.run([sys.executable, "-m", "pytest", "-x"], capture_output=True)
        finally:
            ruta.write_text(original, "utf-8")
        if r.returncode == 0:
            vivos += 1
            print(f"VIVE       {regla}: {viejo} -> {nuevo}")
    print(f"{len(MUTANTES) - vivos} de {len(MUTANTES)} errores atrapados")
    return vivos


if __name__ == "__main__":
    sys.exit(main())
