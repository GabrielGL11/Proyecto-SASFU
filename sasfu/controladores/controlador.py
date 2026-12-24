"""Controlador (la C de MVC): casos de uso para las vistas. No imprime ni lee: las vistas son intercambiables.

Mantiene la sesión actual y traduce las acciones del usuario a llamadas a los servicios.
"""
from datetime import date, datetime
from typing import List, Optional

from sasfu.aplicacion import Aplicacion
from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.examen import IntentoExamen
from sasfu.dominio.usuario import Administrador, Aspirante, Rol, Sesion
from sasfu.errores import ErrorSASFU, PermisoDenegado


class ControladorSASFU:
    def __init__(self, app: Aplicacion, ahora=datetime.now):
        self._app, self._ahora = app, ahora
        self._sesion: Optional[Sesion] = None

    # ------------------------------------------------------------ sesión
    @property
    def sesion(self) -> Optional[Sesion]:
        return self._sesion

    @property
    def usuario(self):
        return self._sesion.usuario if self._sesion else None

    def iniciar_sesion(self, usuario: str, contrasena: str) -> Sesion:
        self._sesion = self._app.autenticacion.iniciar_sesion(usuario, contrasena)
        return self._sesion

    def cambiar_contrasena(self, actual: str, nueva: str) -> None:
        self._app.autenticacion.cambiar_contrasena(self._exigir().usuario.usuario, actual, nueva)
        self._sesion.debe_cambiar_contrasena = False

    def cerrar_sesion(self) -> None:
        self._sesion = None

    def nombre_visible(self) -> str:
        """Nombre a mostrar: el corregido por el aspirante si lo hizo."""
        u = self.usuario
        if isinstance(u, Aspirante):
            d = self._app.perfil.datos(u)
            return f"{d.nombres} {d.apellidos}"
        return u.nombre if u else ""

    def _exigir(self) -> Sesion:
        if self._sesion is None:
            raise PermisoDenegado("Debe iniciar sesión.")
        return self._sesion

    def _aspirante(self) -> Aspirante:
        u = self._exigir().usuario
        if not isinstance(u, Aspirante):
            raise PermisoDenegado("Esta opción es para aspirantes.")
        return u

    def _admin(self) -> Administrador:
        u = self._exigir().usuario
        if not isinstance(u, Administrador):
            raise PermisoDenegado("Esta opción es para administradores.")
        return u

    def ahora(self) -> datetime:
        return self._ahora()

    # ------------------------------------------------------------ información general
    def estado_proceso(self) -> dict:
        p = self._app.proceso.vigente()
        if p is None:
            return {"codigo": None, "fase": "Sin proceso configurado"}
        return {"codigo": p.codigo, "fase": p.fase(self._ahora().date()).value,
                "inscripcion": (p.inscripcion_inicio, p.inscripcion_fin),
                "evaluacion": (p.evaluacion_inicio, p.evaluacion_fin),
                "resultados_publicados": p.resultados_publicados, "habilitado": p.habilitado,
                "simulador_activo": p.simulador_activo}

    @property
    def catalogo(self):
        return self._app.catalogo

    # ------------------------------------------------------------ aspirante
    def perfil(self) -> dict:
        """Datos del aspirante: los editables (con su valor vigente) y los de solo lectura (del registro)."""
        a = self._aspirante()
        r, d = a.registro, self._app.perfil.datos(a)
        return {"nombres": d.nombres, "apellidos": d.apellidos, "correo": d.correo or "", "telefono": d.telefono or "",
                "contacto_completo": d.contacto_completo,
                "identificacion": r.identificacion.valor, "tipo": r.identificacion.tipo,
                "fecha_nacimiento": r.fecha_nacimiento, "edad": r.edad(self._ahora().date()),
                "nacionalidad": r.nacionalidad, "nota_grado": r.nota_grado,
                "condiciones": [c.etiqueta for c in r.condiciones()]}

    def actualizar_perfil(self, **cambios):
        return self._app.perfil.actualizar(self._aspirante(), **cambios)

    def contacto_completo(self) -> bool:
        return self._app.perfil.contacto_completo(self._aspirante())

    def reportar_dato(self, campo: str, detalle: str):
        return self._app.perfil.reportar(self._aspirante(), campo, detalle)

    def inscribirse(self, facultad: str, carrera: str, sede: str):
        return self._app.inscripcion.inscribir(self._aspirante(), facultad, carrera, sede)

    def mi_inscripcion(self):
        return self._app.inscripcion.mi_inscripcion(self._aspirante())

    def iniciar_examen(self) -> IntentoExamen:
        return self._app.examen.iniciar(self._aspirante())

    def responder(self, orden: int, posicion: int) -> IntentoExamen:
        return self._app.examen.responder(self._aspirante(), orden, posicion)

    def finalizar_examen(self) -> IntentoExamen:
        return self._app.examen.finalizar(self._aspirante())

    def nota_examen(self) -> Optional[float]:
        """Nota registrada del examen (viene de la plataforma de evaluación o del simulador)."""
        return self._app.notas.nota_de(self._aspirante())

    def mi_resultado(self):
        return self._app.resultados.mi_resultado(self._aspirante())

    def como_se_calcula(self):
        return self._app.configuracion.ver()

    # ------------------------------------------------------------ administrador
    def resumen_banco(self) -> dict:
        self._admin()
        return self._app.banco.resumen()

    def importar_banco(self, ruta: str):
        return self._app.banco.importar_csv(self._admin(), ruta)

    def preparacion(self):
        return self._app.proceso.preparacion(self._admin())

    def importar_registro(self, ruta: str):
        return self._app.servicio_registro.importar(self._admin(), ruta)

    def importar_notas(self, ruta: str):
        return self._app.notas.importar(self._admin(), ruta)

    def guardar_cronograma(self, codigo: str, i_ini: date, i_fin: date, e_ini: date, e_fin: date):
        return self._app.proceso.guardar_cronograma(self._admin(), codigo, i_ini, i_fin, e_ini, e_fin)

    def activar_simulador(self, activo: bool):
        return self._app.proceso.activar_simulador(self._admin(), activo)

    def habilitar_proceso(self):
        return self._app.proceso.habilitar(self._admin())

    def reportes_pendientes(self):
        return self._app.perfil.reportes_pendientes(self._admin())

    def atender_reporte(self, id_reporte: int):
        self._app.perfil.atender(self._admin(), id_reporte)

    def editar_configuracion(self, **cambios):
        return self._app.configuracion.editar(self._admin(), **cambios)

    def auditoria(self):
        return self._app.configuracion.auditoria(self._admin())

    def cerrar_evaluacion(self) -> int:
        return self._app.resultados.cerrar_evaluacion(self._admin())

    def publicar(self) -> int:
        return self._app.resultados.publicar(self._admin())

    def reporte(self):
        return self._app.resultados.reporte(self._admin())

    def es_admin(self) -> bool:
        return self._sesion is not None and self._sesion.usuario.rol is Rol.ADMINISTRADOR
