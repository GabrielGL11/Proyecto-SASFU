"""
Módulo para gestionar el estado del sistema SASFU.
Maneja el estado de inscripciones, evaluaciones y postulaciones.
"""
import json
import os
from datetime import date
from abc import ABC, abstractmethod


class RepositorioEstado(ABC):
    """Interfaz para repositorio de estado del sistema"""
    @abstractmethod
    def leer_estado(self):
        pass
    
    @abstractmethod
    def guardar_estado(self, estado):
        pass


class RepositorioEstadoJSON(RepositorioEstado):
    """Repositorio JSON para el estado del sistema"""
    def __init__(self, archivo="estado_sistema.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)
        
    def leer_estado(self):
        """Lee el estado del sistema desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                # Estado inicial por defecto
                estado_inicial = {
                    "inscripciones": {
                        "activa": False,
                        "fecha_inicio": None,
                        "fecha_fin": None
                    },
                    "evaluaciones": {
                        "activa": False,
                        "fecha_inicio": None,
                        "fecha_fin": None
                    },
                    "postulaciones": {
                        "activa": False,
                        "fecha_inicio": None,
                        "fecha_fin": None
                    }
                }
                self.guardar_estado(estado_inicial)
                return estado_inicial
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo estado del sistema: {e}")
            raise
    
    def guardar_estado(self, estado):
        """Guarda el estado del sistema en JSON"""
        try:
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(estado, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error guardando estado del sistema: {e}")
            raise


class GestorEstadoSistema:
    """Gestor centralizado del estado del sistema"""
    def __init__(self, repositorio: RepositorioEstado = None):
        self.repositorio = repositorio or RepositorioEstadoJSON()
        self._estado = self.repositorio.leer_estado()
    
    def _fecha_str_a_date(self, fecha_str):
        """Convierte string de fecha a objeto date"""
        if fecha_str is None:
            return None
        if isinstance(fecha_str, str):
            return date.fromisoformat(fecha_str)
        return fecha_str
    
    def _date_a_str(self, fecha):
        """Convierte objeto date a string"""
        if fecha is None:
            return None
        if isinstance(fecha, date):
            return fecha.isoformat()
        return fecha
    
    def abrir_inscripciones(self, fecha_inicio: date, fecha_fin: date):
        """Abre el período de inscripciones"""
        if fecha_inicio > fecha_fin:
            raise ValueError("La fecha de inicio no puede ser mayor a la fecha de fin")
        
        # Recargar estado para asegurar que tenemos la versión más reciente
        self._estado = self.repositorio.leer_estado()
        
        # Verificar si ya están configuradas (activa=True)
        if self._estado["inscripciones"]["activa"]:
            fecha_inicio_actual = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_inicio"])
            fecha_fin_actual = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_fin"])
            raise ValueError(f"Las inscripciones ya están configuradas desde {fecha_inicio_actual} hasta {fecha_fin_actual}. Debe cerrarlas primero.")
        
        self._estado["inscripciones"]["activa"] = True
        self._estado["inscripciones"]["fecha_inicio"] = self._date_a_str(fecha_inicio)
        self._estado["inscripciones"]["fecha_fin"] = self._date_a_str(fecha_fin)
        self.repositorio.guardar_estado(self._estado)
        print(f"Inscripciones abiertas desde {fecha_inicio} hasta {fecha_fin}")
    
    def cerrar_inscripciones(self):
        """Cierra el período de inscripciones"""
        # Recargar estado para asegurar que tenemos la versión más reciente
        self._estado = self.repositorio.leer_estado()
        
        if not self._estado["inscripciones"]["activa"]:
            print("Las inscripciones no están abiertas")
            return
        
        self._estado["inscripciones"]["activa"] = False
        self.repositorio.guardar_estado(self._estado)
        print("Inscripciones cerradas")
    
    def inscripciones_configuradas(self):
        """Verifica si las inscripciones están configuradas (activa=True)"""
        # Recargar estado para asegurar que tenemos la versión más reciente
        self._estado = self.repositorio.leer_estado()
        return self._estado["inscripciones"]["activa"]
    
    def inscripciones_activas(self):
        """Verifica si las inscripciones están activas Y dentro del rango de fechas"""
        # Recargar estado para asegurar que tenemos la versión más reciente
        self._estado = self.repositorio.leer_estado()
        
        if not self._estado["inscripciones"]["activa"]:
            return False
        
        fecha_inicio = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_inicio"])
        fecha_fin = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_fin"])
        
        if fecha_inicio is None or fecha_fin is None:
            return False
        
        hoy = date.today()
        return fecha_inicio <= hoy <= fecha_fin
    
    def obtener_estado_inscripciones(self):
        """Obtiene el estado completo de inscripciones con información detallada"""
        # Recargar estado para asegurar que tenemos la versión más reciente
        self._estado = self.repositorio.leer_estado()
        
        activa = self._estado["inscripciones"]["activa"]
        fecha_inicio = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_inicio"])
        fecha_fin = self._fecha_str_a_date(self._estado["inscripciones"]["fecha_fin"])
        hoy = date.today()
        
        # Determinar el estado real
        if not activa:
            estado_real = "CERRADAS"
        elif fecha_inicio and fecha_fin:
            if fecha_inicio <= hoy <= fecha_fin:
                estado_real = "ABIERTAS"
            elif hoy < fecha_inicio:
                estado_real = "CONFIGURADAS (fechas futuras)"
            else:  # hoy > fecha_fin
                estado_real = "FINALIZADAS (período vencido)"
        else:
            estado_real = "CONFIGURADAS (sin fechas válidas)"
        
        return {
            "activa": activa,
            "fecha_inicio": self._estado["inscripciones"]["fecha_inicio"],
            "fecha_fin": self._estado["inscripciones"]["fecha_fin"],
            "esta_abierta": self.inscripciones_activas(),
            "estado_real": estado_real
        }
    
    def obtener_estado_completo(self):
        """Obtiene el estado completo del sistema"""
        return self._estado.copy()
