"""
Menú del Soporte del Sistema SASFU
"""
from core.usuario import Soporte, SistemaFacade
from core.estado_sistema import GestorEstadoSistema


def menu_soporte():
    """Menú principal del soporte"""
    # Inicializar servicios
    sistema = SistemaFacade()
    
    # Autenticación
    print("\n" + "=" * 50)
    print("    INICIO DE SESIÓN - SOPORTE")
    print("=" * 50)
    correo = input("Correo: ").strip()
    contrasena = input("Contraseña: ").strip()
    
    resultado = sistema.auth_interna.autenticar(correo, contrasena)
    if not resultado["exito"]:
        print(f"\n❌ {resultado['mensaje']}")
        return
    
    usuario_data = resultado["usuario"]
    if usuario_data.get("rol") != "soporte":
        print("\n❌ Acceso denegado. Este usuario no es de soporte.")
        return
    
    # Crear instancia del soporte
    soporte = Soporte(
        usuario_data.get("cedula", "02020202"),
        usuario_data.get("nombre", "Soporte"),
        usuario_data.get("apellido", "Sistema"),
        usuario_data.get("correo", "soporte@sasfu.edu.ec")
    )
    
    estado = sistema.estado
    
    print(f"\n✅ {resultado['mensaje']}")
    soporte.iniciar_sesion()
    
    while True:
        print("\n" + "=" * 50)
        print("    MENÚ DE SOPORTE")
        print("=" * 50)
        print("1. Consultar aspirante por cédula")
        print("2. Ver estado de inscripciones del sistema")
        print("3. Listar aspirantes con inscripción")
        print("4. Ver información de aspirante")
        print("5. Ver solicitudes de asistencia")
        print("6. Resolver solicitud")
        print("7. Derivar solicitud al administrador")
        print("8. Salir")
        print("=" * 50)
        
        opcion = input("Seleccione una opción: ").strip()
        
        if opcion == "1":
            consultar_aspirante(sistema)
        elif opcion == "2":
            ver_estado_inscripciones(estado)
        elif opcion == "3":
            listar_aspirantes_inscritos(sistema)
        elif opcion == "4":
            ver_informacion_aspirante(sistema)
        elif opcion == "5":
            ver_solicitudes_asistencia(sistema)
        elif opcion == "6":
            resolver_solicitud(soporte, sistema)
        elif opcion == "7":
            derivar_solicitud(soporte, sistema)
        elif opcion == "8":
            soporte.cerrar_sesion()
            print("\nSaliendo del menú de soporte...")
            break
        else:
            print("\n❌ Opción inválida. Por favor, seleccione una opción válida.")


def consultar_aspirante(sistema: SistemaFacade):
    """Consulta información de un aspirante por su cédula"""
    print("\n=== CONSULTAR ASPIRANTE ===")
    
    cedula = input("Ingrese la cédula del aspirante: ").strip()
    
    datos_aspirante = sistema.obtener_aspirante_por_cedula(cedula)
    if not datos_aspirante:
        print("❌ No se encontró un aspirante con esa cédula.")
        return
    
    print("\n" + "-" * 60)
    print("INFORMACIÓN DEL ASPIRANTE")
    print("-" * 60)
    print(f"Cédula: {datos_aspirante.get('numero_identidad', 'N/A')}")
    print(f"Nombre: {datos_aspirante.get('nombres', 'N/A')} {datos_aspirante.get('apellidos', 'N/A')}")
    print(f"Correo: {datos_aspirante.get('correo', 'N/A')}")
    print(f"Teléfono: {datos_aspirante.get('celular', 'N/A')}")
    if "puntaje" in datos_aspirante and datos_aspirante["puntaje"] is not None:
        puntaje = datos_aspirante["puntaje"]
        # Formatear puntaje para mostrar correctamente (entero si es posible, sino con decimales razonables)
        puntaje_formateado = int(puntaje) if isinstance(puntaje, (int, float)) and puntaje == int(puntaje) else round(float(puntaje), 1)
        print(f"Puntaje: {puntaje_formateado}/1000")
    else:
        print(f"Puntaje: No calculado")
    
    # Estado de cuenta
    if datos_aspirante.get('usuario'):
        print(f"Estado cuenta: ✅ Activa")
    else:
        print(f"Estado cuenta: ❌ No activada")
    
    # Inscripción
    inscripcion = datos_aspirante.get('inscripcion', {})
    if inscripcion:
        print(f"\nInscripción:")
        print(f"  Facultad: {inscripcion.get('facultad', 'N/A')}")
        print(f"  Carrera: {inscripcion.get('carrera', 'N/A')}")
        if inscripcion.get('sede'):
            print(f"  Sede: {inscripcion.get('sede')}")
    else:
        print(f"\nInscripción: ❌ Sin inscripción")
    
    # Sede asignada por administrador (si existe)
    sede_asignada = datos_aspirante.get('sede_asignada', {})
    if sede_asignada:
        print(f"\nSede asignada por administrador:")
        print(f"  Sede: {sede_asignada.get('sede', 'N/A')}")
        print(f"  Horario: {sede_asignada.get('hora_dia', 'N/A')}")
        print(f"  Evaluación: {sede_asignada.get('fecha_inicio_eval', 'N/A')} - {sede_asignada.get('fecha_fin_eval', 'N/A')}")
    else:
        if inscripcion and inscripcion.get('sede'):
            print(f"\nSede asignada: ⏳ Pendiente (sede seleccionada: {inscripcion.get('sede')})")
        else:
            print(f"\nSede asignada: ❌ Sin sede asignada")
    
    print("-" * 60)


def ver_estado_inscripciones(estado: GestorEstadoSistema):
    """Muestra el estado de las inscripciones del sistema"""
    print("\n=== ESTADO DE INSCRIPCIONES DEL SISTEMA ===")
    estado_info = estado.obtener_estado_inscripciones()
    
    # Determinar el ícono según el estado real
    estado_real = estado_info.get('estado_real', 'DESCONOCIDO')
    iconos = {
        "CERRADAS": "🔴",
        "ABIERTAS": "🟢",
        "CONFIGURADAS (fechas futuras)": "🟡",
        "FINALIZADAS (período vencido)": "🟠"
    }
    icono = iconos.get(estado_real, "⚪")
    
    print(f"Estado: {icono} {estado_real}")
    
    if estado_info["activa"]:
        print(f"Fecha inicio: {estado_info['fecha_inicio']}")
        print(f"Fecha fin: {estado_info['fecha_fin']}")
    else:
        if estado_info["fecha_inicio"]:
            print(f"Último período: {estado_info['fecha_inicio']} - {estado_info['fecha_fin']}")
        else:
            print("No hay período de inscripciones configurado.")


def listar_aspirantes_inscritos(sistema: SistemaFacade):
    """Lista los aspirantes que tienen inscripción"""
    print("\n=== ASPIRANTES CON INSCRIPCIÓN ===")
    
    repo = sistema.repo
    aspirantes = repo.leer_todos()
    
    aspirantes_inscritos = [a for a in aspirantes if a.get('inscripcion')]
    
    if not aspirantes_inscritos:
        print("No hay aspirantes con inscripción registrada.")
        return
    
    print(f"\nTotal de aspirantes inscritos: {len(aspirantes_inscritos)}")
    print("\n" + "-" * 80)
    
    for a in aspirantes_inscritos[:20]:  # Mostrar primeros 20
        inscripcion = a.get('inscripcion', {})
        print(f"Cédula: {a.get('numero_identidad', 'N/A')}")
        print(f"Nombre: {a.get('nombres', 'N/A')} {a.get('apellidos', 'N/A')}")
        print(f"Inscripción: {inscripcion.get('facultad', 'N/A')} - {inscripcion.get('carrera', 'N/A')}")
        if inscripcion.get('sede'):
            print(f"Sede: {inscripcion.get('sede')}")
        print("-" * 80)
    
    if len(aspirantes_inscritos) > 20:
        print(f"\n... y {len(aspirantes_inscritos) - 20} aspirantes más.")


def ver_informacion_aspirante(sistema: SistemaFacade):
    """Muestra información detallada de un aspirante"""
    print("\n=== INFORMACIÓN DETALLADA DE ASPIRANTE ===")
    
    cedula = input("Ingrese la cédula del aspirante: ").strip()
    
    datos_aspirante = sistema.obtener_aspirante_por_cedula(cedula)
    if not datos_aspirante:
        print("❌ No se encontró un aspirante con esa cédula.")
        return
    
    print("\n" + "=" * 60)
    print("INFORMACIÓN COMPLETA DEL ASPIRANTE")
    print("=" * 60)
    print(f"Cédula: {datos_aspirante.get('numero_identidad', 'N/A')}")
    print(f"Nombre completo: {datos_aspirante.get('nombres', 'N/A')} {datos_aspirante.get('apellidos', 'N/A')}")
    print(f"Correo: {datos_aspirante.get('correo', 'N/A')}")
    print(f"Teléfono: {datos_aspirante.get('celular', 'N/A')}")
    print(f"Nota de grado: {datos_aspirante.get('nota_grado', 'N/A')}")
    if "puntaje" in datos_aspirante and datos_aspirante["puntaje"] is not None:
        puntaje = datos_aspirante["puntaje"]
        # Formatear puntaje para mostrar correctamente (entero si es posible, sino con decimales razonables)
        puntaje_formateado = int(puntaje) if isinstance(puntaje, (int, float)) and puntaje == int(puntaje) else round(float(puntaje), 1)
        print(f"Puntaje: {puntaje_formateado}/1000")
    else:
        print(f"Puntaje: No calculado")
    
    # Estado de cuenta
    print(f"\n--- Estado de Cuenta ---")
    if datos_aspirante.get('usuario'):
        print(f"✅ Cuenta activa")
        print(f"Usuario: {datos_aspirante.get('usuario')}")
    else:
        print(f"❌ Cuenta no activada")
    
    # Inscripción
    print(f"\n--- Inscripción ---")
    inscripcion = datos_aspirante.get('inscripcion', {})
    if inscripcion:
        print(f"✅ Inscripción registrada")
        print(f"Facultad: {inscripcion.get('facultad', 'N/A')}")
        print(f"Carrera: {inscripcion.get('carrera', 'N/A')}")
        if inscripcion.get('sede'):
            print(f"Sede: {inscripcion.get('sede')}")
    else:
        print(f"❌ Sin inscripción")
    
    # Sede asignada por administrador (si existe)
    print(f"\n--- Sede Asignada ---")
    sede_asignada = datos_aspirante.get('sede_asignada', {})
    if sede_asignada:
        print(f"✅ Sede asignada por administrador")
        print(f"Sede: {sede_asignada.get('sede', 'N/A')}")
        print(f"Facultad: {sede_asignada.get('facultad', 'N/A')}")
        print(f"Carrera: {sede_asignada.get('carrera', 'N/A')}")
        print(f"Horario: {sede_asignada.get('hora_dia', 'N/A')}")
        print(f"Evaluación: {sede_asignada.get('fecha_inicio_eval', 'N/A')} - {sede_asignada.get('fecha_fin_eval', 'N/A')}")
    else:
        if inscripcion and inscripcion.get('sede'):
            print(f"⏳ Pendiente de asignación por administrador")
            print(f"Sede seleccionada: {inscripcion.get('sede')}")
        else:
            print(f"❌ Sin sede asignada")
    
    print("=" * 60)


def ver_solicitudes_asistencia(sistema: SistemaFacade):
    """Muestra todas las solicitudes de asistencia"""
    print("\n=== SOLICITUDES DE ASISTENCIA ===")
    
    solicitudes = sistema.solicitudes.listar_solicitudes()
    
    if not solicitudes:
        print("No hay solicitudes de asistencia registradas.")
        return
    
    # Filtrar por estado
    print("\nFiltrar por estado:")
    print("1. Todas")
    print("2. Pendientes")
    print("3. Resueltas")
    print("4. Derivadas")
    
    filtro = input("Seleccione una opción (1-4): ").strip()
    
    estados = {
        "1": None,
        "2": "pendiente",
        "3": "resuelta",
        "4": "derivada"
    }
    
    estado_filtro = estados.get(filtro, None)
    if estado_filtro:
        solicitudes = sistema.solicitudes.listar_solicitudes(estado_filtro)
    
    print(f"\nTotal de solicitudes: {len(solicitudes)}")
    print("\n" + "-" * 80)
    
    for s in solicitudes:
        estado_icono = {
            "pendiente": "🟡",
            "resuelta": "✅",
            "derivada": "🔴"
        }
        icono = estado_icono.get(s.get("estado", ""), "⚪")
        
        print(f"{icono} ID: {s.get('id')} | Estado: {s.get('estado', 'N/A').upper()}")
        print(f"   Aspirante: {s.get('nombre_aspirante')} (Cédula: {s.get('cedula_aspirante')})")
        print(f"   Asunto: {s.get('asunto')}")
        if s.get('descripcion'):
            print(f"   Descripción: {s.get('descripcion')}")
        print(f"   Fecha creación: {s.get('fecha_creacion')}")
        if s.get('fecha_resolucion'):
            print(f"   Resuelta por: {s.get('resuelta_por')} - {s.get('fecha_resolucion')}")
        if s.get('derivada_a'):
            print(f"   Derivada a: {s.get('derivada_a')} - {s.get('fecha_derivacion')}")
        print("-" * 80)


def resolver_solicitud(soporte: Soporte, sistema: SistemaFacade):
    """Permite al soporte resolver una solicitud simple"""
    print("\n=== RESOLVER SOLICITUD ===")
    
    solicitudes_pendientes = sistema.solicitudes.listar_solicitudes("pendiente")
    
    if not solicitudes_pendientes:
        print("No hay solicitudes pendientes.")
        return
    
    # Mostrar solicitudes pendientes
    print("\nSolicitudes pendientes:")
    for s in solicitudes_pendientes:
        print(f"  {s.get('id')}. {s.get('asunto')} - {s.get('nombre_aspirante')}")
    
    try:
        id_solicitud = int(input("\nIngrese el ID de la solicitud a resolver: ").strip())
        
        solicitud = sistema.solicitudes.obtener_solicitud(id_solicitud)
        if not solicitud:
            print("❌ Solicitud no encontrada.")
            return
        
        if solicitud.get("estado") != "pendiente":
            print("❌ Esta solicitud ya fue procesada.")
            return
        
        # Mostrar detalles
        print(f"\nDetalles de la solicitud:")
        print(f"  Aspirante: {solicitud.get('nombre_aspirante')}")
        print(f"  Asunto: {solicitud.get('asunto')}")
        if solicitud.get('descripcion'):
            print(f"  Descripción: {solicitud.get('descripcion')}")
        
        # Determinar si es simple o grave
        print("\n¿Puede resolver esta solicitud?")
        print("1. Sí, es un problema simple")
        print("2. No, requiere derivación al administrador")
        
        opcion = input("Seleccione una opción (1-2): ").strip()
        
        if opcion == "1":
            confirmar = input("\n¿Confirmar resolución? (s/n): ").strip().lower()
            if confirmar == "s":
                if sistema.solicitudes.resolver_solicitud(id_solicitud, soporte.nombre, "Soporte"):
                    print("✅ Solicitud resuelta exitosamente.")
                    soporte.recibir_asistencia(None)  # Simular atención
                else:
                    print("❌ Error al resolver la solicitud.")
            else:
                print("Operación cancelada.")
        elif opcion == "2":
            print("\nDerivando solicitud al administrador...")
            if sistema.solicitudes.derivar_solicitud(id_solicitud, soporte.nombre):
                print("✅ Solicitud derivada al administrador exitosamente.")
                # Simular derivación
                from core.usuario import Administrador
                admin_dummy = Administrador("01010101", "Admin", "Sistema", "admin@sasfu.edu.ec", "Admin")
                soporte.derivar_asistencia(admin_dummy)
            else:
                print("❌ Error al derivar la solicitud.")
        else:
            print("❌ Opción inválida.")
    except ValueError:
        print("❌ Debe ingresar un número válido.")
    except Exception as e:
        print(f"❌ Error: {e}")


def derivar_solicitud(soporte: Soporte, sistema: SistemaFacade):
    """Permite al soporte derivar una solicitud al administrador"""
    print("\n=== DERIVAR SOLICITUD AL ADMINISTRADOR ===")
    
    solicitudes_pendientes = sistema.solicitudes.listar_solicitudes("pendiente")
    
    if not solicitudes_pendientes:
        print("No hay solicitudes pendientes para derivar.")
        return
    
    # Mostrar solicitudes pendientes
    print("\nSolicitudes pendientes:")
    for s in solicitudes_pendientes:
        print(f"  {s.get('id')}. {s.get('asunto')} - {s.get('nombre_aspirante')}")
    
    try:
        id_solicitud = int(input("\nIngrese el ID de la solicitud a derivar: ").strip())
        
        solicitud = sistema.solicitudes.obtener_solicitud(id_solicitud)
        if not solicitud:
            print("❌ Solicitud no encontrada.")
            return
        
        if solicitud.get("estado") != "pendiente":
            print("❌ Esta solicitud ya fue procesada.")
            return
        
        # Mostrar detalles
        print(f"\nDetalles de la solicitud:")
        print(f"  Aspirante: {solicitud.get('nombre_aspirante')}")
        print(f"  Asunto: {solicitud.get('asunto')}")
        if solicitud.get('descripcion'):
            print(f"  Descripción: {solicitud.get('descripcion')}")
        
        confirmar = input("\n¿Confirmar derivación al administrador? (s/n): ").strip().lower()
        if confirmar == "s":
            if sistema.solicitudes.derivar_solicitud(id_solicitud, soporte.nombre):
                print("✅ Solicitud derivada al administrador exitosamente.")
                # Simular derivación
                from core.usuario import Administrador
                admin_dummy = Administrador("01010101", "Admin", "Sistema", "admin@sasfu.edu.ec", "Admin")
                soporte.derivar_asistencia(admin_dummy)
            else:
                print("❌ Error al derivar la solicitud.")
        else:
            print("Operación cancelada.")
    except ValueError:
        print("❌ Debe ingresar un número válido.")
    except Exception as e:
        print(f"❌ Error: {e}")
