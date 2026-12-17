"""La biblioteca `procedencia`: cada dato sabe cómo se supo."""

import itertools
import sys

import pytest

from procedencia import (
    Dato,
    Procedencia,
    ProcedenciaInsuficiente,
    VerificacionFallida,
    contado,
    exige,
    mas_debil,
    supuesto,
    texto,
    vivido,
)

T, N, S = Procedencia.TESTIMONIAL, Procedencia.NO_TESTIMONIAL, Procedencia.SUPUESTO


def par(d):
    return d.valor, d.procedencia


def test_mas_debil_es_un_orden():
    for a, b, c in itertools.product(Procedencia, repeat=3):
        assert mas_debil(a, b) is mas_debil(b, a)
        assert mas_debil(a, mas_debil(b, c)) is mas_debil(mas_debil(a, b), c)
        assert mas_debil(a, a) is a
        assert mas_debil(T, a) is a
        assert mas_debil(S, a) is S


def test_combinar_baja_al_mas_debil():
    assert par(vivido(2) + vivido(3)) == (5, T)
    assert par(vivido(2) + contado(3)) == (5, N)
    assert par(contado(2) * supuesto(3)) == (6, S)
    assert par(supuesto(9) - 4) == (5, S)


def test_un_valor_comun_cuenta_como_propio_del_programa():
    assert par(1 + contado(2)) == (3, N)
    assert par(10 - contado(2)) == (8, N)
    assert par(1 + vivido(2)) == (3, T)


def test_comparar_conserva_la_procedencia_y_sirve_en_un_if():
    menor = contado(3) < 10
    assert par(menor) == (True, N)
    assert bool(menor) is True
    assert bool(contado(3) == 4) is False
    assert contado(3) != 4


def test_una_condicion_comun_no_sube_nada():
    edad = contado(3)
    if edad < 10:
        assert edad.procedencia is N


def test_verificar_es_la_unica_forma_de_subir():
    assert par(contado(3).verificar(lambda v: v < 10)) == (3, T)
    assert par(supuesto(3).verificar(lambda v: v < 10)) == (3, T)


def test_verificar_no_cambia_el_dato_original():
    original = contado(3)
    original.verificar(lambda v: True)
    assert original.procedencia is N


def test_verificar_falla_con_un_error_que_dice_el_valor():
    with pytest.raises(VerificacionFallida, match="25"):
        contado(25).verificar(lambda v: v < 10)


def test_envolver_dos_veces_no_fortalece():
    assert par(vivido(contado(3))) == (3, N)
    assert par(contado(supuesto(3))) == (3, S)
    assert par(contado(vivido(3))) == (3, N)


def test_aplicar_convierte_y_conserva_la_procedencia():
    assert par(contado(" 12 ").aplicar(str.strip).aplicar(int)) == (12, N)


def test_repetir_exige_un_dato_testimonial():
    veces = contado("3").aplicar(int)
    with pytest.raises(ProcedenciaInsuficiente, match="verificar"):
        range(veces)
    assert len(range(veces.verificar(lambda v: v < 10))) == 3


def test_int_no_sirve_para_esquivar_la_regla():
    with pytest.raises(ProcedenciaInsuficiente):
        int(contado(3))
    with pytest.raises(ProcedenciaInsuficiente):
        ["a", "b"][contado(1)]


def test_mostrar_conserva_la_marca():
    assert str(vivido(5)) == "5"
    assert str(contado(5)) == "5 [no testimonial]"
    assert f"{supuesto(5)}" == "5 [supuesto]"


def test_un_dato_no_se_puede_modificar_ni_usar_como_clave():
    with pytest.raises(AttributeError):
        vivido(5).procedencia = N
    with pytest.raises(TypeError):
        hash(vivido(5))


def test_exige_rechaza_lo_no_verificado_y_entrega_el_valor_desnudo():
    @exige(T)
    def borrar(ruta, *, veces=1):
        return ruta, veces

    assert borrar("a.txt") == ("a.txt", 1)
    assert borrar(vivido("a.txt"), veces=vivido(2)) == ("a.txt", 2)
    with pytest.raises(ProcedenciaInsuficiente, match="ruta"):
        borrar(contado("a.txt"))
    with pytest.raises(ProcedenciaInsuficiente, match="veces"):
        borrar("a.txt", veces=supuesto(2))


def test_exige_acepta_un_minimo_menor():
    @exige(N)
    def mostrar(x):
        return x

    assert mostrar(contado(1)) == 1
    with pytest.raises(ProcedenciaInsuficiente):
        mostrar(supuesto(1))


def test_tipos_incompatibles_fallan_como_en_python():
    with pytest.raises(TypeError):
        contado("a") + 1
    assert isinstance(contado(1), Dato)


def test_exige_revisa_tambien_args_y_kwargs_variables():
    @exige(T)
    def unir(*partes, **extra):
        return partes, extra

    assert unir(vivido(1), 2, a=vivido(3)) == ((1, 2), {"a": 3})
    with pytest.raises(ProcedenciaInsuficiente):
        unir(1, contado(2))
    with pytest.raises(ProcedenciaInsuficiente, match="a es"):
        unir(a=contado(2))


def test_signo_potencia_y_valor_absoluto():
    assert par(-contado(3)) == (-3, N)
    assert par(abs(supuesto(-3))) == (3, S)
    assert par(contado(3) ** 2) == (9, N)
    assert par(2 ** contado(3)) == (8, N)


def test_sumar_una_lista_conserva_el_mas_debil():
    assert par(sum([vivido(1), contado(2), 3])) == (6, N)


def test_el_formato_se_aplica_al_valor_y_la_marca_queda():
    assert f"{contado(3.14159):.2f}" == "3.14 [no testimonial]"
    assert f"{vivido(3.14159):.2f}" == "3.14"


def test_textos():
    assert par("hola " + contado("Ana")) == ("hola Ana", N)
    assert par(contado("%s-%s") % ("a", "b")) == ("a-b", N)


def test_no_se_puede_recorrer_ni_medir_sin_decirlo():
    """Lo que Dato no sabe hacer falla fuerte, en vez de perder la marca en silencio."""
    for f in (len, list, sorted):
        with pytest.raises(TypeError):
            f(contado("123"))
    with pytest.raises(ProcedenciaInsuficiente):
        float(contado(1.5))
    assert par(contado("123").aplicar(len)) == (3, N)


def test_comparar_datos_entre_si():
    assert par(max(contado(3), vivido(5))) == (5, T)
    assert [d.valor for d in sorted([contado(3), vivido(1)])] == [1, 3]


def test_se_puede_copiar_y_guardar():
    import copy
    import pickle

    original = contado([1, 2])
    for copia in (copy.deepcopy(original), pickle.loads(pickle.dumps(original))):
        assert par(copia) == ([1, 2], N)


def test_exige_conserva_nombre_y_documentacion():
    @exige()
    def cobrar(total):
        """Cobra."""

    assert (cobrar.__name__, cobrar.__doc__) == ("cobrar", "Cobra.")


def test_exige_tambien_revisa_los_valores_por_defecto():
    @exige()
    def reintentar(veces=supuesto(3)):  # noqa: B008
        return veces

    with pytest.raises(ProcedenciaInsuficiente, match="veces es supuesto"):
        reintentar()
    assert reintentar(2) == 2


def test_exige_en_metodos_y_funciones_async():
    import asyncio

    class Caja:
        @exige()
        def cobrar(self, total):
            return total

        @exige()
        async def cobrar_luego(self, total):
            return total

    assert Caja().cobrar(vivido(5)) == 5
    assert asyncio.run(Caja().cobrar_luego(vivido(5))) == 5
    with pytest.raises(ProcedenciaInsuficiente):
        Caja().cobrar_luego(contado(5))


def test_exige_informa_los_argumentos_que_faltan_como_python():
    @exige()
    def cobrar(total):
        return total

    with pytest.raises(TypeError, match="total"):
        cobrar()


def test_un_texto_armado_con_mas_no_pierde_la_marca():
    assert par("/tmp/" + contado("x") + "/a") == ("/tmp/x/a", N)


@pytest.mark.skipif(sys.version_info < (3, 14), reason="las plantillas t-string son de Python 3.14")
def test_una_plantilla_conserva_la_procedencia_de_lo_que_lleva_adentro():
    def armar(codigo, **datos):
        return texto(eval(codigo, datos))

    assert par(armar("t'hola {n}'", n=contado("Ana"))) == ("hola Ana", N)
    assert par(armar("t'{a:.1f} y {b!r}'", a=vivido(2.55), b="x")) == ("2.5 y 'x'", T)
    assert par(armar("t'{a}{b}'", a=contado(1), b=supuesto(2))) == ("12", S)
    assert par(armar("t'fijo'")) == ("fijo", T)


def test_texto_rechaza_un_fstring():
    """Un f-string ya perdió la marca cuando llega: aceptarlo sería mentir."""
    with pytest.raises(TypeError, match="plantilla"):
        texto(f"hola {contado('Ana')}")
