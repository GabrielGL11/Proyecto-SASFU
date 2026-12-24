"""Repositorios del banco de preguntas y de los intentos de examen."""
from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Dict, Iterable, List, Optional

from sasfu.dominio.catalogo import Area
from sasfu.dominio.examen import IntentoExamen, Materia, Pregunta, PreguntaAsignada
from sasfu.persistencia.base_datos import BaseDatos, a_datetime


class RepositorioBanco(ABC):
    @abstractmethod
    def agregar(self, pregunta: Pregunta) -> bool:
        """Devuelve False si ya existía (misma materia y enunciado)."""

    @abstractmethod
    def por_materia(self) -> Dict[Materia, List[Pregunta]]: ...

    @abstractmethod
    def contar_por_materia(self) -> Dict[Materia, int]: ...


class RepositorioBancoSQL(RepositorioBanco):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def agregar(self, p):
        if self._bd.consultar_uno("SELECT id FROM pregunta WHERE materia = ? AND enunciado = ?",
                                  (p.materia.name, p.enunciado)):
            return False
        self._bd.ejecutar(
            "INSERT INTO pregunta (materia, enunciado, opcion_a, opcion_b, opcion_c, opcion_d, correcta) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)", (p.materia.name, p.enunciado, *p.opciones, p.correcta))
        return True

    @staticmethod
    def _a_pregunta(f) -> Pregunta:
        return Pregunta(Materia[f["materia"]], f["enunciado"],
                        (f["opcion_a"], f["opcion_b"], f["opcion_c"], f["opcion_d"]), int(f["correcta"]), f["id"])

    def por_materia(self):
        grupos = defaultdict(list)
        for f in self._bd.consultar("SELECT * FROM pregunta WHERE activa = 1 ORDER BY id"):
            grupos[Materia[f["materia"]]].append(self._a_pregunta(f))
        return dict(grupos)

    def contar_por_materia(self):
        return {Materia[f["materia"]]: int(f["n"]) for f in self._bd.consultar(
            "SELECT materia, COUNT(*) AS n FROM pregunta WHERE activa = 1 GROUP BY materia")}

    def por_ids(self, ids: Iterable[int]) -> Dict[int, Pregunta]:
        resultado = {}
        for i in ids:
            f = self._bd.consultar_uno("SELECT * FROM pregunta WHERE id = ?", (i,))
            if f:
                resultado[i] = self._a_pregunta(f)
        return resultado


class RepositorioIntentos(ABC):
    @abstractmethod
    def buscar(self, identificacion: str, proceso: str) -> Optional[IntentoExamen]: ...

    @abstractmethod
    def crear(self, intento: IntentoExamen) -> IntentoExamen: ...

    @abstractmethod
    def guardar(self, intento: IntentoExamen) -> None: ...

    @abstractmethod
    def listar(self, proceso: str) -> List[IntentoExamen]: ...


class RepositorioIntentosSQL(RepositorioIntentos):
    def __init__(self, bd: BaseDatos, banco: RepositorioBancoSQL, duracion):
        self._bd, self._banco, self._duracion = bd, banco, duracion

    def crear(self, i):
        with self._bd.transaccion():
            i.id = self._bd.insertar_con_id(
                "INSERT INTO intento_examen (identificacion, proceso, area, estado, iniciado) VALUES (?, ?, ?, ?, ?)",
                (i.identificacion, i.proceso, i.area.name, i.estado, i.iniciado.isoformat()))
            for a in i.preguntas:
                self._bd.ejecutar(
                    "INSERT INTO intento_pregunta (intento_id, pregunta_id, orden, orden_opciones, puntos) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (i.id, a.pregunta.id, a.orden, ",".join(map(str, a.orden_opciones)), a.puntos))
        return i

    def guardar(self, i):
        with self._bd.transaccion():
            self._bd.ejecutar(
                "UPDATE intento_examen SET estado = ?, finalizado = ?, nota = ? WHERE id = ?",
                (i.estado, i.finalizado.isoformat() if i.finalizado else None, i.nota, i.id))
            for a in i.preguntas:
                self._bd.ejecutar("UPDATE intento_pregunta SET respuesta = ? WHERE intento_id = ? AND orden = ?",
                                  (a.respuesta, i.id, a.orden))

    def _cargar(self, f) -> IntentoExamen:
        filas = self._bd.consultar("SELECT * FROM intento_pregunta WHERE intento_id = ? ORDER BY orden", (f["id"],))
        preguntas = self._banco.por_ids({x["pregunta_id"] for x in filas})
        asignadas = [PreguntaAsignada(preguntas[x["pregunta_id"]], x["orden"],
                                      tuple(int(c) for c in x["orden_opciones"].split(",")),
                                      float(x["puntos"]), None if x["respuesta"] is None else int(x["respuesta"]))
                     for x in filas]
        return IntentoExamen.con_estado(
            f["estado"], identificacion=f["identificacion"], proceso=f["proceso"], area=Area[f["area"]],
            iniciado=a_datetime(f["iniciado"]), preguntas=asignadas, duracion=self._duracion,
            nota=None if f["nota"] is None else float(f["nota"]),
            finalizado=a_datetime(f["finalizado"]) if f["finalizado"] else None, id=f["id"])

    def buscar(self, identificacion, proceso):
        f = self._bd.consultar_uno(
            "SELECT * FROM intento_examen WHERE identificacion = ? AND proceso = ?", (identificacion, proceso))
        return self._cargar(f) if f else None

    def listar(self, proceso):
        return [self._cargar(f) for f in self._bd.consultar(
            "SELECT * FROM intento_examen WHERE proceso = ? ORDER BY id", (proceso,))]
