"""Registro de la nota del examen. La app no toma el examen de verdad: recibe la nota de la plataforma de
evaluación (archivo CSV/JSON/Excel) o, si el administrador lo activa, del simulador interno."""
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional

from sasfu.dominio.identificacion import crear_identificacion
from sasfu.dominio.usuario import Aspirante, Permiso, Usuario
from sasfu.errores import ErrorSASFU, IdentificacionInvalida, PermisoDenegado
from sasfu.persistencia.repositorio_notas import NotaExamen, RepositorioNotas
from sasfu.persistencia.repositorios import RepositorioInscripciones, RepositorioProcesos
from sasfu.servicios.cargas import ResultadoCarga
from sasfu.servicios.lectores import FabricaLectorNotas


class ServicioNotas:
    def __init__(self, procesos: RepositorioProcesos, inscripciones: RepositorioInscripciones,
                 notas: RepositorioNotas, ahora: Callable[[], datetime] = datetime.now):
        self._procesos, self._inscripciones, self._notas, self._ahora = procesos, inscripciones, notas, ahora

    def _proceso(self):
        p = self._procesos.vigente()
        if p is None:
            raise ErrorSASFU("No hay un proceso configurado.")
        if p.resultados_publicados:
            raise ErrorSASFU("Los resultados ya fueron publicados; no se pueden registrar más notas.")
        return p

    def registrar(self, identificacion: str, nota: float, origen: str) -> bool:
        """Guarda la nota (0-1000). Lo usan la importación y el simulador. True si reemplazó una anterior."""
        if not 0 <= nota <= 1000:
            raise ErrorSASFU("La nota debe estar entre 0 y 1000.")
        proceso = self._proceso()
        return self._notas.guardar(NotaExamen(identificacion, proceso.codigo, round(float(nota), 2), origen, self._ahora()))

    def importar(self, admin: Usuario, ruta) -> ResultadoCarga:
        """Carga masiva desde un archivo exportado por la plataforma de evaluación."""
        if not admin.puede(Permiso.GESTIONAR_PROCESO):
            raise PermisoDenegado("Solo el administrador carga las notas del examen.")
        proceso = self._proceso()
        resultado = ResultadoCarga()
        for n, fila in enumerate(FabricaLectorNotas.para(Path(ruta)).leer(Path(ruta)), start=2):
            try:
                ident = crear_identificacion(str(fila["identificacion"]).strip())
                if not self._inscripciones.buscar(ident.valor, proceso.codigo):
                    raise ErrorSASFU("no está inscrito en este proceso")
                try:
                    nota = float(str(fila["nota"]).replace(",", ".").strip())
                except ValueError:
                    raise ErrorSASFU(f"nota no numérica ({fila['nota']!r})")
                if self.registrar(ident.valor, nota, "IMPORTACION"):
                    resultado.actualizadas += 1
                else:
                    resultado.registradas += 1
            except (IdentificacionInvalida, ErrorSASFU) as e:
                resultado.errores.append(f"Fila {n} ({fila.get('identificacion')}): {e}")
        return resultado

    def nota_de(self, aspirante: Aspirante) -> Optional[float]:
        proceso = self._procesos.vigente()
        n = self._notas.buscar(aspirante.usuario, proceso.codigo) if proceso else None
        return n.nota if n else None

    def todas(self, codigo_proceso: str) -> List[NotaExamen]:
        """Uso interno entre servicios (p. ej. al publicar resultados)."""
        return self._notas.listar(codigo_proceso)
