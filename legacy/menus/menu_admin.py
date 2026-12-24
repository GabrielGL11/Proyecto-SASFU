"""
Menú del Administrador del Sistema SASFU
"""
from datetime import date, datetime
from core.usuario import Administrador, RepositorioAspirantesJSON, SistemaFacade
from core.estado_sistema import GestorEstadoSistema
from core.gestor_sedes import GestorSedes


def menu_admin():
    """Menú principal del administrador"""
    # Inicializar servicios
    sistema = SistemaFacade()
    
    # Autenticación
    print("\n" + "=" * 50)
    print("    INICIO DE SESIÓN - ADMINISTRADOR")
    print("=" * 50)
    correo = input("Correo: ").strip()
    contrasena = input("Contraseña: ").strip()
    
    resultado = sistema.auth_interna.autenticar(correo, contrasena)
    if not resultado["exito"]:
        print(f"\n❌ {resultado['mensaje']}")
        return
    
    usuario_data = resultado["usuario"]
    if usuario_data.get("rol") != "administrador":
        print("\n❌ Acceso denegado. Este usuario no es administrador.")
        return
    
    # Crear instancia del administrador
    admin = Administrador(
        usuario_data.get("cedula", "01010101"),
        usuario_data.get("nombre", "Admin"),
        usuario_data.get("apellido", "Sistema"),
        usuario_data.get("correo", "admin@sasfu.edu.ec"),
        "Administrador Principal"
    )
    
    estado = sistema.estado
    sedes = sistema.sedes
    
    print(f"\n✅ {resultado['mensaje']}")
    admin.iniciar_sesion()
    
    while True:
        print("\n" + "=" * 50)
        print("    MENÚ DE ADMINISTRADOR")
        print("=" * 50)
        print("1. Abrir inscripciones")
        print("2. Cerrar inscripciones")
        print("3. Ver estado de inscripciones")
        print("4. Asignar sede a aspirante")
        print("5. Ver información de aspirantes")
        print("6. Listar sedes disponibles")
        print("7. Habilitar examen de admisión")
        print("8. Finalizar examen de admisión")
        print("9. Ver solicitudes derivadas")
        print("10. Resolver solicitud derivada")
        print("11. Salir")
        print("=" * 50)
        
        opcion = input("Seleccione una opción: ").strip()
        
        if opcion == "1":
            abrir_inscripciones(estado)
        elif opcion == "2":
            cerrar_inscripciones(estado)
        elif opcion == "3":
            ver_estado_inscripciones(estado)
        elif opcion == "4":
            asignar_sede_aspirante(admin, sistema, sedes)
        elif opcion == "5":
            ver_informacion_aspirantes(sistema)
        elif opcion == "6":
            listar_sedes(sedes)
        elif opcion == "7":
            habilitar_examen(admin, sistema)
        elif opcion == "8":
            finalizar_examen(admin, sistema)
        elif opcion == "9":
            ver_solicitudes_derivadas(sistema)
        elif opcion == "10":
            resolver_solicitud_derivada(admin, sistema)
        elif opcion == "11":
            admin.cerrar_sesion()
            print("\nSaliendo del menú de administrador...")
            break
        else:
            print("\n❌ Opción inválida. Por favor, seleccione una opción válida.")


def abrir_inscripciones(estado: GestorEstadoSistema):
    """Abre el período de inscripciones"""
    print("\n=== ABRIR INSCRIPCIONES ===")
    
    # Verificar si ya están configuradas (activa=True)
    if estado.inscripciones_configuradas():
        print("⚠️  Las inscripciones ya están configuradas.")
        estado_info = estado.obtener_estado_inscripciones()
        print(f"   Estado: {estado_info['estado_real']}")
        print(f"   Fecha inicio: {estado_info['fecha_inicio']}")
        print(f"   Fecha fin: {estado_info['fecha_fin']}")
        print("   Debe cerrarlas primero antes de abrir un nuevo período.")
        return
    
    try:
        fecha_inicio_str = input("Ingrese fecha de inicio (YYYY-MM-DD): ").strip()
        fecha_fin_str = input("Ingrese fecha de fin (YYYY-MM-DD): ").strip()
        
        fecha_inicio = date.fromisoformat(fecha_inicio_str)
        fecha_fin = date.fromisoformat(fecha_fin_str)
        
        estado.abrir_inscripciones(fecha_inicio, fecha_fin)
        print("✅ Inscripciones abiertas exitosamente.")
    except ValueError as e:
        print(f"❌ Error: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")


def cerrar_inscripciones(estado: GestorEstadoSistema):
    """Cierra el período de inscripciones"""
    print("\n=== CERRAR INSCRIPCIONES ===")
    
    # Verificar si están configuradas (activa=True)
    if not estado.inscripciones_configuradas():
        print("⚠️  Las inscripciones no están configuradas (ya están cerradas).")
        return
    
    # Mostrar información del estado actual
    estado_info = estado.obtener_estado_inscripciones()
    print(f"Estado actual: {estado_info['estado_real']}")
    print(f"Fecha inicio: {estado_info['fecha_inicio']}")
    print(f"Fecha fin: {estado_info['fecha_fin']}")
    
    confirmar = input("\n¿Está seguro de cerrar las inscripciones? (s/n): ").strip().lower()
    if confirmar == "s":
        estado.cerrar_inscripciones()
        print("✅ Inscripciones cerradas exitosamente.")
    else:
        print("Operación cancelada.")


def ver_estado_inscripciones(estado: GestorEstadoSistema):
    """Muestra el estado actual de las inscripciones"""
    print("\n=== ESTADO DE INSCRIPCIONES ===")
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
        from datetime import date
        hoy = date.today()
        fecha_inicio = date.fromisoformat(estado_info['fecha_inicio']) if estado_info['fecha_inicio'] else None
        fecha_fin = date.fromisoformat(estado_info['fecha_fin']) if estado_info['fecha_fin'] else None
        
        if fecha_inicio and fecha_fin:
            if hoy < fecha_inicio:
                dias_restantes = (fecha_inicio - hoy).days
                print(f"Días hasta inicio: {dias_restantes}")
            elif hoy > fecha_fin:
                dias_pasados = (hoy - fecha_fin).days
                print(f"Días desde finalización: {dias_pasados}")
            else:
                dias_restantes = (fecha_fin - hoy).days
                print(f"Días restantes: {dias_restantes}")
    else:
        print("No hay período de inscripciones configurado.")


def asignar_sede_aspirante(admin: Administrador, sistema: SistemaFacade, sedes: GestorSedes):
    """Asigna una sede a un aspirante"""
    print("\n=== ASIGNAR SEDE A ASPIRANTE ===")
    
    cedula = input("Ingrese la cédula del aspirante: ").strip()
    
    # Buscar aspirante
    datos_aspirante = sistema.obtener_aspirante_por_cedula(cedula)
    if not datos_aspirante:
        print("❌ No se encontró al aspirante con esa cédula.")
        return
    
    # Crear instancia del aspirante
    aspirante = sistema.crear_instancia_aspirante(datos_aspirante)
    aspirante.inscripciones = datos_aspirante.get("inscripcion", {})
    
    # Verificar que tenga inscripción
    if not aspirante.inscripciones:
        print("❌ El aspirante no tiene una inscripción válida.")
        return
    
    print(f"\nAspirante encontrado: {aspirante.nombre} {aspirante.apellido}")
    print(f"Inscrito en: {aspirante.inscripciones.get('facultad')} - {aspirante.inscripciones.get('carrera')}")
    
    # Selección de sede por menú numérico
    print("\n=== SELECCIÓN DE SEDE ===")
    sedes_disponibles = sedes.listar_sedes()
    for i, sede in enumerate(sedes_disponibles, 1):
        print(f"  {i}. {sede}")
    
    while True:
        try:
            opcion_sede = input(f"\nSeleccione una sede (1-{len(sedes_disponibles)}): ").strip()
            indice_sede = int(opcion_sede) - 1
            if 0 <= indice_sede < len(sedes_disponibles):
                sede_input = sedes_disponibles[indice_sede]
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(sedes_disponibles)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Asignar sede
    dia_hora = input("Ingrese día y hora (YYYY-MM-DD HH:MM) o presione Enter para usar fecha/hora actual: ").strip()
    if not dia_hora:
        dia_hora = None
    
    try:
        admin.asignar_sede(aspirante, sede_input, dia_hora)
        print("✅ Sede asignada exitosamente.")
    except Exception as e:
        print(f"❌ Error al asignar sede: {e}")


def ver_informacion_aspirantes(sistema: SistemaFacade):
    """Muestra información básica de los aspirantes"""
    print("\n=== INFORMACIÓN DE ASPIRANTES ===")
    
    repo = sistema.repo
    aspirantes = repo.leer_todos()
    
    if not aspirantes:
        print("No hay aspirantes registrados.")
        return
    
    print(f"\nTotal de aspirantes: {len(aspirantes)}")
    print("\n" + "-" * 80)
    
    for a in aspirantes[:10]:  # Mostrar primeros 10
        print(f"Cédula: {a.get('numero_identidad', 'N/A')}")
        print(f"Nombre: {a.get('nombres', 'N/A')} {a.get('apellidos', 'N/A')}")
        print(f"Correo: {a.get('correo', 'N/A')}")
        if "puntaje" in a and a["puntaje"] is not None:
            puntaje = a["puntaje"]
            # Formatear puntaje para mostrar correctamente (entero si es posible, sino con decimales razonables)
            puntaje_formateado = int(puntaje) if isinstance(puntaje, (int, float)) and puntaje == int(puntaje) else round(float(puntaje), 1)
            print(f"Puntaje: {puntaje_formateado}/1000")
        inscripcion = a.get('inscripcion', {})
        if inscripcion:
            print(f"Inscripción: {inscripcion.get('facultad', 'N/A')} - {inscripcion.get('carrera', 'N/A')}")
            if inscripcion.get('sede'):
                print(f"Sede: {inscripcion.get('sede')}")
        else:
            print("Inscripción: Sin inscripción")
        print("-" * 80)
    
    if len(aspirantes) > 10:
        print(f"\n... y {len(aspirantes) - 10} aspirantes más.")


def listar_sedes(sedes: GestorSedes):
    """Lista todas las sedes disponibles"""
    print("\n=== SEDES DISPONIBLES ===")
    sedes_lista = sedes.listar_sedes()
    
    if not sedes_lista:
        print("No hay sedes registradas.")
        return
    
    for i, sede in enumerate(sedes_lista, 1):
        print(f"  {i}. {sede}")


def ver_solicitudes_derivadas(sistema: SistemaFacade):
    """Muestra las solicitudes derivadas al administrador"""
    print("\n=== SOLICITUDES DERIVADAS ===")
    
    solicitudes = sistema.solicitudes.obtener_solicitudes_derivadas()
    
    if not solicitudes:
        print("No hay solicitudes derivadas pendientes.")
        return
    
    print(f"\nTotal de solicitudes derivadas: {len(solicitudes)}")
    print("\n" + "-" * 80)
    
    for s in solicitudes:
        print(f"ID: {s.get('id')}")
        print(f"Aspirante: {s.get('nombre_aspirante')} (Cédula: {s.get('cedula_aspirante')})")
        print(f"Asunto: {s.get('asunto')}")
        if s.get('descripcion'):
            print(f"Descripción: {s.get('descripcion')}")
        print(f"Fecha creación: {s.get('fecha_creacion')}")
        print(f"Derivada por: {s.get('derivada_por', 'N/A')}")
        print(f"Fecha derivación: {s.get('fecha_derivacion', 'N/A')}")
        print("-" * 80)


def resolver_solicitud_derivada(admin: Administrador, sistema: SistemaFacade):
    """Permite al administrador resolver una solicitud derivada"""
    print("\n=== RESOLVER SOLICITUD DERIVADA ===")
    
    solicitudes = sistema.solicitudes.obtener_solicitudes_derivadas()
    
    if not solicitudes:
        print("No hay solicitudes derivadas pendientes.")
        return
    
    # Mostrar solicitudes disponibles
    print("\nSolicitudes derivadas disponibles:")
    for s in solicitudes:
        print(f"  {s.get('id')}. {s.get('asunto')} - {s.get('nombre_aspirante')}")
    
    try:
        id_solicitud = int(input("\nIngrese el ID de la solicitud a resolver: ").strip())
        
        solicitud = sistema.solicitudes.obtener_solicitud(id_solicitud)
        if not solicitud:
            print("❌ Solicitud no encontrada.")
            return
        
        if solicitud.get("estado") != "derivada":
            print("❌ Esta solicitud no está derivada o ya fue resuelta.")
            return
        
        # Mostrar detalles
        print(f"\nDetalles de la solicitud:")
        print(f"  Aspirante: {solicitud.get('nombre_aspirante')}")
        print(f"  Asunto: {solicitud.get('asunto')}")
        if solicitud.get('descripcion'):
            print(f"  Descripción: {solicitud.get('descripcion')}")
        
        confirmar = input("\n¿Desea resolver esta solicitud? (s/n): ").strip().lower()
        if confirmar == "s":
            if sistema.solicitudes.resolver_solicitud(id_solicitud, admin.nombre, "Administrador"):
                print("✅ Solicitud resuelta exitosamente.")
            else:
                print("❌ Error al resolver la solicitud.")
        else:
            print("Operación cancelada.")
    except ValueError:
        print("❌ Debe ingresar un número válido.")
    except Exception as e:
        print(f"❌ Error: {e}")


def habilitar_examen(admin: Administrador, sistema: SistemaFacade):
    """Habilita un examen de admisión para una facultad"""
    print("\n=== HABILITAR EXAMEN DE ADMISIÓN ===")
    
    # Cargar facultades desde el JSON
    import json
    import os
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ruta_fac = os.path.join(base_dir, "data", "facultad_carrera.json")
    
    try:
        with open(ruta_fac, "r", encoding="utf-8") as f:
            facultades_data = json.load(f)
        facultades = list(facultades_data.keys())
    except Exception as e:
        print(f"❌ Error cargando facultades: {e}")
        return
    
    # Selección de facultad por menú numérico
    print("\nFacultades disponibles:")
    for i, fac in enumerate(facultades, 1):
        print(f"  {i}. {fac}")
    
    while True:
        try:
            opcion_fac = input(f"\nSeleccione una facultad (1-{len(facultades)}): ").strip()
            indice_fac = int(opcion_fac) - 1
            if 0 <= indice_fac < len(facultades):
                facultad_seleccionada = facultades[indice_fac]
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(facultades)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Verificar si ya existe un examen habilitado
    examen_existente = sistema.examenes.obtener_examen(facultad_seleccionada)
    if examen_existente:
        print(f"\n⚠️  Ya existe un examen habilitado para {facultad_seleccionada}:")
        print(f"   Fecha: {examen_existente.get('fecha')}")
        print(f"   Hora: {examen_existente.get('hora')}")
        print(f"   Aula: {examen_existente.get('aula')}")
        modificar = input("\n¿Desea modificar este examen? (s/n): ").strip().lower()
        if modificar != "s":
            return
    
    # Solicitar datos del examen
    print(f"\nIngrese los datos del examen para {facultad_seleccionada}:")
    fecha = input("Fecha (YYYY-MM-DD): ").strip()
    hora = input("Hora (HH:MM): ").strip()
    aula = input("Aula: ").strip()
    
    if not fecha or not hora or not aula:
        print("❌ Todos los campos son obligatorios.")
        return
    
    # Validar que la fecha no sea pasada
    try:
        fecha_examen = date.fromisoformat(fecha)
        fecha_actual = date.today()
        if fecha_examen < fecha_actual:
            print("❌ No se puede habilitar un examen con una fecha pasada.")
            return
    except ValueError:
        print("❌ Formato de fecha inválido. Use YYYY-MM-DD.")
        return
    
    try:
        examen = sistema.examenes.habilitar_examen(facultad_seleccionada, fecha, hora, aula)
        print(f"\n✅ Examen habilitado exitosamente para {facultad_seleccionada}")
        print(f"   Fecha: {examen['fecha']}")
        print(f"   Hora: {examen['hora']}")
        print(f"   Aula: {examen['aula']}")
        print(f"   Estado: Activo")
    except Exception as e:
        print(f"❌ Error al habilitar examen: {e}")


def finalizar_examen(admin: Administrador, sistema: SistemaFacade):
    """Permite al administrador finalizar/deshabilitar un examen de admisión"""
    print("\n=== FINALIZAR EXAMEN DE ADMISIÓN ===")
    
    # Obtener exámenes activos
    examenes_activos = sistema.examenes.listar_examenes_habilitados()
    
    if not examenes_activos:
        print("⚠️  No hay exámenes activos para finalizar.")
        return
    
    # Mostrar exámenes activos
    print("\nExámenes activos:")
    for i, examen in enumerate(examenes_activos, 1):
        print(f"  {i}. {examen.get('facultad', 'N/A')} - {examen.get('fecha', 'N/A')} {examen.get('hora', 'N/A')} - Aula {examen.get('aula', 'N/A')}")
    
    while True:
        try:
            opcion = input(f"\nSeleccione un examen para finalizar (1-{len(examenes_activos)}): ").strip()
            indice = int(opcion) - 1
            if 0 <= indice < len(examenes_activos):
                examen_seleccionado = examenes_activos[indice]
                facultad = examen_seleccionado.get('facultad')
                break
            else:
                print(f"❌ Opción inválida. Debe ser un número entre 1 y {len(examenes_activos)}.")
        except ValueError:
            print("❌ Debe ingresar un número válido.")
    
    # Confirmar finalización
    print(f"\nExamen seleccionado:")
    print(f"   Facultad: {facultad}")
    print(f"   Fecha: {examen_seleccionado.get('fecha', 'N/A')}")
    print(f"   Hora: {examen_seleccionado.get('hora', 'N/A')}")
    print(f"   Aula: {examen_seleccionado.get('aula', 'N/A')}")
    
    confirmar = input("\n¿Está seguro de finalizar este examen? (s/n): ").strip().lower()
    if confirmar == "s":
        try:
            sistema.examenes.finalizar_examen(facultad)
            print(f"\n✅ Examen finalizado exitosamente para {facultad}")
            print(f"   Los aspirantes ya no verán la información de este examen.")
        except Exception as e:
            print(f"❌ Error al finalizar examen: {e}")
    else:
        print("Operación cancelada.")
