"""
Gestor de solicitudes de asistencia
"""
import json
import os
from datetime import datetime
from abc import ABC, abstractmethod


class RepositorioSolicitudes(ABC):
    """Interfaz para repositorio de solicitudes"""
    @abstractmethod
    def leer_solicitudes(self):
        pass

    @abstractmethod
    def guardar_solicitudes(self, solicitudes):
        pass


class RepositorioSolicitudesJSON(RepositorioSolicitudes):
    """Repositorio JSON para solicitudes de asistencia"""
    def __init__(self, archivo="solicitudes_asistencia.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)

    def leer_solicitudes(self):
        """Lee las solicitudes desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                return []
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo solicitudes: {e}")
            return []

    def guardar_solicitudes(self, solicitudes):
        """Guarda las solicitudes en JSON"""
        try:
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(solicitudes, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error guardando solicitudes: {e}")
            raise


class GestorSolicitudes:
    """Gestor de solicitudes de asistencia"""
    def __init__(self, repositorio: RepositorioSolicitudes = None):
        self.repositorio = repositorio or RepositorioSolicitudesJSON()

    def crear_solicitud(self, cedula_aspirante: str, nombre_aspirante: str, asunto: str, descripcion: str = "") -> dict:
        """Crea una nueva solicitud de asistencia"""
        solicitudes = self.repositorio.leer_solicitudes()
        
        # Generar ID único
        nuevo_id = len(solicitudes) + 1
        
        solicitud = {
            "id": nuevo_id,
            "cedula_aspirante": cedula_aspirante,
            "nombre_aspirante": nombre_aspirante,
            "asunto": asunto,
            "descripcion": descripcion,
            "estado": "pendiente",  # pendiente, resuelta, derivada
            "fecha_creacion": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "fecha_resolucion": None,
            "resuelta_por": None,
            "derivada_a": None
        }
        
        solicitudes.append(solicitud)
        self.repositorio.guardar_solicitudes(solicitudes)
        return solicitud

    def listar_solicitudes(self, estado: str = None) -> list:
        """Lista todas las solicitudes, opcionalmente filtradas por estado"""
        solicitudes = self.repositorio.leer_solicitudes()
        if estado:
            return [s for s in solicitudes if s.get("estado") == estado]
        return solicitudes

    def obtener_solicitud(self, id_solicitud: int) -> dict:
        """Obtiene una solicitud por su ID"""
        solicitudes = self.repositorio.leer_solicitudes()
        for s in solicitudes:
            if s.get("id") == id_solicitud:
                return s
        return None

    def resolver_solicitud(self, id_solicitud: int, resuelta_por: str, rol: str) -> bool:
        """Resuelve una solicitud"""
        solicitudes = self.repositorio.leer_solicitudes()
        for s in solicitudes:
            if s.get("id") == id_solicitud:
                s["estado"] = "resuelta"
                s["fecha_resolucion"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                s["resuelta_por"] = f"{rol}: {resuelta_por}"
                self.repositorio.guardar_solicitudes(solicitudes)
                return True
        return False

    def derivar_solicitud(self, id_solicitud: int, derivada_por: str) -> bool:
        """Deriva una solicitud al administrador"""
        solicitudes = self.repositorio.leer_solicitudes()
        for s in solicitudes:
            if s.get("id") == id_solicitud:
                s["estado"] = "derivada"
                s["derivada_a"] = "administrador"
                s["derivada_por"] = derivada_por
                s["fecha_derivacion"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.repositorio.guardar_solicitudes(solicitudes)
                return True
        return False

    def obtener_solicitudes_derivadas(self) -> list:
        """Obtiene todas las solicitudes derivadas al administrador"""
        return self.listar_solicitudes("derivada")
