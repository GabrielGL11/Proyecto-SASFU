"""Preparación y gestión del proceso (solo administrador): cronograma, simulador y habilitación."""
from dataclasses import dataclass
from datetime import date
from typing import List, Optional

from sasfu.dominio.examen import Materia
from sasfu.dominio.proceso import Proceso
from sasfu.dominio.usuario import Permiso, Usuario
from sasfu.errores import ErrorSASFU, PermisoDenegado
from sasfu.persistencia.repositorio_examen import RepositorioBanco
from sasfu.persistencia.repositorio_notas import RepositorioNotas
from sasfu.persistencia.repositorio_registro import RepositorioRegistro
from sasfu.persistencia.repositorios import RepositorioProcesos


@dataclass(frozen=True)
class PasoPreparacion:
    numero: int
    titulo: str
    hecho: Optional[bool]          # None = paso opcional sin estado
    detalle: str
    antes_de_abrir: bool = True    # False = se hace cuando el proceso ya está en marcha


class ServicioProceso:
    def __init__(self, procesos: RepositorioProcesos, registro: RepositorioRegistro, banco: RepositorioBanco,
                 notas: RepositorioNotas):
        self._procesos, self._registro, self._banco, self._notas = procesos, registro, banco, notas

    def vigente(self) -> Optional[Proceso]:
        return self._procesos.vigente()

    @staticmethod
    def _exigir_admin(admin: Usuario):
        if not admin.puede(Permiso.GESTIONAR_PROCESO):
            raise PermisoDenegado("Solo el administrador gestiona el proceso.")

    def _editable(self) -> Proceso:
        p = self._procesos.vigente()
        if p is None:
            raise ErrorSASFU("Primero defina el cronograma del proceso.")
        if p.resultados_publicados:
            raise ErrorSASFU("Ese proceso ya publicó resultados; no se puede modificar.")
        return p

    def guardar_cronograma(self, admin: Usuario, codigo: str, inscripcion_inicio: date, inscripcion_fin: date,
                           evaluacion_inicio: date, evaluacion_fin: date) -> Proceso:
        self._exigir_admin(admin)
        codigo = codigo.strip()
        if not codigo:
            raise ErrorSASFU("Indique el código del proceso (por ejemplo 2026-2).")
        previo = self._procesos.buscar(codigo)
        if previo and previo.resultados_publicados:
            raise ErrorSASFU("Ese proceso ya publicó resultados; no se puede modificar.")
        try:
            proceso = Proceso(codigo, inscripcion_inicio, inscripcion_fin, evaluacion_inicio, evaluacion_fin,
                              False, previo.habilitado if previo else False,
                              previo.simulador_activo if previo else False)
        except ValueError as e:
            raise ErrorSASFU(str(e))
        self._procesos.guardar(proceso)
        return proceso

    def activar_simulador(self, admin: Usuario, activo: bool) -> Proceso:
        """El simulador de examen es opcional: si no se activa, las notas se cargan desde un archivo."""
        self._exigir_admin(admin)
        p = self._editable()
        p.simulador_activo = bool(activo)
        self._procesos.guardar(p)
        return p

    def habilitar(self, admin: Usuario) -> Proceso:
        """Abre el proceso a los aspirantes, solo si ya está todo cargado."""
        self._exigir_admin(admin)
        p = self._editable()
        faltan = []
        if self._registro.contar() == 0:
            faltan.append("cargar el Registro Nacional (CSV)")
        if p.simulador_activo:
            cantidades = self._banco.contar_por_materia()
            sin = [m.value for m in Materia if cantidades.get(m, 0) == 0]
            if sin:
                faltan.append("cargar preguntas de: " + ", ".join(sin) + " (el simulador está activo)")
        if faltan:
            raise ErrorSASFU("Antes de habilitar el proceso falta: " + "; ".join(faltan) + ".")
        p.habilitado = True
        self._procesos.guardar(p)
        return p

    def preparacion(self, admin: Usuario) -> List[PasoPreparacion]:
        """Lista de verificación que ve el administrador, en el orden en que debe hacerse."""
        self._exigir_admin(admin)
        p = self._procesos.vigente()
        personas = self._registro.contar()
        banco = sum(self._banco.contar_por_materia().values())
        notas = len(self._notas.listar(p.codigo)) if p else 0
        return [
            PasoPreparacion(1, "Cargar el Registro Nacional (CSV)", personas > 0, f"{personas} personas cargadas"),
            PasoPreparacion(2, "Definir el cronograma del proceso", p is not None,
                            f"Proceso {p.codigo}" if p else "Aún no hay proceso"),
            PasoPreparacion(3, "Revisar porcentajes y puntos", None, "Opcional: si no cambia nada se usan los valores por defecto"),
            PasoPreparacion(4, "Simulador de examen (opcional)", None if not p else p.simulador_activo,
                            f"{'Activo' if p and p.simulador_activo else 'Inactivo'}; banco: {banco} preguntas"),
            PasoPreparacion(5, "Habilitar el proceso para los aspirantes", bool(p and p.habilitado),
                            "Habilitado" if p and p.habilitado else "Los aspirantes aún no pueden ingresar"),
            PasoPreparacion(6, "Cargar las notas del examen (CSV, JSON o Excel)", notas > 0, f"{notas} notas registradas",
                            antes_de_abrir=False),
            PasoPreparacion(7, "Cerrar la evaluación y publicar resultados", bool(p and p.resultados_publicados),
                            "Publicados" if p and p.resultados_publicados else "Pendiente", antes_de_abrir=False),
        ]
