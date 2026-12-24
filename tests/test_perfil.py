import pytest

from sasfu.errores import PermisoDenegado, ValidacionPerfil
from tests.ayudas import entrar_aspirante, preparar_app


@pytest.fixture
def mundo(bd):
    app, reloj, admin = preparar_app(bd)
    return app, entrar_aspirante(app, 1), admin


def test_datos_vienen_del_registro_hasta_que_el_aspirante_corrige(mundo):
    app, a, _ = mundo
    antes = app.perfil.datos(a)
    assert (antes.nombres, antes.apellidos) == (a.registro.nombres, a.registro.apellidos)
    assert not antes.contacto_completo
    despues = app.perfil.actualizar(a, nombres="  María   José ", correo="MARIA@Correo.com")
    assert despues.nombres == "María José" and despues.correo == "maria@correo.com" and despues.contacto_completo
    assert a.registro.nombres != "María José"                          # el dato original se conserva


def test_cada_cambio_queda_registrado(mundo):
    app, a, _ = mundo
    app.perfil.actualizar(a, correo="uno@dominio.com", telefono="0991234567")
    app.perfil.actualizar(a, correo="dos@dominio.com")
    app.perfil.actualizar(a, correo="dos@dominio.com")                  # sin cambio: no registra
    historial = [(c.campo, c.anterior, c.nuevo) for c in app.perfil._perfiles.cambios(a.usuario)]
    assert historial == [("correo", None, "uno@dominio.com"), ("telefono", None, "0991234567"),
                         ("correo", "uno@dominio.com", "dos@dominio.com")]


@pytest.mark.parametrize("campo,valor", [("correo", "sin-arroba"), ("correo", "a@b"), ("telefono", "12345"),
                                         ("telefono", "0891234567"), ("telefono", "09912345678"),
                                         ("nombres", "J"), ("nombres", "Juan123"), ("apellidos", "X" * 61)])
def test_validaciones(mundo, campo, valor):
    app, a, _ = mundo
    with pytest.raises(ValidacionPerfil):
        app.perfil.actualizar(a, **{campo: valor})


def test_basta_un_contacto_pero_no_se_puede_quedar_sin_ninguno(mundo):
    app, a, _ = mundo
    with pytest.raises(ValidacionPerfil, match="al menos un medio"):
        app.perfil.actualizar(a, nombres="Pedro")                       # sin contacto todavía
    app.perfil.actualizar(a, telefono="0991234567")                     # solo teléfono alcanza
    assert app.perfil.contacto_completo(a)
    app.perfil.actualizar(a, correo="a@b.com")
    app.perfil.actualizar(a, telefono="")                               # puede borrar uno si queda el otro
    with pytest.raises(ValidacionPerfil):
        app.perfil.actualizar(a, correo="")                             # pero no quedar sin ninguno


def test_no_se_pueden_editar_datos_del_registro(mundo):
    app, a, _ = mundo
    for campo in ("identificacion", "nota_grado", "fecha_nacimiento", "nacionalidad", "banderas"):
        with pytest.raises(ValidacionPerfil, match="no se pueden modificar"):
            app.perfil.actualizar(a, **{campo: "x"})


def test_reportar_dato_incorrecto_y_atenderlo(mundo):
    app, a, admin = mundo
    with pytest.raises(ValidacionPerfil):
        app.perfil.reportar(a, "campo_raro", "algo está mal aquí")
    with pytest.raises(ValidacionPerfil):
        app.perfil.reportar(a, "nota_grado", "no")
    app.perfil.reportar(a, "nota_grado", "Mi nota de grado es 9.50, no la que aparece")
    pendientes = app.perfil.reportes_pendientes(admin)
    assert len(pendientes) == 1 and pendientes[0].campo == "nota_grado" and pendientes[0].identificacion == a.usuario
    with pytest.raises(PermisoDenegado):
        app.perfil.reportes_pendientes(a)
    app.perfil.atender(admin, pendientes[0].id)
    assert app.perfil.reportes_pendientes(admin) == []
