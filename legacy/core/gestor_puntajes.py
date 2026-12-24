"""
Gestor de puntajes mínimos por carrera
"""
import json
import os
from abc import ABC, abstractmethod


class RepositorioPuntajes(ABC):
    """Interfaz para repositorio de puntajes mínimos"""
    @abstractmethod
    def leer_puntajes(self):
        pass


class RepositorioPuntajesJSON(RepositorioPuntajes):
    """Repositorio JSON para puntajes mínimos por carrera"""
    def __init__(self, archivo="puntajes_minimos_carreras.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)

    def leer_puntajes(self):
        """Lee los puntajes mínimos desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                # Valores por defecto si no existe el archivo
                return {
                    "Medicina": 900,
                    "Enfermería": 750,
                    "Derecho": 800,
                    "Ingeniería Civil": 750,
                    "Software": 750,
                    "Administración De Empresas": 700
                }
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo puntajes mínimos: {e}")
            return {}


class GestorPuntajes:
    """Gestor de puntajes mínimos por carrera"""
    def __init__(self, repositorio: RepositorioPuntajes = None):
        self.repositorio = repositorio or RepositorioPuntajesJSON()
        self._puntajes_minimos = self.repositorio.leer_puntajes()

    def obtener_puntaje_minimo(self, carrera: str) -> int:
        """Obtiene el puntaje mínimo requerido para una carrera"""
        return self._puntajes_minimos.get(carrera, 0)

    def validar_puntaje(self, puntaje_aspirante: float, carrera: str) -> dict:
        """
        Valida si el puntaje del aspirante cumple con el mínimo de la carrera
        Retorna: {"cumple": bool, "puntaje_minimo": int, "mensaje": str}
        """
        puntaje_minimo = self.obtener_puntaje_minimo(carrera)
        
        if puntaje_minimo == 0:
            return {
                "cumple": True,
                "puntaje_minimo": 0,
                "mensaje": f"No hay puntaje mínimo definido para {carrera}"
            }
        
        cumple = puntaje_aspirante >= puntaje_minimo
        
        if cumple:
            mensaje = f"✅ Cumple con el puntaje mínimo requerido ({puntaje_minimo})"
        else:
            diferencia = puntaje_minimo - puntaje_aspirante
            mensaje = f"❌ No cumple con el puntaje mínimo. Requiere {puntaje_minimo}, tiene {puntaje_aspirante} (faltan {diferencia:.2f} puntos)"
        
        return {
            "cumple": cumple,
            "puntaje_minimo": puntaje_minimo,
            "mensaje": mensaje
        }
