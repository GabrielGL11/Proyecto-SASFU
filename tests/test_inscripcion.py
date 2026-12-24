import pytest

from sasfu.dominio.usuario import Administrador, Rol
from sasfu.errores import (ContrasenaInvalida, CredencialesInvalidas, PermisoDenegado, ProcesoNoHabilitado,
                           ValidacionInscripcion)
from tests.ayudas import identificacion, preparar_app, entrar_aspirante


def test_primer_ingreso_activa_la_cuenta_desde_el_registro_y_obliga_a_cambiar_clave(bd):
    app, _, _ = preparar_app(bd)
    ident = identificacion(1)
    assert not app.autenticacion.existe_cuenta(ident)                  # nadie la creó antes
    sesion = app.autenticacion.iniciar_sesion(ident, ident)
    assert app.autenticacion.existe_cuenta(ident)
    assert sesion.debe_cambiar_contrasena and sesion.usuario.rol is Rol.ASPIRANTE
    guardada = app.autenticacion._cuentas.buscar(ident)
    assert ident not in guardada.hash_contrasena and guardada.hash_contrasena.startswith("pbkdf2$")
    with pytest.raises(ContrasenaInvalida):
        app.autenticacion.cambiar_contrasena(ident, ident, ident)
    with pytest.raises(ContrasenaInvalida):
        app.autenticacion.cambiar_contrasena(ident, ident, "corta1")
    with pytest.raises(CredencialesInvalidas):
        app.autenticacion.cambiar_contrasena(ident, "equivocada", "Nueva2026x")
    app.autenticacion.cambiar_contrasena(ident, ident, "Nueva2026x")
    assert not app.autenticacion.iniciar_sesion(ident, "Nueva2026x").debe_cambiar_contrasena
    with pytest.raises(CredencialesInvalidas):
        app.autenticacion.iniciar_sesion(ident, ident)                 # la clave inicial ya no sirve


@pytest.mark.parametrize("usuario,clave", [("1713175071", "1713175071"),   # cédula válida que no consta en el registro
                                           ("1713175072", "1713175072"),   # cédula inválida
                                           ("nadie", "x")])
def test_quien_no_consta_en_el_registro_no_entra(bd, usuario, clave):
    app, *_ = preparar_app(bd)
    with pytest.raises(CredencialesInvalidas, match="incorrectos"):
        app.autenticacion.iniciar_sesion(usuario, clave)
    assert not app.autenticacion.existe_cuenta(usuario)


def test_clave_distinta_a_la_identificacion_no_activa_cuenta(bd):
    app, *_ = preparar_app(bd)
    ident = identificacion(1)
    with pytest.raises(CredencialesInvalidas):
        app.autenticacion.iniciar_sesion(ident, "otra")
    assert not app.autenticacion.existe_cuenta(ident)


def test_aspirantes_no_entran_hasta_que_el_admin_habilita(bd):
    app, _, admin = preparar_app(bd, habilitar=False)
    with pytest.raises(ProcesoNoHabilitado):
        app.autenticacion.iniciar_sesion(identificacion(1), identificacion(1))
    assert not app.autenticacion.existe_cuenta(identificacion(1))      # ni siquiera se activó
    app.autenticacion.crear_administrador("admin", "Admin2026")
    assert app.autenticacion.iniciar_sesion("admin", "Admin2026").usuario.rol is Rol.ADMINISTRADOR
    app.proceso.habilitar(admin)
    assert entrar_aspirante(app, 1).usuario == identificacion(1)


def test_habilitar_exige_registro_cargado(bd):
    app, _, admin = preparar_app(bd, habilitar=False, cargar_registro=False)
    from sasfu.errores import ErrorSASFU
    with pytest.raises(ErrorSASFU, match="Registro Nacional"):
        app.proceso.habilitar(admin)


def test_inscripcion_exige_contacto_y_valida_la_oferta(bd):
    app, _, _ = preparar_app(bd)
    a = entrar_aspirante(app, 1)
    cat = app.catalogo
    fac = cat.facultades()[0]
    carrera, sede = cat.carreras(fac)[0], cat.sedes()[0]
    with pytest.raises(ValidacionInscripcion, match="correo o un teléfono"):
        app.inscripcion.inscribir(a, fac, carrera, sede)
    app.perfil.actualizar(a, telefono="0991234567")
    with pytest.raises(ValidacionInscripcion):
        app.inscripcion.inscribir(a, fac, "Carrera inventada", sede)
    with pytest.raises(ValidacionInscripcion):
        app.inscripcion.inscribir(a, fac, carrera, "Sede inventada")
    i = app.inscripcion.inscribir(a, fac, carrera, sede)
    assert i.id and app.inscripcion.mi_inscripcion(a).carrera == carrera
    with pytest.raises(ValidacionInscripcion):
        app.inscripcion.inscribir(a, fac, carrera, sede)               # duplicada


def test_inscripcion_cerrada_y_admin_no_puede(bd):
    app, reloj, admin = preparar_app(bd)
    from datetime import datetime
    a = entrar_aspirante(app, 1)
    app.perfil.actualizar(a, correo="a@b.com")
    reloj.t = datetime(2026, 7, 20, 10, 0)                              # entre inscripción y evaluación
    fac = app.catalogo.facultades()[0]
    with pytest.raises(ValidacionInscripcion, match="no está abierta"):
        app.inscripcion.inscribir(a, fac, app.catalogo.carreras(fac)[0], app.catalogo.sedes()[0])
    with pytest.raises(PermisoDenegado):
        app.inscripcion.inscribir(Administrador("admin", "admin"), fac, app.catalogo.carreras(fac)[0],
                                  app.catalogo.sedes()[0])
