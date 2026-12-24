"""Usuarios del sistema. `Usuario` es abstracta: cada rol define sus permisos (polimorfismo)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional

from sasfu.dominio.ciudadano import RegistroCiudadano


class Rol(Enum):
    ASPIRANTE = "ASPIRANTE"
    ADMINISTRADOR = "ADMINISTRADOR"


class Permiso(Enum):
    INSCRIBIRSE = "inscribirse"
    RENDIR_EXAMEN = "rendir_examen"
    VER_MI_NOTA = "ver_mi_nota"
    EDITAR_PERFIL = "editar_perfil"
    EDITAR_CONFIGURACION = "editar_configuracion"
    CARGAR_BANCO = "cargar_banco"
    GESTIONAR_PROCESO = "gestionar_proceso"
    PUBLICAR_RESULTADOS = "publicar_resultados"
    VER_REPORTES = "ver_reportes"


class Usuario(ABC):
    def __init__(self, usuario: str, nombre: str):
        self._usuario = usuario
        self._nombre = nombre

    @property
    def usuario(self) -> str:
        return self._usuario

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    @abstractmethod
    def rol(self) -> Rol: ...

    @abstractmethod
    def permisos(self) -> frozenset: ...

    def puede(self, permiso: Permiso) -> bool:
        return permiso in self.permisos()

    def __repr__(self):
        return f"{type(self).__name__}({self.usuario!r})"


class Aspirante(Usuario):
    def __init__(self, registro: RegistroCiudadano):
        super().__init__(registro.identificacion.valor, registro.nombre_completo)
        self.registro = registro

    @property
    def rol(self):
        return Rol.ASPIRANTE

    def permisos(self):
        return frozenset({Permiso.INSCRIBIRSE, Permiso.RENDIR_EXAMEN, Permiso.VER_MI_NOTA, Permiso.EDITAR_PERFIL})


class Administrador(Usuario):
    @property
    def rol(self):
        return Rol.ADMINISTRADOR

    def permisos(self):
        return frozenset({Permiso.EDITAR_CONFIGURACION, Permiso.CARGAR_BANCO, Permiso.GESTIONAR_PROCESO,
                          Permiso.PUBLICAR_RESULTADOS, Permiso.VER_REPORTES})


@dataclass
class Cuenta:
    usuario: str
    rol: Rol
    hash_contrasena: str
    debe_cambiar: bool
    creada: datetime


@dataclass
class Sesion:
    usuario: Usuario
    debe_cambiar_contrasena: bool = False
