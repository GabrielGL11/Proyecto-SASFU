"""Prueba de la vista Tkinter sin intervención humana (se omite si no hay Tkinter o pantalla)."""
from unittest import mock

import pytest

tk = pytest.importorskip("tkinter")

from sasfu.controladores.controlador import ControladorSASFU
from sasfu.persistencia.base_datos import BaseDatosSQLite
from tests.ayudas import CSV, DIA_EVAL, HOY, Reloj, identificacion
from sasfu.aplicacion import crear_aplicacion


def _hijos(w):
    for h in w.winfo_children():
        yield h
        yield from _hijos(h)


@pytest.fixture
def vista():
    from sasfu.vistas.grafica import VistaGrafica
    reloj = Reloj(HOY)
    app = crear_aplicacion(BaseDatosSQLite(":memory:"), iteraciones_hash=1000, ahora=reloj)
    app.autenticacion.crear_administrador("admin", "Admin2026")
    try:
        v = VistaGrafica(ControladorSASFU(app, ahora=reloj))
    except tk.TclError:
        pytest.skip("No hay pantalla disponible (use xvfb-run)")
    v.mensajes = []
    v._info = lambda t: v.mensajes.append(("info", t))
    v._error = lambda t: v.mensajes.append(("error", t))
    v._confirmar = lambda t: True
    v.reloj = reloj
    yield v
    v.raiz.destroy()


def _boton(v, texto):
    return next(w for w in _hijos(v._pantalla) if w.winfo_class() == "TButton" and texto in str(w.cget("text")))


def _entradas(v):
    return [w for w in _hijos(v._pantalla) if w.winfo_class() == "TEntry"]


def _entrar(v, usuario, clave):
    v._cambiar(v._login)
    v.e_usuario.insert(0, usuario)
    v.e_clave.insert(0, clave)
    v._seguro(v._ingresar)()


def _cambiar_clave(v, actual, nueva):
    for e, t in zip(_entradas(v), (actual, nueva, nueva)):
        e.insert(0, t)
    _boton(v, "Guardar").invoke()


def _escribir(entrada, texto):
    entrada.state(["!disabled"])
    entrada.delete(0, "end")
    entrada.insert(0, texto)


def test_flujo_grafico_completo(vista, tmp_path):
    v, c = vista, vista._c
    ident = identificacion(1)

    # 1. el administrador prepara todo desde la interfaz
    _entrar(v, "admin", "Admin2026")
    _cambiar_clave(v, "Admin2026", "NuevaClave1")
    assert [v._libro.tab(i, "text") for i in range(v._libro.index("end"))][0] == "Proceso"   # sin proceso aún: no falla
    with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(CSV)):
        _boton(v, "Cargar CSV").invoke()
    assert "Registro Nacional" in v.mensajes[-1][1] and "300" in v.mensajes[-1][1]
    ent = _entradas(v)[-5:]                                    # código + 4 fechas
    for e, t in zip(ent, ("2026-2", "2026-06-23", "2026-07-11", "2026-07-28", "2026-08-08")):
        _escribir(e, t)
    _boton(v, "Guardar cronograma").invoke()
    assert v.mensajes[-1] == ("info", "Cronograma guardado.")
    assert c.estado_proceso()["codigo"] == "2026-2"
    c.cerrar_sesion()
    _entrar(v, ident, ident)                                   # aún no habilitado: no entra
    assert v.mensajes[-1][0] == "error" and "habilitado" in v.mensajes[-1][1]
    _entrar(v, "admin", "NuevaClave1")
    _boton(v, "Habilitar").invoke()
    assert c.estado_proceso()["habilitado"]
    assert not any("Examen" == v._libro.tab(i, "text") for i in range(v._libro.index("end")))  # simulador apagado
    c.cerrar_sesion()

    # 2. el aspirante: primer ingreso con su identificación (la cuenta se activa sola)
    _entrar(v, ident, "incorrecta")
    assert v.mensajes[-1][0] == "error" and "incorrectos" in v.mensajes[-1][1]
    v.e_clave.delete(0, "end")
    v.e_clave.insert(0, ident)
    v._seguro(v._ingresar)()
    _cambiar_clave(v, ident, "Clave2026x")
    assert not c.sesion.debe_cambiar_contrasena
    correo, telefono = _entradas(v)                            # pantalla de contacto obligatorio
    _boton(v, "Guardar y continuar").invoke()
    assert v.mensajes[-1][0] == "error"                        # sin contacto no pasa
    _escribir(telefono, "0991234567")
    _boton(v, "Guardar y continuar").invoke()
    assert c.contacto_completo() and v._libro.tab(0, "text") == "Mis datos"
    c.inscribirse("Ciencias de la Salud", "Medicina", "Manta")

    # 3. el administrador carga las notas desde archivo y publica
    c.cerrar_sesion()
    v.reloj.t = DIA_EVAL
    _entrar(v, "admin", "NuevaClave1")
    f = tmp_path / "moodle.csv"
    f.write_text(f"identificacion,nota\n{ident},800\n", encoding="utf-8")
    with mock.patch("tkinter.filedialog.askopenfilename", return_value=str(f)):
        _boton(v, "Cargar notas").invoke()
    assert "1 nuevas" in v.mensajes[-1][1]
    _boton(v, "Publicar resultados").invoke()
    assert v.mensajes[-1][0] == "error" and "cerrar evaluación" in v.mensajes[-1][1]      # primero se cierra
    v.reloj.t = v.reloj.t.replace(month=8, day=9)
    _boton(v, "Cerrar evaluación").invoke()
    _boton(v, "Publicar resultados").invoke()
    assert "1 aspirantes" in v.mensajes[-1][1]
    c.cerrar_sesion()
    _entrar(v, ident, "Clave2026x")
    assert c.nota_examen() == 800.0
