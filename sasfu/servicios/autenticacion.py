"""Cuentas y autenticación. Recibe sus dependencias por constructor (inyección de dependencias)."""
from datetime import datetime
from typing import Callable

from sasfu.dominio.identificacion import crear_identificacion
from sasfu.dominio.seguridad import Hasheador, PoliticaContrasena
from sasfu.dominio.usuario import Administrador, Aspirante, Cuenta, Rol, Sesion
from sasfu.errores import (ContrasenaInvalida, CredencialesInvalidas, IdentificacionInvalida,
                           ProcesoNoHabilitado)
from sasfu.persistencia.repositorio_registro import RepositorioRegistro
from sasfu.persistencia.repositorios import RepositorioCuentas, RepositorioProcesos


class ServicioAutenticacion:
    def __init__(self, cuentas: RepositorioCuentas, registro: RepositorioRegistro, hasheador: Hasheador,
                 procesos: RepositorioProcesos, ahora: Callable[[], datetime] = datetime.now):
        self._cuentas, self._registro, self._hasheador = cuentas, registro, hasheador
        self._procesos, self._ahora = procesos, ahora

    # --- cuentas ---------------------------------------------------------------
    def _activar_desde_registro(self, usuario: str, contrasena: str):
        """Primer ingreso de un aspirante: si consta en el registro y usa su identificación como clave,
        se crea su cuenta (con cambio de contraseña obligatorio). Nadie crea cuentas en masa."""
        try:
            ident = crear_identificacion(usuario)
        except IdentificacionInvalida:
            return None
        if contrasena != ident.valor or self._registro.buscar(ident) is None:
            return None
        self._exigir_proceso_habilitado()
        cuenta = Cuenta(ident.valor, Rol.ASPIRANTE, self._hasheador.hashear(ident.valor), True, self._ahora())
        self._cuentas.crear(cuenta)
        return cuenta

    def _exigir_proceso_habilitado(self):
        proceso = self._procesos.vigente()
        if proceso is None or not proceso.habilitado:
            raise ProcesoNoHabilitado("El proceso de admisión aún no está habilitado. Intente más tarde.")

    def existe_cuenta(self, usuario: str) -> bool:
        return self._cuentas.buscar(usuario) is not None

    def crear_administrador(self, usuario: str, contrasena_inicial: str) -> Cuenta:
        PoliticaContrasena.validar(contrasena_inicial, usuario)
        cuenta = Cuenta(usuario, Rol.ADMINISTRADOR, self._hasheador.hashear(contrasena_inicial), True, self._ahora())
        self._cuentas.crear(cuenta)
        return cuenta

    # --- sesión ----------------------------------------------------------------
    def iniciar_sesion(self, usuario: str, contrasena: str) -> Sesion:
        usuario = usuario.strip()
        # pasaportes se guardan en mayúsculas y el administrador en minúsculas
        cuenta = next((c for c in map(self._cuentas.buscar, (usuario, usuario.upper(), usuario.lower())) if c), None)
        if cuenta is None:
            cuenta = self._activar_desde_registro(usuario, contrasena)
        elif not self._hasheador.verificar(contrasena, cuenta.hash_contrasena):
            cuenta = None
        if cuenta is None:
            raise CredencialesInvalidas("Usuario o contraseña incorrectos.")   # mismo mensaje: no revela cuál falló
        if cuenta.rol is Rol.ASPIRANTE:
            self._exigir_proceso_habilitado()
            registro = self._registro.buscar(crear_identificacion(cuenta.usuario))
            persona = Aspirante(registro)
        else:
            persona = Administrador(cuenta.usuario, cuenta.usuario)
        return Sesion(persona, cuenta.debe_cambiar)

    def cambiar_contrasena(self, usuario: str, actual: str, nueva: str) -> None:
        cuenta = self._cuentas.buscar(usuario)
        if cuenta is None or not self._hasheador.verificar(actual, cuenta.hash_contrasena):
            raise CredencialesInvalidas("La contraseña actual no es correcta.")
        PoliticaContrasena.validar(nueva, usuario)
        if self._hasheador.verificar(nueva, cuenta.hash_contrasena):
            raise ContrasenaInvalida("La nueva contraseña debe ser distinta de la actual.")
        self._cuentas.actualizar_contrasena(usuario, self._hasheador.hashear(nueva), False)
