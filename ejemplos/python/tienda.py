"""Un error clásico: cobrar con el precio que mandó el navegador.

El pedido llega de afuera y cualquiera puede cambiarlo. Con `procedencia`, el total hereda esa duda
y `cobrar` lo rechaza. Para ejecutarlo: uv run python ejemplos/python/tienda.py
"""

from procedencia import Dato, ProcedenciaInsuficiente, contado, exige

PRECIOS = {"papa": 12, "quinua": 25}  # los escribió la tienda: son testimoniales


@exige()
def cobrar(total: int) -> str:
    return f"Cobrado: {total} Bs"


def total_confiado(pedido: dict[str, Dato[int]]) -> Dato[int]:
    """Usa el precio que vino en el pedido."""
    return pedido["precio"] * pedido["cantidad"]


def total_cuidadoso(producto: str, pedido: dict[str, Dato[int]]) -> Dato[int]:
    """Busca el precio en la tienda y comprueba la cantidad."""
    cantidad = pedido["cantidad"].verificar(lambda n: 1 <= n <= 100)
    return PRECIOS[producto] * cantidad


if __name__ == "__main__":
    # Alguien abrió las herramientas del navegador y puso precio 1.
    pedido = {"precio": contado(1), "cantidad": contado(3)}
    try:
        print(cobrar(total_confiado(pedido)))
    except ProcedenciaInsuficiente as e:
        print(f"No se cobró: {e}")
    print(cobrar(total_cuidadoso("papa", pedido)))
