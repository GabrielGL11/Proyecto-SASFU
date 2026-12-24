import pytest

from sasfu.dominio.identificacion import Cedula, Pasaporte, crear_identificacion
from sasfu.errores import IdentificacionInvalida


def test_cedula_valida_y_provincia():
    c = Cedula("1713175071")          # 17 = Pichincha, dígito verificador correcto
    assert c.provincia == "Pichincha" and c.tipo == "CEDULA"


@pytest.mark.parametrize("malo", ["1713175072", "9913175071", "1763175071", "17131750", "17131A5071", ""])
def test_cedula_invalida(malo):
    with pytest.raises(IdentificacionInvalida):
        Cedula(malo)


def test_provincia_30_exterior():
    base = "300123456"
    assert Cedula(base + str(Cedula.digito_verificador(base))).provincia.startswith("Ecuatorianos")


def test_fabrica_sobrecargada():
    assert isinstance(crear_identificacion("1713175071"), Cedula)
    assert isinstance(crear_identificacion("AB123456"), Pasaporte)
    assert crear_identificacion(1713175071) == Cedula("1713175071")
    c = Cedula("1713175071")
    assert crear_identificacion(c) is c
    with pytest.raises(TypeError):
        crear_identificacion(3.5)


def test_pasaporte_no_acepta_diez_digitos_y_es_inmutable():
    with pytest.raises(IdentificacionInvalida):
        Pasaporte("1234567890")
    p = Pasaporte(" ab12345 ")
    assert p.valor == "AB12345"
    with pytest.raises(AttributeError):
        p.valor2 = "x"


def test_igualdad_por_valor():
    assert Cedula("1713175071") == crear_identificacion("1713175071")
    assert len({Cedula("1713175071"), crear_identificacion("1713175071")}) == 1
