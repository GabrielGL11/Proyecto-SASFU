"""Recorrido de extremo a extremo a través de la vista de consola con entradas simuladas."""
import json

import pytest

from sasfu.controladores.controlador import ControladorSASFU
from sasfu.vistas.consola import VistaConsola
from tests.ayudas import BANCO, CSV, DIA_EVAL, identificacion, preparar_app


@pytest.fixture
def sistema(bd):
    app, reloj, admin = preparar_app(bd, habilitar=False, cargar_registro=False)
    app.autenticacion.crear_administrador("admin", "Admin2026")

    def correr(entradas, claves=()):
        e, k, salida = iter(entradas), iter(claves), []
        c = ControladorSASFU(app, ahora=reloj)
        VistaConsola(c, entrada=lambda _="": next(e), clave=lambda _="": next(k), salida=salida.append).ejecutar()
        return "\n".join(map(str, salida))
    return correr, reloj, app


def test_recorrido_completo_por_consola(sistema, tmp_path):
    correr, reloj, app = sistema
    ident = identificacion(1)
    # 1) nada cargado: nadie consta en el registro, el aspirante no entra
    assert "Usuario o contraseña incorrectos" in correr(["1", ident, "0"], [ident])
    # 2) el admin entra (cambio obligatorio de clave), revisa la lista de pasos y carga el registro
    out = correr(["1", "admin", "1", "2", str(CSV), "0", "0"], ["Admin2026", "Admin2026", "NuevaClave1"])
    assert "Debe cambiar su contraseña" in out and "300 nuevas" in out and "○ 5. Habilitar el proceso" in out
    # 3) con el registro cargado pero el proceso sin habilitar, el aspirante sigue sin entrar
    assert "aún no está habilitado" in correr(["1", ident, "0"], [ident])
    assert not app.autenticacion.existe_cuenta(ident)
    # 4) el admin habilita el proceso
    assert "Proceso habilitado" in correr(["1", "admin", "6", "0", "0"], ["NuevaClave1"])
    # 5) el aspirante activa su cuenta con la identificación, cambia la clave, da contacto e inscribe
    out = correr(["1", ident, "", "", "a@b.com", "", "3", "1", "1", "1", "0", "0"], [ident, ident, "Clave2026x"])
    assert "al menos un medio de contacto" in out and "Inscrito en" in out
    # 6) edita datos básicos y reporta un dato incorrecto
    out = correr(["1", ident, "1", "s", "María José", "", "", "", "2", "4", "La nota de grado es 9.5", "0", "0"],
                 ["Clave2026x"])
    assert "✓ Datos actualizados" in out and "Reporte enviado" in out
    # 7) el admin carga las notas del examen (la app no toma el examen), cierra, publica y ve los reportes
    f = tmp_path / "notas.json"
    f.write_text(json.dumps([{"identificacion": ident, "nota": 667}]), encoding="utf-8")
    reloj.t = DIA_EVAL
    out = correr(["1", "admin", "7", str(f), "8", "9", "12", "", "0", "0"], ["NuevaClave1"])
    assert "1 nuevas" in out and "Resultados publicados para 1" in out and "[nota_grado]" in out
    # 8) el aspirante ve su nota de examen y su nota final
    out = correr(["1", ident, "4", "5", "0", "0"], ["Clave2026x"])
    assert "Nota del examen: 667.00" in out and "NOTA FINAL" in out


def test_el_simulador_solo_aparece_si_el_admin_lo_activa(sistema):
    correr, reloj, app = sistema
    ident = identificacion(2)
    correr(["1", "admin", "2", str(CSV), "6", "0", "0"], ["Admin2026", "Admin2026", "NuevaClave1"])
    out = correr(["1", ident, "a@b.com", "", "0", "0"], [ident, ident, "Clave2026x"])
    assert "Rendir examen" not in out
    out = correr(["1", "admin", "5", str(BANCO), "s", "0", "0"], ["NuevaClave1"])
    assert "300 agregadas" in out
    out = correr(["1", ident, "0", "0"], ["Clave2026x"])
    assert "Rendir examen (simulador)" in out


def test_errores_se_muestran_sin_romper(sistema):
    correr, *_ = sistema
    out = correr(["1", "nadie", "0"], ["x"])
    assert "Usuario o contraseña incorrectos" in out
