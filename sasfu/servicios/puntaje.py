"""Configuración editable de puntajes (solo administrador) y publicación de resultados."""
from datetime import datetime, timedelta
from typing import Callable, List

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.identificacion import crear_identificacion
from sasfu.dominio.nota import CalculadoraNotaFinal, ConfiguracionPuntaje
from sasfu.dominio.proceso import Fase
from sasfu.dominio.usuario import Aspirante, Permiso, Usuario
from sasfu.errores import ConfiguracionBloqueada, ErrorSASFU, PermisoDenegado
from sasfu.persistencia.repositorio_puntaje import (CambioConfig, RepositorioConfiguracion, RepositorioResultados,
                                                    ResultadoFinal)
from sasfu.persistencia.repositorio_registro import RepositorioRegistro
from sasfu.persistencia.repositorios import RepositorioProcesos
from sasfu.servicios.examen import ServicioExamen
from sasfu.servicios.notas import ServicioNotas


def _fmt(v) -> str:
    return f"{float(v):g}"


class ServicioConfiguracion:
    def __init__(self, procesos: RepositorioProcesos, config: RepositorioConfiguracion,
                 ahora: Callable[[], datetime] = datetime.now):
        self._procesos, self._config, self._ahora = procesos, config, ahora

    def _proceso(self):
        p = self._procesos.vigente()
        if p is None:
            raise ErrorSASFU("No hay un proceso configurado.")
        return p

    def ver(self) -> ConfiguracionPuntaje:
        """Lectura permitida a cualquier rol (el aspirante puede ver cómo se calcula)."""
        return self._config.obtener(self._proceso().codigo)

    def auditoria(self, usuario: Usuario) -> List[CambioConfig]:
        if not usuario.puede(Permiso.EDITAR_CONFIGURACION):
            raise PermisoDenegado("Solo el administrador ve la auditoría.")
        return self._config.auditoria(self._proceso().codigo)

    def editar(self, usuario: Usuario, *, peso_examen=None, peso_grado=None, tope_vulnerabilidad=None,
               puntos: dict = None) -> ConfiguracionPuntaje:
        """Cambia solo lo indicado. Registra cada cambio (quién, cuándo, antes y después)."""
        if not usuario.puede(Permiso.EDITAR_CONFIGURACION):
            raise PermisoDenegado("Solo el administrador puede modificar los porcentajes y puntos.")
        proceso = self._proceso()
        if proceso.resultados_publicados:
            raise ConfiguracionBloqueada("Los resultados ya fueron publicados; la configuración está bloqueada.")
        cfg = self._config.obtener(proceso.codigo)
        cambios, ahora = [], self._ahora()

        def anotar(campo, anterior, nuevo):
            if float(anterior) != float(nuevo):
                cambios.append(CambioConfig(proceso.codigo, usuario.usuario, campo, _fmt(anterior), _fmt(nuevo), ahora))

        if peso_examen is not None:
            anotar("peso_examen", cfg.peso_examen, peso_examen)
            cfg.peso_examen = float(peso_examen)
        if peso_grado is not None:
            anotar("peso_grado", cfg.peso_grado, peso_grado)
            cfg.peso_grado = float(peso_grado)
        if tope_vulnerabilidad is not None:
            anotar("tope_vulnerabilidad", cfg.tope_vulnerabilidad, tope_vulnerabilidad)
            cfg.tope_vulnerabilidad = float(tope_vulnerabilidad)
        for condicion, valor in (puntos or {}).items():
            anotar(f"puntos.{condicion.name}", cfg.puntos[condicion], valor)
            cfg.puntos[condicion] = float(valor)
        cfg.validar()                              # si falla, no se guarda nada
        if cambios:
            self._config.guardar(cfg, cambios)
        return cfg


class ServicioResultados:
    def __init__(self, procesos: RepositorioProcesos, config: RepositorioConfiguracion,
                 notas: ServicioNotas, simulador: ServicioExamen, registro: RepositorioRegistro,
                 resultados: RepositorioResultados, calculadora: CalculadoraNotaFinal = None,
                 ahora: Callable[[], datetime] = datetime.now):
        self._procesos, self._config, self._notas, self._simulador = procesos, config, notas, simulador
        self._registro, self._resultados = registro, resultados
        self._calc, self._ahora = calculadora or CalculadoraNotaFinal(), ahora

    def cerrar_evaluacion(self, admin: Usuario) -> int:
        """Termina la evaluación hoy: califica intentos del simulador en curso y cierra la ventana."""
        if not admin.puede(Permiso.GESTIONAR_PROCESO):
            raise PermisoDenegado("Solo el administrador gestiona el proceso.")
        proceso = self._procesos.vigente()
        ahora = self._ahora()
        n = self._simulador.cerrar_pendientes(proceso.codigo)
        ayer = (ahora - timedelta(days=1)).date()
        if proceso.evaluacion_fin > ayer:
            proceso.evaluacion_fin = ayer
            proceso.evaluacion_inicio = min(proceso.evaluacion_inicio, ayer)
            proceso.inscripcion_inicio = min(proceso.inscripcion_inicio, proceso.evaluacion_inicio)
            self._procesos.guardar(proceso)
        return n

    def publicar(self, admin: Usuario) -> int:
        """Calcula y guarda la nota final de cada aspirante que rindió; bloquea la configuración."""
        if not admin.puede(Permiso.PUBLICAR_RESULTADOS):
            raise PermisoDenegado("Solo el administrador publica resultados.")
        proceso = self._procesos.vigente()
        if proceso.resultados_publicados:
            raise ErrorSASFU("Los resultados ya fueron publicados.")
        if proceso.fase(self._ahora().date()) is not Fase.CERRADO:
            raise ErrorSASFU("Solo se publica cuando la evaluación terminó (use 'cerrar evaluación').")
        cfg, ahora, filas = self._config.obtener(proceso.codigo), self._ahora(), []
        for nota in self._notas.todas(proceso.codigo):
            registro = self._registro.buscar(crear_identificacion(nota.identificacion))
            n = self._calc.calcular(registro, nota.nota, cfg)
            filas.append(ResultadoFinal(
                nota.identificacion, proceso.codigo, n.nota_examen, n.nota_grado, n.puntos_accion_afirmativa,
                n.nota_final, ",".join(c.name for c in n.detalle_puntos), ahora))
        self._resultados.guardar_muchos(filas)
        proceso.resultados_publicados = True
        self._procesos.guardar(proceso)
        return len(filas)

    def mi_resultado(self, aspirante: Aspirante):
        """None mientras no se publiquen los resultados."""
        proceso = self._procesos.vigente()
        if proceso is None or not proceso.resultados_publicados:
            return None
        return self._resultados.buscar(aspirante.usuario, proceso.codigo)

    def reporte(self, admin: Usuario) -> List[ResultadoFinal]:
        if not admin.puede(Permiso.VER_REPORTES):
            raise PermisoDenegado("Solo el administrador ve reportes.")
        proceso = self._procesos.vigente()
        return self._resultados.listar(proceso.codigo) if proceso else []
