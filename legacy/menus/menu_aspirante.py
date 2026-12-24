"""
Menú del Aspirante del Sistema SASFU
"""
from core.usuario import Aspirante, SistemaFacade
from core.estado_sistema import GestorEstadoSistema
from core.gestor_sedes import GestorSedes


def menu_aspirante():
    """Menú principal del aspirante"""
    sistema = SistemaFacade()
    estado = sistema.estado
    sedes = sistema.sedes
    usuario_actual = None
    
    while True:
        print("\n" + "=" * 50)
        print("    MENÚ DE ASPIRANTE")
        print("=" * 50)
        
        if usuario_actual is None:
            print("1. Activar cuenta")
            print("2. Iniciar sesión")
            print("3. Salir")
        else:
            print(f"Usuario: {usuario_actual.nombre} {usuario_actual.apellido}")
            print("1. Realizar inscripción")
            print("2. Ver estado de inscripción")
            print("3. Ver sede asignada")
            print("4. Solicitar asistencia")
            print("5. Cerrar sesión")
            print("6. Salir")
        print("=" * 50)
        
        opcion = input("Seleccione una opción: ").strip()
        
        if usuario_actual is None:
            if opcion == "1":
                activar_cuenta(sistema)
            elif opcion == "2":
                usuario_actual = iniciar_sesion(sistema)
            elif opcion == "3":
                print("\nSaliendo...")
                break
            else:
                print("\n❌ Opción inválida.")
        else:
            if opcion == "1":
                realizar_inscripcion(usuario_actual, sistema, estado, sedes)
            elif opcion == "2":
                ver_estado_inscripcion(usuario_actual, sistema)
                # Mostrar evaluación solo cuando el aspirante consulta su estado
                
            elif opcion == "3":
                ver_sede_asignada(usuario_actual)
            elif opcion == "4":
                solicitar_asistencia(usuario_actual, sistema)
            elif opcion == "5":
                usuario_actual.cerrar_sesion()
                usuario_actual = None
                print("Sesión cerrada.")
            elif opcion == "6":
                if usuario_actual:
                    usuario_actual.cerrar_sesion()
                print("\nSaliendo...")
                break
            else:
                print("\n❌ Opción inválida.")


def activar_cuenta(sistema: SistemaFacade):
    """Activa la cuenta de un aspirante usando su cédula"""
    print("\n=== ACTIVAR CUENTA ===")
    
    cedula = input("Ingrese su cédula o pasaporte: ").strip()
    
    # Verificar que el aspirante exista en la base de datos
    datos_aspirante = sistema.obtener_aspirante_por_cedula(cedula)
    if not datos_aspirante:
        print("❌ No se encontró un aspirante con esa cédula en el sistema.")
        print("   Verifique su cédula o contacte con soporte.")
        return
    
    # Verificar si ya tiene cuenta activa
    if datos_aspirante.get("usuario"):
        print("⚠️  Ya tiene una cuenta activa.")
        print("   Use la opción 'Iniciar sesión' para acceder.")
        return
    
    print(f"\nAspirante encontrado: {datos_aspirante.get('nombres')} {datos_aspirante.get('apellidos')}")
    
    # Crear contraseña
    contrasena = input("Ingrese su contraseña: ").strip()
    confirmar = input("Confirme su contraseña: ").strip()
    
    if contrasena != confirmar:
        print("❌ Las contraseñas no coinciden.")
        return
    
    if not contrasena:
        print("❌ La contraseña no puede estar vacía.")
        return
    
    try:
        sistema.registrar_usuario(cedula, cedula, contrasena)
        print("✅ Cuenta activada exitosamente.")
        print("   Ahora puede iniciar sesión.")
    except ValueError as e:
        print(f"❌ Error: {e}")


def iniciar_sesion(sistema: SistemaFacade):
    """Inicia sesión del aspirante"""
    print("\n=== INICIAR SESIÓN ===")
    
    usuario = input("Ingrese su usuario (cédula): ").strip()
    contrasena = input("Ingrese su contraseña: ").strip()
    
    # Verificar credenciales
    if not sistema.login(usuario, contrasena):
        return None
    
    # Obtener datos del aspirante
    datos_aspirante = sistema.obtener_aspirante_por_cedula(usuario)
    if not datos_aspirante:
        print("❌ Error al cargar datos del aspirante.")
        return None
    
    # Crear instancia del aspirante
    aspirante = sistema.crear_instancia_aspirante(datos_aspirante)
    aspirante.inscripciones = datos_aspirante.get("inscripcion", {})
    aspirante.sede_asignada = datos_aspirante.get("sede_asignada", {})
    
    aspirante.iniciar_sesion()
    print(f"✅ Bienvenido, {aspirante.nombre}!")
    
    return aspirante


def realizar_inscripcion(aspirante: Aspirante, sistema: SistemaFacade, 
                        estado: GestorEstadoSistema, sedes: GestorSedes):
    """Realiza la inscripción del aspirante"""
    print("\n=== REALIZAR INSCRIPCIÓN ===")
    
    # Verificar que las inscripciones estén abiertas
    if not estado.inscripciones_activas():
        print("❌ Las inscripciones no están abiertas actualmente.")
        estado_info = estado.obtener_estado_inscripciones()
        if estado_info["fecha_inicio"]:
            print(f"   Período: {estado_info['fecha_inicio']} - {estado_info['fecha_fin']}")
        return
    
    # Verificar si ya tiene inscripción
    if aspirante.inscripciones:
        print("⚠️  Ya tiene una inscripción registrada:")
        print(f"   {aspirante.inscripciones.get('facultad')} - {aspirante.inscripciones.get('carrera')}")
        modificar = input("¿Desea modificar su inscripción? (s/n): ").strip().lower()
        if modificar != "s":
            return
    
    # Selección de facultad por menú numérico
    print("\n=== SELECCIÓN DE FACULTAD ===")
    facultades = list(aspirante.facultades_carreras.keys())
    for i, fac in enumerate(facultades, 1):
        print(f"  {i}. {fac}")
    
    while True:
        try:
            opcion_facultad = input(f"\nSeleccione una facultad (1-{len(facultades)}): ").strip()
            indice_facultad = int(opcion_facultad) - 1
            if 0 <= indice_facultad < len(facultades):
                facultad_encontrada = facultades[indice_facultad]
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(facultades)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Selección de carrera por menú numérico
    print(f"\n=== SELECCIÓN DE CARRERA ===")
    print(f"Facultad seleccionada: {facultad_encontrada}")
    carreras = aspirante.facultades_carreras[facultad_encontrada]
    for i, car in enumerate(carreras, 1):
        print(f"  {i}. {car}")
    
    while True:
        try:
            opcion_carrera = input(f"\nSeleccione una carrera (1-{len(carreras)}): ").strip()
            indice_carrera = int(opcion_carrera) - 1
            if 0 <= indice_carrera < len(carreras):
                carrera_encontrada = carreras[indice_carrera]
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(carreras)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Selección de sede por menú numérico (OBLIGATORIA)
    print(f"\n=== SELECCIÓN DE SEDE (OBLIGATORIA) ===")
    sedes_disponibles = sedes.listar_sedes()
    for i, sede in enumerate(sedes_disponibles, 1):
        print(f"  {i}. {sede}")
    
    while True:
        try:
            opcion_sede = input(f"\nSeleccione una sede (1-{len(sedes_disponibles)}): ").strip()
            indice_sede = int(opcion_sede) - 1
            if 0 <= indice_sede < len(sedes_disponibles):
                sede_seleccionada = sedes_disponibles[indice_sede]
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(sedes_disponibles)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Registrar inscripción
    try:
        aspirante.registrar_inscripcion(facultad_encontrada, carrera_encontrada, sede_seleccionada)
        print("✅ Inscripción realizada exitosamente.")
        
        # Actualizar datos en memoria
        datos_aspirante = sistema.obtener_aspirante_por_cedula(aspirante.cedula_pasaporte)
        if datos_aspirante:
            aspirante.inscripciones = datos_aspirante.get("inscripcion", {})
    except Exception as e:
        print(f"❌ Error al realizar inscripción: {e}")


def ver_estado_inscripcion(aspirante: Aspirante, sistema: SistemaFacade):
    """Muestra el estado de inscripción del aspirante"""
    print("\n=== ESTADO DE INSCRIPCIÓN ===")
    
    # Recargar datos desde el sistema para obtener puntaje actualizado
    datos_aspirante = sistema.obtener_aspirante_por_cedula(aspirante.cedula_pasaporte)
    
    if aspirante.inscripciones:
        print(f"\n✅ Inscripción registrada:")
        print(f"   Facultad: {aspirante.inscripciones.get('facultad', 'N/A')}")
        print(f"   Carrera: {aspirante.inscripciones.get('carrera', 'N/A')}")
        if aspirante.inscripciones.get('sede'):
            print(f"   Sede: {aspirante.inscripciones.get('sede')}")
        
        # Verificar si el examen está activo para mostrar información de evaluación
        facultad = aspirante.inscripciones.get('facultad')
        examen_activo = False
        if facultad:
            examen = sistema.examenes.obtener_examen(facultad)
            if examen:
                examen_activo = True
                print(f"\n📋 EXAMEN DE ADMISIÓN HABILITADO:")
                print(f"   Facultad: {examen.get('facultad', 'N/A')}")
                print(f"   Fecha: {examen.get('fecha', 'N/A')}")
                print(f"   Hora: {examen.get('hora', 'N/A')}")
                print(f"   Aula: {examen.get('aula', 'N/A')}")
        
        # SOLO mostrar puntaje y evaluación si el examen está activo
        if examen_activo and datos_aspirante:
            # Mostrar puntaje si existe
            if "puntaje" in datos_aspirante and datos_aspirante["puntaje"] is not None:
                puntaje = datos_aspirante["puntaje"]
                # Formatear puntaje para mostrar correctamente (entero si es posible, sino con decimales razonables)
                puntaje_formateado = int(puntaje) if isinstance(puntaje, (int, float)) and puntaje == int(puntaje) else round(float(puntaje), 1)
                print(f"\nPuntaje: {puntaje_formateado}/1000")
                
                # Validar puntaje mínimo si tiene carrera
                carrera = datos_aspirante.get("inscripcion", {}).get("carrera")
                if carrera:
                    validacion = sistema.puntajes.validar_puntaje(puntaje, carrera)
                    print(f"{validacion['mensaje']}")
            else:
                print("\nPuntaje: No calculado aún")
    else:
        print("\n❌ No tiene inscripción registrada.")


def solicitar_asistencia(aspirante: Aspirante, sistema: SistemaFacade):
    """Permite al aspirante crear una solicitud de asistencia"""
    print("\n=== SOLICITAR ASISTENCIA ===")
    
    asunto = input("Ingrese el asunto de su solicitud: ").strip()
    if not asunto:
        print("❌ El asunto no puede estar vacío.")
        return
    
    descripcion = input("Ingrese una descripción (opcional, presione Enter para omitir): ").strip()
    
    try:
        solicitud = sistema.solicitudes.crear_solicitud(
            cedula_aspirante=aspirante.cedula_pasaporte,
            nombre_aspirante=f"{aspirante.nombre} {aspirante.apellido}",
            asunto=asunto,
            descripcion=descripcion
        )
        print(f"\n✅ Solicitud creada exitosamente.")
        print(f"   ID de solicitud: {solicitud['id']}")
        print(f"   Estado: {solicitud['estado']}")
        print(f"   Fecha: {solicitud['fecha_creacion']}")
        print("\n   Su solicitud será revisada por el equipo de soporte.")
    except Exception as e:
        print(f"❌ Error al crear solicitud: {e}")


def ver_sede_asignada(aspirante: Aspirante):
    """Muestra la sede asignada al aspirante"""
    print("\n=== SEDE ASIGNADA ===")
    aspirante.notificar_sede()
