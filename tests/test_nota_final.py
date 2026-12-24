from datetime import date

import pytest

from sasfu.dominio.accion_afirmativa import AccionAfirmativa as AA
from sasfu.dominio.ciudadano import RegistroCiudadano
from sasfu.dominio.identificacion import Cedula
from sasfu.dominio.nota import CalculadoraNotaFinal, ConfiguracionPuntaje
from sasfu.errores import ConfiguracionBloqueada, ErrorSASFU, PermisoDenegado
from tests.ayudas import DIA_EVAL, aspirante_listo, preparar_app


def registro(nota_grado, *banderas):
    return RegistroCiudadano(Cedula("1713175071"), "P", "Q", date(2007, 1, 1), "Ecuador", "Ecuatoriana",
                             nota_grado, {b: 1 for b in banderas})


def test_ejemplo_del_instructivo_667_903_mas_10_da_795():
    n = CalculadoraNotaFinal().calcular(registro(9.03, AA.TERRITORIALIDAD), 667, ConfiguracionPuntaje("x"))
    assert (n.base, n.puntos_accion_afirmativa, n.nota_final) == (785.0, 10.0, 795.0)


def test_puntos_y_tope_de_vulnerabilidad():
    todas = [c for c in AA if c.bloque.value == "vulnerabilidad"]            # 7 x 5 = 35
    cfg = ConfiguracionPuntaje("x")
    assert CalculadoraNotaFinal().calcular(registro(8, *todas), 500, cfg).puntos_accion_afirmativa == 35
    cfg.puntos[AA.DISCAPACIDAD] = 20                                          # 50 > tope 35
    assert CalculadoraNotaFinal().calcular(registro(8, *todas), 500, cfg).puntos_accion_afirmativa == 35
    cfg.tope_vulnerabilidad = 40
    assert CalculadoraNotaFinal().calcular(registro(8, *todas), 500, cfg).puntos_accion_afirmativa == 40
    assert CalculadoraNotaFinal().calcular(registro(8), 500, cfg).nota_final == 650     # sin banderas: sin puntos


def test_pesos_deben_sumar_uno():
    cfg = ConfiguracionPuntaje("x", peso_examen=0.7, peso_grado=0.5)
    with pytest.raises(ValueError):
        CalculadoraNotaFinal().calcular(registro(8), 500, cfg)
    cfg = ConfiguracionPuntaje("x", peso_examen=0.7, peso_grado=0.3)
    assert CalculadoraNotaFinal().calcular(registro(8), 500, cfg).base == 590


@pytest.fixture
def mundo(bd):
    app, reloj, admin = preparar_app(bd, simulador=True)
    return app, reloj, admin


def test_solo_admin_edita_y_queda_auditoria(mundo):
    app, _, admin = mundo
    a = aspirante_listo(app, 1, "Artes")
    with pytest.raises(PermisoDenegado):
        app.configuracion.editar(a, peso_examen=0.6, peso_grado=0.4)
    cfg = app.configuracion.editar(admin, peso_examen=0.6, peso_grado=0.4, puntos={AA.RURALIDAD: 8})
    assert (cfg.peso_examen, cfg.puntos[AA.RURALIDAD]) == (0.6, 8)
    assert app.configuracion.ver().peso_grado == 0.4                          # el aspirante solo lee
    assert [c.campo for c in app.configuracion.auditoria(admin)] == ["peso_examen", "peso_grado", "puntos.RURALIDAD"]
    with pytest.raises(ValueError):                                            # pesos que no suman 1: no guarda
        app.configuracion.editar(admin, peso_examen=0.9)
    assert app.configuracion.ver().peso_examen == 0.6
    with pytest.raises(PermisoDenegado):
        app.configuracion.auditoria(a)


def test_flujo_completo_publicar_bloquea_y_aspirante_ve_su_nota_final(mundo):
    app, reloj, admin = mundo
    a = aspirante_listo(app, 1, "Ciencias de la Salud")
    reloj.t = DIA_EVAL
    intento = app.examen.iniciar(a)
    for p in intento.preguntas[:20]:
        app.examen.responder(a, p.orden, p.orden_opciones.index(p.pregunta.correcta))
    app.examen.finalizar(a)
    assert app.notas.nota_de(a) == 220.0                                       # nota del examen visible ya
    assert app.resultados.mi_resultado(a) is None                              # la final aún no
    with pytest.raises(ErrorSASFU, match="terminó"):
        app.resultados.publicar(admin)                                         # evaluación aún abierta
    with pytest.raises(PermisoDenegado):
        app.resultados.cerrar_evaluacion(a)
    app.resultados.cerrar_evaluacion(admin)
    assert app.resultados.publicar(admin) == 1
    r = app.resultados.mi_resultado(a)
    esperado = CalculadoraNotaFinal().calcular(a.registro, 220.0, ConfiguracionPuntaje("2026-2"))
    assert r.nota_final == esperado.nota_final and r.nota_examen == 220.0
    assert app.resultados.reporte(admin)[0].identificacion == a.usuario
    with pytest.raises(ConfiguracionBloqueada):
        app.configuracion.editar(admin, peso_examen=0.6, peso_grado=0.4)       # bloqueada tras publicar
    with pytest.raises(ErrorSASFU):
        app.resultados.publicar(admin)                                         # no se publica dos veces


def test_cerrar_evaluacion_califica_intentos_en_curso(mundo):
    app, reloj, admin = mundo
    a = aspirante_listo(app, 1, "Artes")
    reloj.t = DIA_EVAL
    app.examen.iniciar(a)
    assert app.resultados.cerrar_evaluacion(admin) == 1
    assert app.notas.nota_de(a) == 0.0
