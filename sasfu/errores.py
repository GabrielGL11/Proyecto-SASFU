"""Excepciones del dominio. Todas heredan de ErrorSASFU para poder capturarlas juntas."""


class ErrorSASFU(Exception):
    """Base de los errores propios del sistema."""


class IdentificacionInvalida(ErrorSASFU):
    """Cédula o pasaporte con formato o dígito verificador incorrecto."""


class NoExisteEnRegistro(ErrorSASFU):
    """La persona no consta en el Registro Nacional simulado."""


class ValidacionInscripcion(ErrorSASFU):
    """Un requisito de inscripción no se cumple."""


class CredencialesInvalidas(ErrorSASFU):
    """Usuario o contraseña incorrectos."""


class ContrasenaInvalida(ErrorSASFU):
    """La nueva contraseña no cumple la política."""


class PermisoDenegado(ErrorSASFU):
    """El rol no puede realizar la acción."""


class ExamenNoDisponible(ErrorSASFU):
    """El examen no puede rendirse en este momento o ya fue rendido."""


class ConfiguracionBloqueada(ErrorSASFU):
    """La configuración de puntajes ya no se puede editar."""


class ValidacionPerfil(ErrorSASFU):
    """Un dato del perfil (nombre, correo, teléfono) no es válido."""


class ProcesoNoHabilitado(ErrorSASFU):
    """El administrador todavía no abrió el proceso a los aspirantes."""
