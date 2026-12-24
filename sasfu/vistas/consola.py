"""Vista de consola. Solo entrada/salida; toda la lógica vive en controlador y servicios."""
from datetime import date
from getpass import getpass

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.perfil import CAMPOS_REPORTABLES
from sasfu.errores import ErrorSASFU
from sasfu.vistas.base import Vista


class VistaConsola(Vista):
    def __init__(self, controlador, entrada=input, clave=getpass, salida=print):
        super().__init__(controlador)
        self._in, self._clave, self._out = entrada, clave, salida

    # ---------------------------------------------------------------- utilidades
    def _menu(self, titulo, opciones):
        self._out(f"\n=== {titulo} ===")
        for i, (texto, _) in enumerate(opciones, 1):
            self._out(f"{i}. {texto}")
        self._out("0. Volver / salir")
        eleccion = self._in("Opción: ").strip()
        if eleccion == "0":
            return False
        try:
            accion = opciones[int(eleccion) - 1][1]
        except (ValueError, IndexError):
            self._out("Opción inválida.")
            return True
        try:
            accion()
        except (ErrorSASFU, ValueError) as e:
            self._out(f"✗ {e}")
        return True

    def _elegir(self, titulo, items):
        self._out(f"\n{titulo}")
        for i, it in enumerate(items, 1):
            self._out(f"  {i}. {it}")
        try:
            return items[int(self._in("Número: ")) - 1]
        except (ValueError, IndexError):
            raise ErrorSASFU("Selección inválida.")

    # ---------------------------------------------------------------- principal
    def ejecutar(self):
        try:
            self._out("SASFU — primer ingreso: su usuario y contraseña inicial son su cédula o pasaporte.")
            while self._menu("SASFU - Admisión", [("Ingresar", self._ingresar)]):
                pass
        except (EOFError, KeyboardInterrupt):
            self._out("\nSesión terminada.")

    def _ingresar(self):
        usuario = self._in("Usuario: ").strip()
        sesion = self._c.iniciar_sesion(usuario, self._clave("Contraseña: "))
        if sesion.debe_cambiar_contrasena:
            self._out("Debe cambiar su contraseña antes de continuar.")
            while sesion.debe_cambiar_contrasena:
                try:
                    self._c.cambiar_contrasena(self._clave("Contraseña actual: "), self._clave("Nueva contraseña: "))
                except ErrorSASFU as e:
                    self._out(f"✗ {e}")
                    if self._in("¿Reintentar? (s/n): ").lower() != "s":
                        self._c.cerrar_sesion()
                        return
        if not self._c.es_admin():
            self._exigir_contacto()
        self._out(f"Bienvenido/a, {self._c.nombre_visible()}.")
        panel = self._panel_admin if self._c.es_admin() else self._panel_aspirante
        while panel():
            pass
        self._c.cerrar_sesion()

    def _exigir_contacto(self):
        """Tras el cambio de contraseña se piden correo y/o teléfono (basta uno)."""
        while not self._c.contacto_completo():
            self._out("\nRegistre al menos un medio de contacto (puede dejar el otro vacío).")
            try:
                self._c.actualizar_perfil(correo=self._in("Correo: "), telefono=self._in("Teléfono (09XXXXXXXX): "))
            except ErrorSASFU as e:
                self._out(f"✗ {e}")

    # ---------------------------------------------------------------- aspirante
    def _panel_aspirante(self):
        e = self._c.estado_proceso()
        self._out(f"\nProceso {e['codigo']} — fase actual: {e['fase']}")
        opciones = [("Mis datos (ver y editar)", self._perfil), ("Reportar un dato incorrecto", self._reportar),
                    ("Inscribirme", self._inscribirse)]
        if e.get("simulador_activo"):
            opciones.append(("Rendir examen (simulador)", self._examen))
        opciones += [("Ver nota del examen", self._ver_nota), ("Ver resultado final", self._resultado)]
        return self._menu("Aspirante", opciones)

    def _perfil(self):
        p = self._c.perfil()
        self._out(f"Identificación: {p['identificacion']} ({p['tipo'].lower()}) · Nacimiento: {p['fecha_nacimiento']} "
                  f"({p['edad']} años) · Nacionalidad: {p['nacionalidad']}")
        self._out(f"Nota de grado: {p['nota_grado']:.2f} · Acciones afirmativas: {', '.join(p['condiciones']) or 'ninguna'}")
        self._out("(Estos datos vienen del Registro Nacional y no se editan aquí; use 'Reportar un dato incorrecto'.)")
        self._out(f"Nombres: {p['nombres']} · Apellidos: {p['apellidos']} · Correo: {p['correo'] or '—'} · "
                  f"Teléfono: {p['telefono'] or '—'}")
        if self._in("¿Editar nombres, apellidos, correo o teléfono? (s/n): ").lower() != "s":
            return
        self._out("Enter deja el valor como está; escriba '-' para borrar correo o teléfono.")
        cambios = {}
        for campo in ("nombres", "apellidos", "correo", "telefono"):
            v = self._in(f"{campo.capitalize()} [{p[campo]}]: ").strip()
            if v:
                cambios[campo] = "" if v == "-" else v
        if cambios:
            self._c.actualizar_perfil(**cambios)
            self._out("✓ Datos actualizados.")

    def _reportar(self):
        campo = self._elegir("¿Qué dato está mal?", list(CAMPOS_REPORTABLES))
        self._c.reportar_dato(campo, self._in("Explique qué está mal: "))
        self._out("✓ Reporte enviado al administrador.")

    def _inscribirse(self):
        cat = self._c.catalogo
        fac = self._elegir("Facultad:", cat.facultades())
        carrera = self._elegir("Carrera:", cat.carreras(fac))
        sede = self._elegir("Sede:", cat.sedes())
        i = self._c.inscribirse(fac, carrera, sede)
        self._out(f"✓ Inscrito en {i.carrera} ({i.sede}).")

    def _examen(self):
        intento = self._c.iniciar_examen()
        self._out(f"Examen de {len(intento.preguntas)} preguntas. Tiempo máximo hasta {intento.limite:%H:%M}.")
        self._out("Responda con A-D; Enter deja la pregunta sin responder.")
        for a in intento.preguntas:
            if a.respuesta is not None:
                continue
            self._out(f"\n[{a.orden}/{len(intento.preguntas)}] ({a.pregunta.materia.value}) {a.pregunta.enunciado}")
            for letra, texto in zip("ABCD", a.opciones_mostradas):
                self._out(f"   {letra}) {texto}")
            r = self._in("Respuesta: ").strip().upper()
            if r in list("ABCD"):
                self._c.responder(a.orden, "ABCD".index(r))
        final = self._c.finalizar_examen()
        self._out(f"✓ Examen terminado. Su nota: {final.nota:.2f} / 1000")

    def _ver_nota(self):
        n = self._c.nota_examen()
        self._out("Su nota del examen aún no está registrada." if n is None else f"Nota del examen: {n:.2f} / 1000")

    def _resultado(self):
        r = self._c.mi_resultado()
        if r is None:
            self._out("Los resultados finales aún no han sido publicados.")
            return
        self._out(f"Examen: {r.nota_examen:.2f} | Nota de grado (x100): {r.nota_grado:.2f} | "
                  f"Puntos de acción afirmativa: {r.puntos_accion_afirmativa:.2f}")
        self._out(f"NOTA FINAL: {r.nota_final:.2f}")

    # ---------------------------------------------------------------- administrador
    def _panel_admin(self):
        e = self._c.estado_proceso()
        self._out(f"\nProceso {e['codigo']} — fase actual: {e['fase']}")
        return self._menu("Administrador", [
            ("Lista de pasos del proceso", self._pasos), ("Cargar Registro Nacional (CSV)", self._cargar_registro),
            ("Cronograma del proceso", self._cronograma), ("Porcentajes y puntos", self._config),
            ("Simulador de examen y banco de preguntas (opcional)", self._simulador),
            ("Habilitar el proceso para los aspirantes", self._habilitar),
            ("Cargar notas del examen (CSV, JSON o Excel)", self._cargar_notas),
            ("Cerrar evaluación", self._cerrar), ("Publicar resultados", self._publicar),
            ("Reporte de resultados", self._reporte), ("Auditoría de cambios", self._auditoria),
            ("Datos reportados por aspirantes", self._reportes)])

    def _pasos(self):
        for p in self._c.preparacion():
            marca = "—" if p.hecho is None else ("✓" if p.hecho else "○")
            self._out(f" {marca} {p.numero}. {p.titulo}  [{p.detalle}]")

    def _cargar_registro(self):
        r = self._c.importar_registro(self._in("Ruta del CSV del Registro Nacional: ").strip())
        self._mostrar_carga(r)

    def _cargar_notas(self):
        r = self._c.importar_notas(self._in("Ruta del archivo de notas: ").strip())
        self._mostrar_carga(r)

    def _mostrar_carga(self, r):
        self._out(f"✓ {r.resumen()}.")
        for e in r.errores[:10]:
            self._out(f"   ✗ {e}")
        if len(r.errores) > 10:
            self._out(f"   … y {len(r.errores) - 10} más")

    def _simulador(self):
        e = self._c.estado_proceso()
        self._out(f"Simulador: {'ACTIVO' if e['simulador_activo'] else 'inactivo'}")
        for m, n in self._c.resumen_banco().items():
            self._out(f"  {m.value}: {n} preguntas")
        ruta = self._in("Ruta de un CSV de preguntas para importar (Enter = no importar): ").strip()
        if ruta:
            r = self._c.importar_banco(ruta)
            self._out(f"✓ {r.agregadas} agregadas, {r.repetidas} repetidas, {len(r.errores)} con error.")
        if self._in(f"¿{'Desactivar' if e['simulador_activo'] else 'Activar'} el simulador? (s/n): ").lower() == "s":
            self._c.activar_simulador(not e["simulador_activo"])
            self._out("✓ Hecho.")

    def _habilitar(self):
        self._c.habilitar_proceso()
        self._out("✓ Proceso habilitado: los aspirantes ya pueden ingresar.")

    def _cronograma(self):
        e = self._c.estado_proceso()
        if e["codigo"]:
            self._out(f"Proceso {e['codigo']}: inscripción {e['inscripcion'][0]} a {e['inscripcion'][1]} | "
                      f"evaluación {e['evaluacion'][0]} a {e['evaluacion'][1]}")
        f = lambda t: date.fromisoformat(self._in(f"{t} (AAAA-MM-DD): ").strip())
        codigo = self._in(f"Código del proceso [{e['codigo'] or '2026-2'}]: ").strip() or e["codigo"] or "2026-2"
        self._c.guardar_cronograma(codigo, f("Inicio inscripción"), f("Fin inscripción"),
                                   f("Inicio evaluación"), f("Fin evaluación"))
        self._out("✓ Cronograma guardado.")

    def _config(self):
        cfg = self._c.como_se_calcula()
        self._out(f"Peso examen {cfg.peso_examen:g} | peso nota de grado {cfg.peso_grado:g} | tope vulnerabilidad {cfg.tope_vulnerabilidad:g}")
        for c in AccionAfirmativa:
            self._out(f"  {c.etiqueta}: {cfg.puntos[c]:g} pts")
        if self._in("¿Modificar? (s/n): ").lower() != "s":
            return
        pe = float(self._in("Nuevo peso del examen (0-1): "))
        puntos = {}
        while self._in("¿Cambiar puntos de alguna condición? (s/n): ").lower() == "s":
            c = self._elegir("Condición:", list(AccionAfirmativa))
            puntos[c] = float(self._in(f"Puntos para {c.etiqueta}: "))
        self._c.editar_configuracion(peso_examen=pe, peso_grado=round(1 - pe, 6), puntos=puntos)
        self._out("✓ Configuración guardada y registrada en la auditoría.")

    def _auditoria(self):
        for x in self._c.auditoria():
            self._out(f"{x.fecha:%Y-%m-%d %H:%M} {x.usuario}: {x.campo} {x.anterior} -> {x.nuevo}")

    def _cerrar(self):
        self._out(f"✓ Evaluación cerrada; {self._c.cerrar_evaluacion()} exámenes del simulador en curso fueron calificados.")

    def _publicar(self):
        self._out(f"✓ Resultados publicados para {self._c.publicar()} aspirantes. La configuración queda bloqueada.")

    def _reporte(self):
        for r in self._c.reporte():
            self._out(f"{r.identificacion}  examen {r.nota_examen:7.2f}  puntos {r.puntos_accion_afirmativa:5.1f}  FINAL {r.nota_final:7.2f}")

    def _reportes(self):
        pendientes = self._c.reportes_pendientes()
        for r in pendientes:
            self._out(f"#{r.id} {r.fecha:%Y-%m-%d} {r.identificacion} [{r.campo}] {r.detalle}")
        if not pendientes:
            self._out("No hay reportes pendientes.")
        elif (n := self._in("Número de reporte a marcar como atendido (Enter = ninguno): ").strip()):
            self._c.atender_reporte(int(n))
            self._out("✓ Marcado como atendido.")
