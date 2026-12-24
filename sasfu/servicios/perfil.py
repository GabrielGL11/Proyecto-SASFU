"""Perfil del aspirante: ver/editar datos básicos, exigir contacto y reportar datos incorrectos."""
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, List, Optional

from sasfu.dominio.perfil import CAMPOS_EDITABLES, CAMPOS_REPORTABLES, VALIDADORES, PerfilAspirante
from sasfu.dominio.usuario import Aspirante, Permiso, Usuario
from sasfu.errores import PermisoDenegado, ValidacionPerfil
from sasfu.persistencia.repositorio_perfil import CambioPerfil, RepositorioPerfiles, ReporteDato


@dataclass(frozen=True)
class DatosAspirante:
    """Vista combinada: registro original + lo que el aspirante corrigió."""

    nombres: str
    apellidos: str
    correo: Optional[str]
    telefono: Optional[str]
    contacto_completo: bool


class ServicioPerfil:
    def __init__(self, perfiles: RepositorioPerfiles, ahora: Callable[[], datetime] = datetime.now):
        self._perfiles, self._ahora = perfiles, ahora

    def datos(self, aspirante: Aspirante) -> DatosAspirante:
        p = self._perfiles.obtener(aspirante.usuario)
        r = aspirante.registro
        return DatosAspirante(p.nombres or r.nombres, p.apellidos or r.apellidos, p.correo, p.telefono,
                              p.contacto_completo)

    def contacto_completo(self, aspirante: Aspirante) -> bool:
        return self._perfiles.obtener(aspirante.usuario).contacto_completo

    def actualizar(self, aspirante: Aspirante, **cambios) -> DatosAspirante:
        """Acepta nombres, apellidos, correo y teléfono. Un valor vacío borra correo/teléfono (siempre que quede
        al menos un contacto) y en nombres/apellidos vuelve al dato del registro."""
        if not aspirante.puede(Permiso.EDITAR_PERFIL):
            raise PermisoDenegado("Solo los aspirantes editan su perfil.")
        desconocidos = set(cambios) - set(CAMPOS_EDITABLES)
        if desconocidos:
            raise ValidacionPerfil(f"Estos datos no se pueden modificar: {', '.join(sorted(desconocidos))}.")
        actual = self._perfiles.obtener(aspirante.usuario)
        nuevo = {c: getattr(actual, c) for c in CAMPOS_EDITABLES}
        for campo, valor in cambios.items():
            valor = (valor or "").strip()
            nuevo[campo] = VALIDADORES[campo](valor) if valor else None
        perfil = PerfilAspirante(aspirante.usuario, **nuevo)
        if not perfil.contacto_completo:
            raise ValidacionPerfil("Debe registrar al menos un medio de contacto: correo o teléfono.")
        ahora = self._ahora()
        registrados = [CambioPerfil(aspirante.usuario, c, getattr(actual, c), nuevo[c], ahora)
                       for c in CAMPOS_EDITABLES if getattr(actual, c) != nuevo[c]]
        if registrados:
            self._perfiles.guardar(perfil, registrados, ahora)
        return self.datos(aspirante)

    def reportar(self, aspirante: Aspirante, campo: str, detalle: str) -> ReporteDato:
        if campo not in CAMPOS_REPORTABLES:
            raise ValidacionPerfil("Elija el dato que desea reportar.")
        detalle = detalle.strip()
        if len(detalle) < 5:
            raise ValidacionPerfil("Explique brevemente qué está mal (mínimo 5 caracteres).")
        return self._perfiles.reportar(ReporteDato(aspirante.usuario, campo, detalle[:400], self._ahora()))

    # --- administrador
    def reportes_pendientes(self, admin: Usuario) -> List[ReporteDato]:
        if not admin.puede(Permiso.VER_REPORTES):
            raise PermisoDenegado("Solo el administrador ve los reportes.")
        return self._perfiles.reportes(solo_pendientes=True)

    def atender(self, admin: Usuario, id_reporte: int) -> None:
        if not admin.puede(Permiso.VER_REPORTES):
            raise PermisoDenegado("Solo el administrador atiende los reportes.")
        self._perfiles.marcar_atendido(id_reporte)
