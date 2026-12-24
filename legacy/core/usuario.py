from abc import ABC#importar ABCMeta
from abc import abstractmethod#importar abstractmethod
import json#importar json
import os#importar os
from datetime import date, datetime, timedelta#importar date para manejo de fechas

class Autenticable(ABC):#Interfaz Autenticable
    @abstractmethod#Método iniciar sesión
    def iniciar_sesion(self):
        pass
    @abstractmethod#Método cerrar sesión
    def cerrar_sesion(self):
        pass

class AsignarSede(ABC):#Interfaz AsignarSede
    @abstractmethod#Método asignar sede
    def asignar_sede(self, sede: str):
        pass

class Cargable(ABC):#Interfaz Cargable
    @abstractmethod#Método cargar datos
    def cargar_datos(self):
        pass

class SolicitudAsistencia(ABC):#Clase SolicitudAsistencia
    @abstractmethod#Método crear solicitud asistencia
    def crear_solicitud_asistencia(self, asunto: str):
        pass
    @abstractmethod#Método estado solicitud
    def estado_solicitud(self, estado: str):
        pass

class GestorSede(ABC):#Clase GestorSede
    @abstractmethod#Método notificar sede
    def notificar_sede(self, sede: str):
        pass
    @abstractmethod#Método imprimir documentación sede
    def imprimir_documentacion_sede(self, sede: str):
        pass

class GestionProceso(ABC):#Clase GestionProceso
    @abstractmethod#Método abrir inscripciones
    def abrir_inscripciones(self, fecha_inicio: date, fecha_fin: date):
        pass
    @abstractmethod#Método cerrar inscripciones
    def cerrar_inscripciones(self):
        pass
    @abstractmethod#Método inscripciones activas
    def inscripciones_activas(self):
        pass
    @abstractmethod#Método abrir evaluación
    def abrir_evaluaciones(self, fecha_inicio: date, fecha_fin: date):
        pass
    @abstractmethod#Método cerrar evaluación
    def cerrar_evaluaciones(self):
        pass
    @abstractmethod#Método evaluación activa
    def evaluaciones_activas(self):
        pass
    @abstractmethod#Método abrir postulaciones
    def abrir_postulaciones(self, fecha_inicio: date, fecha_fin: date):
        pass
    @abstractmethod#Método cerrar postulaciones
    def cerrar_postulaciones(self):
        pass
    @abstractmethod#Método postulaciones activas
    def postulaciones_activas(self):
        pass
    
class RegistroInscripcion(ABC):
    def registrar_inscripcion(self, facultad: str, carrera: str):
        pass

class Usuario(Autenticable, ABC):#Clase abstracta Usuario
    def __init__(self, cedula_pasaporte: str, nombre: str, apellido: str, correo: str):
        self.cedula_pasaporte = cedula_pasaporte
        self.nombre = nombre
        self.apellido = apellido
        self.correo = correo
    def iniciar_sesion(self):#Valor por defecto para usuarios que no implementan autenticación
        raise NotImplementedError("Este usuario no implementa autenticación")
    def cerrar_sesion(self):#Valor por defecto para usuarios que no implementan autenticación
        raise NotImplementedError("Este usuario no implementa autenticación")

class RepositorioAspirantes(ABC):#Interfaz Repositorio
    @abstractmethod#Método leer datos
    def leer_todos(self):
        pass
    @abstractmethod#Método guardar datos
    def guardar_todos(self, datos):
        pass

class RepositorioAspirantesJSON(RepositorioAspirantes):#Repositorio JSON
    def __init__(self, archivo="aspirantes_universidad.json"):#Leer archivo JSON
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))#Directorio base (raíz del proyecto)
        self.archivo = os.path.join(base_dir, "data", archivo)
        os.makedirs(os.path.dirname(self.archivo), exist_ok=True)
        if not os.path.exists(self.archivo):#Crear archivo si no existe
            with open(self.archivo, "w", encoding="utf-8") as f:
                json.dump([], f)
    def leer_todos(self):#Leer base de datos
        try:
            with open(self.archivo, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            print("ERROR EN EL JSON:", e)
            raise
    def guardar_todos(self, datos):#Guardar base de datos
        with open(self.archivo, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=4, ensure_ascii=False)

class ServicioAutenticacion:#Clase ServicioAutenticacion
    def __init__(self, repositorio: RepositorioAspirantes):
        self.repositorio = repositorio
    def crear_usuario(self, cedula, usuario: str, contrasena: str):#Método crear usuario
        if not contrasena:
            raise ValueError("La contraseña no puede estar vacía")
        aspirantes = self.repositorio.leer_todos()
        for a in aspirantes:#Buscar aspirante por cédula
            if a["numero_identidad"] == cedula:
                if "usuario" in a:
                    raise ValueError("El usuario ya existe")
                if usuario != cedula:# Validar que el usuario sea igual a la cédula o pasaporte
                    raise ValueError("El usuario debe ser igual a la cédula o pasaporte")
                a["usuario"] = usuario
                a["contrasena"] = contrasena
                
                # Asegurar que nota_examen exista en el JSON (default 0 si no existe)
                if "nota_examen" not in a:
                    a["nota_examen"] = 0
                
                # Calcular y guardar puntaje automáticamente si no existe
                if "puntaje" not in a or a.get("puntaje") is None:
                    a["puntaje"] = calcular_puntaje_aspirante(a)
                
                self.repositorio.guardar_todos(aspirantes)
                print("Usuario creado correctamente")
                return
        raise ValueError("No existe aspirante con esa identificación")
    def iniciar_sesion(self, usuario: str, contrasena: str):#Método iniciar sesión
        aspirantes = self.repositorio.leer_todos()
        
        # Primero verificar si la cédula existe pero la cuenta no está activada
        for a in aspirantes:
            if a.get("numero_identidad") == usuario:
                # La cédula existe
                if "usuario" not in a or not a.get("usuario"):
                    # La cuenta no está activada
                    print("❌ Su cuenta aún no ha sido activada. Por favor active su cuenta antes de iniciar sesión.")
                    return False
                # La cuenta está activada, verificar credenciales
                if a.get("usuario") == usuario and a.get("contrasena") == contrasena:
                    print("Inicio de sesión exitoso")
                    return True
        
        # Si llegamos aquí, las credenciales son incorrectas
        print("Credenciales incorrectas")
        return False

class ServicioRecuperacion:#Servicio recuperación contraseña
    def __init__(self, repositorio: RepositorioAspirantes):
        self.repositorio = repositorio
    def cambiar_contrasena_por_correo(self, correo, nueva_contrasena):#Método cambiar contraseña
        aspirantes = self.repositorio.leer_todos()
        for a in aspirantes:
            if a["correo"] == correo:
                a["contrasena"] = nueva_contrasena
                self.repositorio.guardar_todos(aspirantes)
                print("Contraseña actualizada correctamente")
                return
        raise ValueError("Correo no registrado")
    
def calcular_puntaje_aspirante(datos_aspirante: dict) -> float:
    """
    Calcula el puntaje final según la nacionalidad y notas (modelo ULEAM)
    - nota_grado: escala 0-10
    - nota_examen: escala 0-1000 (examen real ULEAM)
    - puntaje: escala 0-1000
    
    Reglas:
    - Ecuatoriano: puntaje = (nota_grado * 100 * 0.5) + (nota_examen * 0.5)
    - Extranjero: puntaje = nota_examen
    - Sin examen: nota_examen = 0
    """
    nota_grado = datos_aspirante.get("nota_grado", 0)
    nota_examen = datos_aspirante.get("nota_examen", 0)  # Si no existe, es 0 (no rindió examen)
    nacionalidad = datos_aspirante.get("nacionalidad", "").upper()
    
    # Verificar si es ecuatoriano
    es_ecuatoriano = nacionalidad == "ECUATORIANO" or datos_aspirante.get("pais_origen", "").upper() == "ECUADOR"
    
    if es_ecuatoriano:
        # Ecuatoriano: (nota_grado * 100 * 0.5) + (nota_examen * 0.5)
        # nota_grado está en escala 0-10, se convierte a 0-1000 multiplicando por 100
        # nota_examen ya está en escala 0-1000
        puntaje = (nota_grado * 100 * 0.5) + (nota_examen * 0.5)
    else:
        # Extranjero: solo nota de examen (ya está en escala 0-1000)
        puntaje = nota_examen
    
    # Redondear a 2 decimales para mantener precisión pero evitar valores como 8.44
    return round(puntaje, 2)

class SistemaFacade:#Clase Fachada del sistema
    def __init__(self):
        self.repo = RepositorioAspirantesJSON()
        self.auth = ServicioAutenticacion(self.repo)
        self.recuperacion = ServicioRecuperacion(self.repo)
        # Importar gestores de estado y sedes
        from core.estado_sistema import GestorEstadoSistema
        from core.gestor_sedes import GestorSedes
        from core.gestor_puntajes import GestorPuntajes
        from core.gestor_solicitudes import GestorSolicitudes
        from core.autenticacion_interna import ServicioAutenticacionInterna
        from core.gestor_examenes import GestorExamenes
        self.estado = GestorEstadoSistema()
        self.sedes = GestorSedes()
        self.puntajes = GestorPuntajes()
        self.solicitudes = GestorSolicitudes()
        self.auth_interna = ServicioAutenticacionInterna()
        self.examenes = GestorExamenes()
        
        # Recalcular puntajes incorrectos al inicializar el sistema
        self.recalcular_puntajes_incorrectos()
    
    def calcular_puntaje(self, datos_aspirante: dict) -> float:
        """Wrapper para calcular_puntaje_aspirante"""
        return calcular_puntaje_aspirante(datos_aspirante)
    
    def recalcular_puntajes_incorrectos(self):
        """
        Recalcula automáticamente los puntajes que están incorrectamente calculados.
        También distribuye nota_examen de forma realista usando datos existentes:
        - Si tiene puntaje_mayor_eval_4_ult_periodos, lo usa como nota_examen
        - Si no, deja nota_examen = 0 (sin examen) para algunos aspirantes
        Esto crea una distribución realista: aprobados, reprobados y sin examen.
        """
        aspirantes = self.repo.leer_todos()
        actualizados = 0
        
        for a in aspirantes:
            puntaje_actual = a.get("puntaje")
            nota_grado = a.get("nota_grado", 0)
            
            # Distribuir nota_examen de forma realista usando datos existentes
            # Si tiene puntaje_mayor_eval_4_ult_periodos, usarlo como nota_examen (ya está en escala 0-1000)
            if "nota_examen" not in a or a.get("nota_examen", 0) == 0:
                puntaje_historico = a.get("puntaje_mayor_eval_4_ult_periodos")
                if puntaje_historico and isinstance(puntaje_historico, (int, float)) and puntaje_historico > 0:
                    # Usar el puntaje histórico como nota_examen (ya está en escala 0-1000)
                    a["nota_examen"] = int(puntaje_historico)
                else:
                    # Sin examen (nota_examen = 0)
                    a["nota_examen"] = 0
            
            # Recalcular si:
            # 1. No tiene puntaje o es None
            # 2. El puntaje es igual a nota_grado (fue copiado, no calculado)
            # 3. El puntaje es menor a 10 y nota_grado > 0 (probablemente fórmula antigua incorrecta)
            necesita_recalcular = False
            
            if puntaje_actual is None:
                necesita_recalcular = True
            elif isinstance(puntaje_actual, (int, float)) and isinstance(nota_grado, (int, float)):
                # Si el puntaje es exactamente igual a nota_grado, fue copiado incorrectamente
                if abs(puntaje_actual - nota_grado) < 0.01:  # Tolerancia para comparación de floats
                    necesita_recalcular = True
                # Si el puntaje es menor a 10 y hay nota_grado, probablemente es incorrecto
                elif puntaje_actual < 10 and nota_grado > 0:
                    necesita_recalcular = True
            
            if necesita_recalcular:
                nuevo_puntaje = calcular_puntaje_aspirante(a)
                a["puntaje"] = nuevo_puntaje
                actualizados += 1
        
        if actualizados > 0:
            self.repo.guardar_todos(aspirantes)
        
        return actualizados
    def registrar_usuario(self, cedula, usuario, contrasena):#Registrar usuario
        self.auth.crear_usuario(cedula, usuario, contrasena)
    def login(self, usuario, contrasena):#Iniciar sesión
        return self.auth.iniciar_sesion(usuario, contrasena)
    def recuperar_contrasena(self, correo, nueva):#Recuperar contraseña
        self.recuperacion.cambiar_contrasena_por_correo(correo, nueva)
    def obtener_aspirante_por_cedula(self, cedula):
        """Obtiene un aspirante por su cédula"""
        aspirantes = self.repo.leer_todos()
        for a in aspirantes:
            if a.get("numero_identidad", "").strip() == cedula.strip():
                return a
        return None
    def crear_instancia_aspirante(self, datos_aspirante):
        """Crea una instancia de Aspirante desde datos del JSON"""
        aspirante = Aspirante(
            cedula=datos_aspirante.get("numero_identidad", ""),
            nombre=datos_aspirante.get("nombres", ""),
            apellido=datos_aspirante.get("apellidos", ""),
            correo=datos_aspirante.get("correo", ""),
            telefono=datos_aspirante.get("celular", ""),
            titulo=datos_aspirante.get("titulo_bachiller_homologado", ""),
            nota_grado=datos_aspirante.get("nota_grado", 0)
        )
        # Cargar datos adicionales
        aspirante.inscripciones = datos_aspirante.get("inscripcion", {})
        aspirante.sede_asignada = datos_aspirante.get("sede_asignada", {})
        aspirante.puntaje = datos_aspirante.get("puntaje", None)
        return aspirante
    
    def notificar_evaluacion(self, aspirante):
        """
        Notifica al aspirante sobre su evaluación procesada.
        SOLO se muestra si el examen está activo (activo = true).
        """
        datos_aspirante = self.obtener_aspirante_por_cedula(aspirante.cedula_pasaporte)
        if not datos_aspirante:
            return False
        
        # Verificar que tenga inscripción y puntaje
        if not datos_aspirante.get("inscripcion"):
            return False
        
        puntaje = datos_aspirante.get("puntaje")
        if puntaje is None:
            return False
        
        # Verificar que el examen esté activo para mostrar la evaluación
        facultad = datos_aspirante.get("inscripcion", {}).get("facultad")
        if not facultad:
            return False
        
        examen = self.examenes.obtener_examen(facultad)
        if not examen:
            # El examen no está activo, no mostrar evaluación
            return False
        
        # El examen está activo, mostrar notificación
        # Formatear puntaje para mostrar correctamente (entero si es posible, sino con decimales razonables)
        puntaje_formateado = int(puntaje) if puntaje == int(puntaje) else round(puntaje, 1)
        
        print(f"\n{'='*50}")
        print("📋 NOTIFICACIÓN DE EVALUACIÓN")
        print(f"{'='*50}")
        print(f"Su evaluación ha sido procesada.")
        print(f"Puntaje obtenido: {puntaje_formateado}/1000")
        
        # Validar puntaje mínimo
        carrera = datos_aspirante.get("inscripcion", {}).get("carrera")
        if carrera:
            validacion = self.puntajes.validar_puntaje(puntaje, carrera)
            print(f"\n{validacion['mensaje']}")
        
        print(f"{'='*50}\n")
        return True

class Administrador(Usuario, AsignarSede, Cargable, GestionProceso):#Clase Hija Administrador de Usuario
    def __init__(self, cedula, nombre, apellido, correo, cargo):
        super().__init__(cedula, nombre, apellido, correo)
        self.cargo = cargo
        self.fases = {# Diccionario de fases y secuencia
            "inscripcion": {"inicio": None, "fin": None},
            "evaluacion": {"inicio": None, "fin": None},
            "postulacion": {"inicio": None, "fin": None}
        }
        self.orden_fases = ["inscripcion", "evaluacion", "postulacion"]
    def iniciar_sesion(self):#Iniciar sesión
        print(f"Bienvenido Administrador {self.nombre}")
    def cerrar_sesion(self):#Cerrar sesión
        print(f"Hasta luego Administrador {self.nombre}")
    def asignar_sede(self, aspirante, sede, dia_hora=None):#Asignar sede
        if not aspirante.inscripciones:#Verificar inscripción válida
            print(f"No se puede asignar sede a {aspirante.nombre}: no tiene inscripción válida.")
            return
        if dia_hora is None:#Si no se proporciona día y hora
            dia_hora = datetime.now().strftime("%Y-%m-%d %H:%M")#Usar fecha y hora actual
        fecha_inicio = datetime.now().strftime("%Y-%m-%d")#Fecha inicio actual
        fecha_fin = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        repo = RepositorioAspirantesJSON()#Instancia del repositorio
        aspirantes_db = repo.leer_todos()#Leer todos los aspirantes
        for a in aspirantes_db:#Buscar aspirante por cédula
            if a["numero_identidad"] == aspirante.cedula_pasaporte:
                a["sede_asignada"] = {
                    "sede": sede,
                    "facultad": aspirante.inscripciones["facultad"],
                    "carrera": aspirante.inscripciones["carrera"],
                    "hora_dia": dia_hora,
                    "fecha_inicio_eval": fecha_inicio,
                    "fecha_fin_eval": fecha_fin
                }
                repo.guardar_todos(aspirantes_db)#Guardar datos
                print(f"Administrador {self.nombre} ha asignado la sede {sede} a {aspirante.nombre}.")
                print(f"Horario: {dia_hora}, Evaluación del {fecha_inicio} al {fecha_fin}")
                return
        print("No se encontró al aspirante en la base de datos.")
    def cargar_datos(self):#Cargar datos
        print("El administrador está cargando datos...")
    def gestionar_soporte(self, solicitud):#Gestionar soporte
        print(f"Administrador {self.nombre} está gestionando la solicitud: {solicitud}")
    def _abrir_fase(self, fase, fecha_inicio, fecha_fin):#Abrir fase
        if fecha_inicio > fecha_fin:#Fecha inicio no puede ser mayor a fecha fin
            raise ValueError("La fecha inicio no puede ser mayor a la fecha fin")
        if self.fases[fase]["inicio"] is not None:#Validar si la fase ya está abierta
            raise ValueError(f"{fase.capitalize()} ya fue abierta")
        idx = self.orden_fases.index(fase)#Obtener índice de la fase
        if idx > 0:# Validar que la fase anterior esté cerrada
            fase_anterior = self.orden_fases[idx - 1]#Obtener fase anterior
            if self.fases[fase_anterior]["fin"] is None:#Validar si la fase anterior está cerrada
                raise ValueError(f"No se puede abrir {fase} antes de cerrar {fase_anterior}")
        self.fases[fase]["inicio"] = fecha_inicio#Abrir fase con fechas
        self.fases[fase]["fin"] = fecha_fin#Cerrar fase con fechas
        print(f"{fase.capitalize()} abierta desde {fecha_inicio} hasta {fecha_fin}")
    def _cerrar_fase(self, fase):#Cerrar fase
        if self.fases[fase]["inicio"] is None:#Validar si la fase está abierta
            print(f"No se puede cerrar {fase} que no se ha abierto")
            return
        self.fases[fase]["fin"] = date.today()#Cerrar fase con fecha actual
        print(f"{fase.capitalize()} cerrada")
    def _fase_activa(self, fase):#Verificar si fase está activa
        inicio = self.fases[fase]["inicio"]#Fecha inicio
        fin = self.fases[fase]["fin"]#Fecha fin
        if not inicio or not fin:#Si no hay fechas, fase no está activa
            return False
        hoy = date.today()#Fecha actual
        return inicio <= hoy <= fin#Verificar si la fase está activa
    def abrir_inscripciones(self, fecha_inicio, fecha_fin):#Abrir inscripciones
        self._abrir_fase("inscripcion", fecha_inicio, fecha_fin)
    def cerrar_inscripciones(self):#Cerrar inscripciones
        self._cerrar_fase("inscripcion")
    def inscripciones_activas(self):#Verificar si inscripciones están activas
        return self._fase_activa("inscripcion")
    def abrir_evaluaciones(self, fecha_inicio, fecha_fin):#Abrir evaluación
        self._abrir_fase("evaluacion", fecha_inicio, fecha_fin)
    def cerrar_evaluaciones(self):#Cerrar evaluación
        self._cerrar_fase("evaluacion")
    def evaluaciones_activas(self):#Verificar si evaluación está activa
        return self._fase_activa("evaluacion")
    def abrir_postulaciones(self, fecha_inicio, fecha_fin):#Abrir postulaciones
        self._abrir_fase("postulacion", fecha_inicio, fecha_fin)
    def cerrar_postulaciones(self):#Cerrar postulaciones
        self._cerrar_fase("postulacion")
    def postulaciones_activas(self):#Verificar si postulaciones están activas
        return self._fase_activa("postulacion")

class Aspirante(Usuario, Cargable, SolicitudAsistencia, GestorSede, RegistroInscripcion):#Clase Hija Aspirante de Usuario
    def __init__(self, cedula, nombre, apellido, correo, telefono, titulo, nota_grado):
        super().__init__(cedula, nombre, apellido, correo)
        self.telefono = telefono
        self.titulo = titulo
        self.nombre = nombre
        self._nota_grado = None
        self.nota_grado = nota_grado
        self.inscripciones = {}#Guardar inscripciones
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))#Directorio base (raíz del proyecto)
        ruta_fac = os.path.join(base_dir, "data", "facultad_carrera.json")#Ruta archivo JSON real
        try:#Intentar cargar el archivo JSON
            with open(ruta_fac, "r", encoding="utf-8") as f:
                self.facultades_carreras = json.load(f)
        except Exception as e:#Si no existe, usar valor por defecto simplificado
            print("Error cargando facultades y carreras:", e)
            self.facultades_carreras = {
                "Ciencias de la Salud": ["Enfermería", "Fisioterapia", "Laboratorio Clínico", "Medicina", "Nutrición y Dietética", "Odontología", "Psicología", "Terapia Ocupacional"],
                "Ciencias Administrativas, Contables y Comercio": ["Administración De Empresas", "Auditoría y Control de Gestión", "Comercio Exterior", "Contabilidad Y Auditoría", "Gestión de Talento Humano", "Finanzas", "Gestión de la Información Gerencial", "Mercadotecnia o Marketing", "Gestión Pública y Desarrollo"],
                "Educación, Turismo y Humanidades": ["Educación Inicial", "Educación Básica", "Educación Básica Bilingüe", "Educación Inicial Bilingüe", "Educación Inclusiva", "Entrenamiento Deportivo", "Gestión Hotelera Internacional", "Pedagogía de la Lengua y la Literatura", "Pedagogía de los Idiomas Nacionales y Extranjeros", "Psicología Educativa", "Pedagogía de la Actividad Física y el Deporte", "Turismo Sostenible"],
                "Ingeniería, Industria y Arquitectura": ["Arquitectura", "Electricidad", "Ingeniería Civil", "Ingeniería Industrial", "Ingeniería Marítima"],
                "Ciencias de la Vida y Tecnologías": ["Agroindustria", "Agronegocios", "Agropecuaria", "Alimentos", "Biología", "Ingeniería Ambiental", "Software", "Tecnologías De La Información"],
                "Ciencias Sociales, Derecho y Bienestar": ["Comunicación", "Ciencias Políticas y Relaciones Internacionales", "Criminología y Ciencias Forenses", "Derecho", "Economía", "Trabajo Social"],
                "Artes": ["Arqueología", "Artes Escénicas", "Artes Plásticas", "Diseño Textil e Indumentaria", "Sociología"],
                "Formación Técnicas y Tecnológicas": ["Bienes Raíces", "Construcción Sismo Resistente", "Gastronomía", "Metalmecánica", "Comunicación para Televisión, Relaciones Públicas y Protocolo"]
            }
    @property#Propiedad nota grado
    def nota_grado(self):
        return self._nota_grado
    @nota_grado.setter#Setter nota grado con validación
    def nota_grado(self, valor):
        if not (0 <= valor <= 10):
            raise ValueError("La nota debe estar entre 0 y 10.")
        self._nota_grado = valor
    def iniciar_sesion(self):
        print(f"Aspirante {self.nombre} inició sesión.")
    def cerrar_sesion(self):
        print(f"Aspirante {self.nombre} cerró sesión.")
    def cargar_datos(self):
        print("El aspirante ha cargado sus datos.")
    def crear_solicitud_asistencia(self, asunto):
        print(f"Aspirante {self.nombre} creó una solicitud sobre: {asunto}")
    def estado_solicitud(self, estado):
        print(f"Estado de solicitud: {estado}")
    def notificar_sede(self):
        """Notifica la sede del aspirante - lee desde inscripcion.sede (fuente única)"""
        repo = RepositorioAspirantesJSON()
        aspirantes = repo.leer_todos()
        for a in aspirantes:  # Buscar aspirante por cédula
            if a["numero_identidad"] == self.cedula_pasaporte:
                inscripcion = a.get("inscripcion", {})
                sede_asignada_admin = a.get("sede_asignada", None)
                
                # Prioridad: sede_asignada (por administrador) > inscripcion.sede (por aspirante)
                if sede_asignada_admin:
                    # Sede asignada por administrador (con horario y evaluación)
                    print(f"\n=== SEDE DE EVALUACIÓN ASIGNADA ===")
                    print(f"Aspirante: {self.nombre} {self.apellido}")
                    print(f"Sede: {sede_asignada_admin.get('sede', 'N/A')}")
                    print(f"Facultad: {sede_asignada_admin.get('facultad', 'N/A')}")
                    print(f"Carrera: {sede_asignada_admin.get('carrera', 'N/A')}")
                    print(f"Horario: {sede_asignada_admin.get('hora_dia', 'N/A')}")
                    print(f"Evaluación: del {sede_asignada_admin.get('fecha_inicio_eval', 'N/A')} al {sede_asignada_admin.get('fecha_fin_eval', 'N/A')}")
                    print("=" * 35)
                elif inscripcion and inscripcion.get("sede"):
                    # Sede seleccionada durante inscripción
                    print(f"\n=== SEDE DE INSCRIPCIÓN ===")
                    print(f"Aspirante: {self.nombre} {self.apellido}")
                    print(f"Sede: {inscripcion.get('sede', 'N/A')}")
                    print(f"Facultad: {inscripcion.get('facultad', 'N/A')}")
                    print(f"Carrera: {inscripcion.get('carrera', 'N/A')}")
                    print("Estado: Sede seleccionada, pendiente de asignación por administrador")
                    print("=" * 35)
                else:
                    # No tiene sede
                    print(f"Aspirante {self.nombre} aún no tiene sede seleccionada.")
                return
        print(f"Aspirante {self.nombre} no se encontró en la base de datos.")
    def imprimir_documentacion_sede(self, sede):
        print(f"Aspirante {self.nombre} imprime documentación para la sede: {sede}")
    def registrar_inscripcion(self, facultad: str, carrera: str, sede: str):#Registrar inscripción
        """Registra la inscripción del aspirante con cálculo automático de puntaje"""
        fac_lc = facultad.strip().lower()#Normalizar entrada
        car_lc = carrera.strip().lower()#Normalizar entrada
        for fac, carreras in self.facultades_carreras.items():#Buscar facultad
            if fac.lower() == fac_lc:#Facultad encontrada
                for c in carreras:#Buscar carrera
                    if c.lower() == car_lc:#Carrera encontrada
                        # Guardar inscripción con sede obligatoria
                        self.inscripciones = {
                            "facultad": fac,
                            "carrera": c,
                            "sede": sede
                        }
                        print(f"Aspirante {self.nombre} inscrito en {fac} - {c}")
                        print(f"Sede seleccionada: {sede}")
                        repo = RepositorioAspirantesJSON()#Instancia del repositorio
                        aspirantes = repo.leer_todos()#Leer todos los aspirantes
                        for a in aspirantes:#Buscar aspirante por cédula
                            if a["numero_identidad"] == self.cedula_pasaporte:#Encontrado aspirante
                                a["inscripcion"] = self.inscripciones#Guardar inscripción
                                
                                # Asegurar que nota_examen exista en el JSON (default 0 si no existe)
                                if "nota_examen" not in a:
                                    a["nota_examen"] = 0
                                
                                # Calcular y guardar puntaje automáticamente (solo si no existe)
                                # NO mostrar el puntaje aquí, solo calcularlo silenciosamente
                                if "puntaje" not in a or a.get("puntaje") is None:
                                    a["puntaje"] = calcular_puntaje_aspirante(a)
                                
                                repo.guardar_todos(aspirantes)#Guardar datos
                                print("Inscripción guardada en la base de datos.")
                                return
                        print("No se encontró al aspirante en la base de datos.")
                        return
                print(f"No se encontró la carrera '{carrera}' en la facultad '{fac}'.")
                return
        print(f"No se encontró la facultad '{facultad}'.")


class Soporte(Usuario):#Clase Hija Soporte de Usuario
    def iniciar_sesion(self):
        print(f"Soporte {self.nombre} inició sesión.")
    def cerrar_sesion(self):
        print(f"Soporte {self.nombre} cerró sesión.")
    def recibir_asistencia(self, aspirante):
        print(f"Soporte atendiendo a {aspirante.nombre}")
    def derivar_asistencia(self, administrador):#Derivar asistencia
        print(f"Soporte deriva la asistencia al Administrador {administrador.nombre}")

class Profesor(Usuario):#Clase Hija Profesor de Usuario
    def __init__(self, cedula, nombre, apellido, correo, facultad):
        super().__init__(cedula, nombre, apellido, correo)
        self.facultad = facultad
    def iniciar_sesion(self):
        print(f"Profesor {self.nombre} inició sesión.")
    def cerrar_sesion(self):
        print(f"Profesor {self.nombre} cerró sesión.")
    def crear_cuestionario(self, tema, cantidad):
        print(f"Profesor {self.nombre} creó un cuestionario de '{tema}' con {cantidad} preguntas.")

class ManejadorAsistencia(ABC):#Clase abstracta ManejadorAsistencia
    def __init__(self, siguiente=None):
        self.siguiente = siguiente
    @abstractmethod#Método manejar solicitud
    def manejar(self, solicitud):
        pass

class SoporteHandler(ManejadorAsistencia):#Clase SoporteHandler
    def manejar(self, solicitud):#Manejar solicitud
        if solicitud == "tecnico":#Si es técnico
            print("Soporte resolvió el problema técnico")
        elif self.siguiente:#Si hay siguiente en la cadena
            print("Soporte escala al Administrador")
            self.siguiente.manejar(solicitud)

class AdministradorHandler(ManejadorAsistencia):#Clase AdministradorHandler
    def manejar(self, solicitud):#Manejar solicitud
        if solicitud in ["academico", "grave"]:#Si es académico o grave
            print("Administrador resolvió el problema")
        else:#Solicitud no válida
            print("Solicitud no válida")
