import random
from datetime import timedelta

import pytest

from sasfu.dominio.catalogo import Area
from sasfu.dominio.examen import (EstructuraReducida, EstructuraUleam, FabricaEstructura, Materia, Pregunta,
                                  SelectorPreguntas)
from sasfu.errores import ErrorSASFU, ExamenNoDisponible, PermisoDenegado
from tests.ayudas import BANCO, DIA_EVAL, aspirante_listo, preparar_app


@pytest.fixture
def mundo(bd):
    app, reloj, admin = preparar_app(bd, simulador=True)
    return app, reloj, admin


def test_estructura_uleam_suma_1000():
    for area in Area:
        bloques = EstructuraUleam().bloques(area)
        assert sum(b.cantidad for b in bloques) == 80
        assert sum(b.cantidad * b.puntos for b in bloques) == 1000
    assert {b.materia for b in EstructuraUleam().bloques(Area.SALUD)} == {
        Materia.VERBAL, Materia.NUMERICO, Materia.BIOLOGIA, Materia.QUIMICA}
    assert isinstance(FabricaEstructura.crear("reducida"), EstructuraReducida)
    with pytest.raises(ValueError):
        FabricaEstructura.crear("otra")


def test_importar_banco_solo_admin_y_sin_duplicados(mundo):
    app, _, admin = mundo
    assert sum(app.banco.resumen().values()) == 300
    res = app.banco.importar_csv(admin, BANCO)
    assert res.agregadas == 0 and res.repetidas == 300 and not res.errores
    a = aspirante_listo(app, 1)
    with pytest.raises(PermisoDenegado):
        app.banco.importar_csv(a, BANCO)


def test_sin_simulador_no_hay_examen_en_la_app(bd):
    app, reloj, admin = preparar_app(bd)                                 # simulador inactivo
    a = aspirante_listo(app, 1)
    reloj.t = DIA_EVAL
    with pytest.raises(ExamenNoDisponible, match="plataforma de evaluación"):
        app.examen.iniciar(a)


def test_activar_simulador_exige_banco_al_habilitar(bd):
    app, _, admin = preparar_app(bd, habilitar=False)
    app.proceso.activar_simulador(admin, True)
    with pytest.raises(ErrorSASFU, match="cargar preguntas"):
        app.proceso.habilitar(admin)


def test_cada_aspirante_recibe_preguntas_distintas_y_se_guardan(mundo):
    app, reloj, _ = mundo
    a1, a2 = aspirante_listo(app, 1), aspirante_listo(app, 2)
    reloj.t = DIA_EVAL
    i1, i2 = app.examen.iniciar(a1), app.examen.iniciar(a2)
    ids1, ids2 = [p.pregunta.id for p in i1.preguntas], [p.pregunta.id for p in i2.preguntas]
    assert len(ids1) == len(ids2) == 80 and len(set(ids1)) == 80
    assert ids1 != ids2                                                  # sorteo distinto por aspirante
    assert app.examen.iniciar(a1).id == i1.id                            # no se vuelve a sortear
    recargado = app.examen._intentos.buscar(a1.usuario, "2026-2")
    assert [p.pregunta.id for p in recargado.preguntas] == ids1
    assert [p.orden_opciones for p in recargado.preguntas] == [p.orden_opciones for p in i1.preguntas]


def _responder_bien(app, a, intento, cuantas=None):
    for p in intento.preguntas[:cuantas]:
        app.examen.responder(a, p.orden, p.orden_opciones.index(p.pregunta.correcta))


def test_calificacion_perfecta_y_nota_registrada_en_notas(mundo):
    app, reloj, _ = mundo
    a = aspirante_listo(app, 1, "Ingeniería, Industria y Arquitectura")
    reloj.t = DIA_EVAL
    intento = app.examen.iniciar(a)
    assert app.notas.nota_de(a) is None                                  # aún no rinde
    _responder_bien(app, a, intento)
    assert app.examen.finalizar(a).nota == 1000.0
    assert app.notas.nota_de(a) == 1000.0                                # se ve al terminar
    with pytest.raises(ExamenNoDisponible):
        app.examen.responder(a, 1, 0)
    with pytest.raises(ExamenNoDisponible):
        app.examen.iniciar(a)


def test_nota_parcial_ponderada_y_cero_sin_responder(mundo):
    app, reloj, _ = mundo
    a1, a2 = aspirante_listo(app, 1), aspirante_listo(app, 2, "Artes")
    reloj.t = DIA_EVAL
    _responder_bien(app, a1, app.examen.iniciar(a1), cuantas=20)         # 20 generales x 11 = 220
    assert app.examen.finalizar(a1).nota == 220.0
    app.examen.iniciar(a2)
    assert app.examen.finalizar(a2).nota == 0.0


def test_fuera_de_fecha_no_inicia(mundo):
    app, _, _ = mundo
    a = aspirante_listo(app, 1)
    with pytest.raises(ExamenNoDisponible, match="no está abierta"):
        app.examen.iniciar(a)                                            # 5-jul: aún es inscripción


def test_tiempo_agotado_califica_con_lo_respondido(mundo):
    app, reloj, _ = mundo
    a = aspirante_listo(app, 1)
    reloj.t = DIA_EVAL
    intento = app.examen.iniciar(a)
    _responder_bien(app, a, intento, cuantas=1)
    reloj.t = DIA_EVAL + timedelta(minutes=121)
    with pytest.raises(ExamenNoDisponible, match="tiempo"):
        app.examen.responder(a, 2, 0)
    assert app.notas.nota_de(a) == 11.0                                  # solo 1 verbal acertada (11 pts)


def test_selector_exige_banco_y_se_limita_a_lo_disponible():
    selector = SelectorPreguntas(random.Random(1))
    with pytest.raises(ExamenNoDisponible, match="no tiene preguntas"):
        selector.sortear(EstructuraUleam(), Area.SALUD, {})
    pocas = {m: [Pregunta(m, f"{m.name}{i}", ("a", "b", "c", "d"), 0) for i in range(3)] for m in Materia}
    assert len(selector.sortear(EstructuraUleam(), Area.SALUD, pocas)) == 12
