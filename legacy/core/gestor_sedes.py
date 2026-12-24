"""
Módulo para gestionar las sedes del sistema.
Permite crear, listar y validar sedes.
"""
import json
import os
from abc import ABC, abstractmethod


class RepositorioSedes(ABC):
    """Interfaz para repositorio de sedes"""
    @abstractmethod
    def leer_sedes(self):
        pass
    
    @abstractmethod
    def guardar_sedes(self, sedes):
        pass


class RepositorioSedesJSON(RepositorioSedes):
    """Repositorio JSON para sedes"""
    def __init__(self, archivo="sedes.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)
    
    def leer_sedes(self):
        """Lee las sedes desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                # Sedes iniciales por defecto
                sedes_iniciales = [
                    {"nombre": "Manta", "activa": True},
                    {"nombre": "Chone", "activa": True},
                    {"nombre": "Sucre", "activa": True},
                    {"nombre": "El Carmen", "activa": True},
                    {"nombre": "Pedernales", "activa": True},
                    {"nombre": "Pichincha", "activa": True},
                    {"nombre": "Flavio Alfaro", "activa": True},
                    {"nombre": "Santo Domingo", "activa": True},
                    {"nombre": "Tosagua", "activa": True}
                ]
                self.guardar_sedes(sedes_iniciales)
                return sedes_iniciales
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo sedes: {e}")
            raise
    
    def guardar_sedes(self, sedes):
        """Guarda las sedes en JSON"""
        try:
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(sedes, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error guardando sedes: {e}")
            raise


class GestorSedes:
    """Gestor de sedes del sistema"""
    def __init__(self, repositorio: RepositorioSedes = None):
        self.repositorio = repositorio or RepositorioSedesJSON()
        self._sedes = self.repositorio.leer_sedes()
    
    def listar_sedes(self):
        """Lista todas las sedes activas"""
        return [sede["nombre"] for sede in self._sedes if sede.get("activa", True)]
    
    def existe_sede(self, nombre_sede):
        """Verifica si una sede existe"""
        nombre_sede = nombre_sede.strip()
        return any(sede["nombre"].lower() == nombre_sede.lower() 
                  for sede in self._sedes)
    
    def crear_sede(self, nombre_sede):
        """Crea una nueva sede si no existe"""
        nombre_sede = nombre_sede.strip()
        
        if self.existe_sede(nombre_sede):
            raise ValueError(f"La sede '{nombre_sede}' ya existe")
        
        nueva_sede = {
            "nombre": nombre_sede,
            "activa": True
        }
        self._sedes.append(nueva_sede)
        self.repositorio.guardar_sedes(self._sedes)
        print(f"Sede '{nombre_sede}' creada exitosamente")
        return nueva_sede
    
    def obtener_sede(self, nombre_sede):
        """Obtiene información de una sede"""
        nombre_sede = nombre_sede.strip()
        for sede in self._sedes:
            if sede["nombre"].lower() == nombre_sede.lower():
                return sede
        return None
