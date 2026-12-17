"""Programas válidos al azar, para comparar lo que se avisa con lo que pasa."""

NOMBRES = ("jakhu", "suti", "uta", "total")


def programa(azar, tamano=4):
    return "\n".join(_bloque(azar, 0, tamano))


def _valor(azar, nivel=0):
    tipo = azar.choice("nnncca+" if nivel < 2 else "nc")
    if tipo == "n":
        return azar.choice(NOMBRES)
    if tipo == "c":
        return str(azar.randint(0, 4))
    if tipo == "a":
        return "(1-ta 3-ru {azar})"
    return f"({_valor(azar, nivel + 1)} {azar.choice('+-')} {_valor(azar, nivel + 1)})"


def _condicion(azar, nombre=None):
    return f"({nombre or _valor(azar)} {azar.choice('<>=')} {_valor(azar)})"


def _bloque(azar, nivel, tamano):
    sangria, lineas = "    " * nivel, []
    for _ in range(azar.randint(1, tamano)):
        nombre = azar.choice(NOMBRES)
        tipo = azar.choice(["guardar", "guardar", "pedir", "mostrar", "si", "verificar", "repetir"])
        if tipo == "guardar":
            lineas.append(f"{sangria}{nombre}-ru {_valor(azar)} {{guardar}}.")
        elif tipo == "pedir":
            lineas.append(f'{sangria}"¿n?" {{preguntar}}.')
            lineas.append(f"{sangria}{nombre}-ru {{respuesta}} {{guardar}}.")
        elif tipo == "mostrar":
            lineas.append(f"{sangria}{_valor(azar)} {{mostrar}}.")
        elif nivel >= 3:
            continue
        elif tipo == "repetir":
            lineas.append(f"{sangria}{_valor(azar)} {{vez}}")
            lineas += _bloque(azar, nivel + 1, tamano)
        else:
            if tipo == "si":
                lineas.append(f"{sangria}{_condicion(azar)}-{{si}}")
            else:
                lineas.append(f"{sangria}{nombre} {_condicion(azar, nombre)} {{verificar}}.")
            if tipo == "si" or azar.random() < 0.7:
                lineas += _bloque(azar, nivel + 1, tamano)
            if azar.random() < 0.5:
                lineas += [f"{sangria}{{si_no}}", *_bloque(azar, nivel + 1, tamano)]
    return lineas or [f"{sangria}1 {{mostrar}}."]
