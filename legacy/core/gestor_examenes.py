"""
Gestor de exámenes de admisión habilitados por administrador
"""
import json
import os
from abc import ABC, abstractmethod


class RepositorioExamenes(ABC):
    """Interfaz para repositorio de exámenes"""
    @abstractmethod
    def leer_examenes(self):
        pass

    @abstractmethod
    def guardar_examenes(self, examenes):
        pass


class RepositorioExamenesJSON(RepositorioExamenes):
    """Repositorio JSON para exámenes de admisión"""
    def __init__(self, archivo="examenes_admision.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)

    def leer_examenes(self):
        """Lee los exámenes desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                return {}
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo exámenes: {e}")
            return {}

    def guardar_examenes(self, examenes):
        """Guarda los exámenes en JSON"""
        try:
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump(examenes, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error guardando exámenes: {e}")
            raise


class GestorExamenes:
    """Gestor de exámenes de admisión"""
    def __init__(self, repositorio: RepositorioExamenes = None):
        self.repositorio = repositorio or RepositorioExamenesJSON()

    def habilitar_examen(self, facultad: str, fecha: str, hora: str, aula: str) -> dict:
        """Habilita un examen de admisión para una facultad"""
        examenes = self.repositorio.leer_examenes()
        
        # Asegurar que exámenes existentes tengan el campo "activo"
        for fac, exam in examenes.items():
            if "activo" not in exam:
                exam["activo"] = exam.get("habilitado", False)
        
        examen = {
            "facultad": facultad,
            "fecha": fecha,
            "hora": hora,
            "aula": aula,
            "habilitado": True,
            "activo": True
        }
        
        examenes[facultad] = examen
        self.repositorio.guardar_examenes(examenes)
        return examen

    def deshabilitar_examen(self, facultad: str):
        """Deshabilita un examen de admisión para una facultad (marca como inactivo)"""
        examenes = self.repositorio.leer_examenes()
        if facultad in examenes:
            examenes[facultad]["activo"] = False
            self.repositorio.guardar_examenes(examenes)

    def finalizar_examen(self, facultad: str):
        """Finaliza un examen de admisión para una facultad (marca como inactivo)"""
        self.deshabilitar_examen(facultad)

    def obtener_examen(self, facultad: str) -> dict:
        """Obtiene la información del examen para una facultad (solo si está activo)"""
        examenes = self.repositorio.leer_examenes()
        examen = examenes.get(facultad, {})
        
        # Asegurar compatibilidad con exámenes antiguos sin campo "activo"
        if "activo" not in examen:
            examen["activo"] = examen.get("habilitado", False)
        
        # El examen debe estar habilitado Y activo para ser visible
        if examen.get("habilitado", False) and examen.get("activo", False):
            return examen
        return None

    def listar_examenes_habilitados(self) -> list:
        """Lista todos los exámenes habilitados y activos"""
        examenes = self.repositorio.leer_examenes()
        return [examen for examen in examenes.values() 
                if examen.get("habilitado", False) and examen.get("activo", False)]
    
    def listar_todos_examenes(self) -> list:
        """Lista todos los exámenes (activos e inactivos)"""
        examenes = self.repositorio.leer_examenes()
        return list(examenes.values())
