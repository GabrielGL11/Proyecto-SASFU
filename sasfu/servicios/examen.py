"""Simulador de examen (opcional): hace de plataforma de evaluación dentro de la app y registra la nota
en ServicioNotas, igual que lo haría una importación desde Moodle."""
from datetime import datetime
from typing import Callable, List

from sasfu.dominio.catalogo import Catalogo
from sasfu.dominio.examen import EstructuraExamen, IntentoExamen, SelectorPreguntas
from sasfu.dominio.usuario import Aspirante, Permiso
from sasfu.errores import ExamenNoDisponible, PermisoDenegado
from sasfu.persistencia.repositorio_examen import RepositorioBanco, RepositorioIntentos
from sasfu.persistencia.repositorios import RepositorioInscripciones, RepositorioProcesos
from sasfu.servicios.notas import ServicioNotas


class ServicioExamen:
    def __init__(self, procesos: RepositorioProcesos, inscripciones: RepositorioInscripciones,
                 banco: RepositorioBanco, intentos: RepositorioIntentos, catalogo: Catalogo,
                 estructura: EstructuraExamen, notas: ServicioNotas, selector: SelectorPreguntas = None,
                 ahora: Callable[[], datetime] = datetime.now):
        self._procesos, self._inscripciones, self._banco = procesos, inscripciones, banco
        self._intentos, self._catalogo, self._estructura = intentos, catalogo, estructura
        self._notas, self._selector, self._ahora = notas, selector or SelectorPreguntas(), ahora

    def _exigir(self, aspirante: Aspirante):
        if not aspirante.puede(Permiso.RENDIR_EXAMEN):
            raise PermisoDenegado("Su rol no puede rendir el examen.")
        proceso = self._procesos.vigente()
        if proceso is None:
            raise ExamenNoDisponible("No hay un proceso configurado.")
        if not proceso.simulador_activo:
            raise ExamenNoDisponible("El examen se rinde en la plataforma de evaluación; aquí solo se registra su nota.")
        return proceso

    def iniciar(self, aspirante: Aspirante) -> IntentoExamen:
        """Crea el intento (sorteando preguntas) o devuelve el que está en curso."""
        proceso = self._exigir(aspirante)
        inscripcion = self._inscripciones.buscar(aspirante.usuario, proceso.codigo)
        if inscripcion is None:
            raise ExamenNoDisponible("Primero debe inscribirse.")
        previo = self._intentos.buscar(aspirante.usuario, proceso.codigo)
        if previo:
            if previo.estado == "RENDIDO":
                raise ExamenNoDisponible("Usted ya rindió el examen.")
            if previo.tiempo_agotado(self._ahora()):
                self._terminar(previo)
                raise ExamenNoDisponible("El tiempo del examen terminó; se calificó con lo respondido.")
            return previo
        ahora = self._ahora()
        if not proceso.evaluacion_abierta(ahora.date()):
            raise ExamenNoDisponible(f"La evaluación no está abierta ({proceso.fase(ahora.date()).value}).")
        area = self._catalogo.area_de(inscripcion.facultad)
        preguntas = self._selector.sortear(self._estructura, area, self._banco.por_materia())
        return self._intentos.crear(IntentoExamen(aspirante.usuario, proceso.codigo, area, ahora, preguntas))

    def responder(self, aspirante: Aspirante, orden: int, posicion: int) -> IntentoExamen:
        intento = self._intento_en_curso(aspirante)
        try:
            intento.responder(orden, posicion, self._ahora())
        finally:
            self._intentos.guardar(intento)
            if intento.estado == "RENDIDO":                 # el tiempo se agotó: quedó calificado
                self._notas.registrar(intento.identificacion, intento.nota, "SIMULADOR")
        return intento

    def finalizar(self, aspirante: Aspirante) -> IntentoExamen:
        intento = self._intento_en_curso(aspirante)
        self._terminar(intento)
        return intento

    def _terminar(self, intento: IntentoExamen) -> None:
        intento.finalizar(self._ahora())
        self._intentos.guardar(intento)
        self._notas.registrar(intento.identificacion, intento.nota, "SIMULADOR")

    def cerrar_pendientes(self, proceso_codigo: str) -> int:
        """Califica los intentos que quedaron abiertos (lo usa 'cerrar evaluación')."""
        n = 0
        for intento in self._intentos.listar(proceso_codigo):
            if intento.estado == "EN_CURSO":
                self._terminar(intento)
                n += 1
        return n

    def _intento_en_curso(self, aspirante: Aspirante) -> IntentoExamen:
        proceso = self._exigir(aspirante)
        intento = self._intentos.buscar(aspirante.usuario, proceso.codigo)
        if intento is None:
            raise ExamenNoDisponible("No ha iniciado el examen.")
        return intento
