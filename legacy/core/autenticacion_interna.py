"""
Servicio de autenticación para usuarios internos (Administrador y Soporte)
"""
import json
import os
from abc import ABC, abstractmethod


class RepositorioUsuariosInternos(ABC):
    """Interfaz para repositorio de usuarios internos"""
    @abstractmethod
    def leer_usuarios(self):
        pass


class RepositorioUsuariosInternosJSON(RepositorioUsuariosInternos):
    """Repositorio JSON para usuarios internos"""
    def __init__(self, archivo="usuarios_internos.json"):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)

    def leer_usuarios(self):
        """Lee los usuarios internos desde JSON"""
        try:
            if os.path.exists(self.archivo):
                with open(self.archivo, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                return []
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error leyendo usuarios internos: {e}")
            return []


class ServicioAutenticacionInterna:
    """Servicio de autenticación para usuarios internos"""
    def __init__(self, repositorio: RepositorioUsuariosInternos = None):
        self.repositorio = repositorio or RepositorioUsuariosInternosJSON()

    def autenticar(self, correo: str, contrasena: str) -> dict:
        """
        Autentica un usuario interno
        Retorna: {"exito": bool, "usuario": dict o None, "mensaje": str}
        """
        usuarios = self.repositorio.leer_usuarios()
        
        for usuario in usuarios:
            if usuario.get("correo") == correo and usuario.get("contrasena") == contrasena:
                return {
                    "exito": True,
                    "usuario": usuario,
                    "mensaje": f"Bienvenido {usuario.get('nombre')} {usuario.get('apellido')}"
                }
        
        return {
            "exito": False,
            "usuario": None,
            "mensaje": "Credenciales incorrectas"
        }

    def obtener_usuario_por_rol(self, rol: str) -> dict:
        """Obtiene un usuario por su rol (para crear instancias)"""
        usuarios = self.repositorio.leer_usuarios()
        for usuario in usuarios:
            if usuario.get("rol") == rol:
                return usuario
        return None
