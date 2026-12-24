"""Vista gráfica con Tkinter/ttk. Igual que la consola: solo presenta y delega en el controlador."""
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.perfil import CAMPOS_REPORTABLES
from sasfu.errores import ErrorSASFU
from sasfu.vistas.base import Vista

AZUL, FONDO, TEXTO = "#1f4e79", "#f4f6f9", "#222222"


class VistaGrafica(Vista):
    def __init__(self, controlador):
        super().__init__(controlador)
        self.raiz = tk.Tk()
        self.raiz.title("SASFU — Sistema de admisión")
        self.raiz.geometry("1180x780")
        self.raiz.minsize(1100, 720)
        self.raiz.configure(bg=FONDO)
        self._estilos()
        self._pantalla = None
        self._timer = None

    # ------------------------------------------------------------------ infraestructura
    def _estilos(self):
        s = ttk.Style(self.raiz)
        s.theme_use("clam")
        s.configure(".", background=FONDO, foreground=TEXTO, font=("Segoe UI", 10))
        s.configure("TFrame", background=FONDO)
        s.configure("TLabel", background=FONDO)
        s.configure("Titulo.TLabel", font=("Segoe UI", 18, "bold"), foreground=AZUL)
        s.configure("Sub.TLabel", font=("Segoe UI", 11), foreground="#555555")
        s.configure("Dato.TLabel", font=("Segoe UI", 10, "bold"))
        s.configure("Grande.TLabel", font=("Segoe UI", 28, "bold"), foreground=AZUL)
        s.configure("Pregunta.TLabel", font=("Segoe UI", 12))
        s.configure("TButton", padding=(12, 6))
        s.configure("Acento.TButton", background=AZUL, foreground="white", font=("Segoe UI", 10, "bold"))
        s.map("Acento.TButton", background=[("active", "#2a6aa8")])
        s.configure("Resp.TButton", padding=(4, 2), width=3)
        s.configure("Hecha.TButton", background="#cfe8d5", padding=(4, 2), width=3)
        s.configure("TNotebook", background=FONDO)
        s.configure("TNotebook.Tab", padding=(14, 7), background="#dde3ec")
        s.map("TNotebook.Tab", background=[("selected", "#ffffff"), ("active", "#eaeef5")],
              foreground=[("selected", AZUL)])
        s.configure("TRadiobutton", background=FONDO, font=("Segoe UI", 11))
        s.configure("Treeview", rowheight=24)
        s.map("TCombobox", fieldbackground=[("readonly", "white")])

    def _info(self, texto):
        messagebox.showinfo("SASFU", texto, parent=self.raiz)

    def _error(self, texto):
        messagebox.showerror("SASFU", texto, parent=self.raiz)

    def _confirmar(self, texto) -> bool:
        return messagebox.askyesno("SASFU", texto, parent=self.raiz)

    def _seguro(self, accion):
        """Envuelve un manejador: los errores del dominio se muestran sin cerrar la ventana."""
        def ejecutar(*a):
            try:
                return accion(*a)
            except (ErrorSASFU, ValueError) as e:
                self._error(str(e))
        return ejecutar

    def _cambiar(self, constructor):
        if self._timer:
            self.raiz.after_cancel(self._timer)
            self._timer = None
        if self._pantalla:
            self._pantalla.destroy()
        self._pantalla = ttk.Frame(self.raiz, padding=20)
        self._pantalla.pack(fill="both", expand=True)
        constructor(self._pantalla)

    def ejecutar(self):
        self._cambiar(self._login)
        self.raiz.mainloop()

    @staticmethod
    def _campo(padre, etiqueta, fila, secreto=False, ancho=30):
        ttk.Label(padre, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=6, pady=5)
        e = ttk.Entry(padre, show="•" if secreto else "", width=ancho)
        e.grid(row=fila, column=1, sticky="w", pady=5)
        if secreto:                                   # casilla para ver lo que se escribe
            ver = tk.BooleanVar(value=False)
            ttk.Checkbutton(padre, text="Mostrar", variable=ver,
                            command=lambda: e.configure(show="" if ver.get() else "•")).grid(row=fila, column=2, sticky="w", padx=6)
        return e

    def _encabezado(self, padre, subtitulo):
        cab = ttk.Frame(padre)
        cab.pack(fill="x", pady=(0, 10))
        ttk.Label(cab, text="SASFU", style="Titulo.TLabel").pack(side="left")
        ttk.Label(cab, text=f"   {subtitulo}", style="Sub.TLabel").pack(side="left", pady=(8, 0))
        if self._c.usuario:
            ttk.Button(cab, text="Cerrar sesión", command=self._salir).pack(side="right")
            ttk.Label(cab, text=self._c.nombre_visible(), style="Dato.TLabel").pack(side="right", padx=12)
        e = self._c.estado_proceso()
        texto = (f"Proceso {e['codigo']} · fase actual: {e['fase']}" if e["codigo"]
                 else "Aún no hay un proceso: cargue el registro y defina el cronograma.")
        ttk.Label(padre, text=texto, style="Sub.TLabel").pack(anchor="w")

    def _recargar(self):
        """Reconstruye el panel actual y vuelve a la pestaña en la que estaba."""
        libro = getattr(self, "_libro", None)
        idx = libro.index("current") if libro is not None and libro.winfo_exists() else 0
        self._cambiar(self._panel_admin if self._c.es_admin() else self._panel_aspirante)
        try:
            self._libro.select(min(idx, self._libro.index("end") - 1))
        except tk.TclError:
            pass

    def _salir(self):
        self._c.cerrar_sesion()
        self._cambiar(self._login)

    # ------------------------------------------------------------------ acceso
    def _login(self, p):
        centro = ttk.Frame(p)
        centro.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(centro, text="SASFU", style="Titulo.TLabel").pack()
        ttk.Label(centro, text="Sistema de admisión de aspirantes", style="Sub.TLabel").pack(pady=(0, 14))
        a = ttk.Frame(centro, padding=16)
        a.pack()
        self.e_usuario = self._campo(a, "Usuario:", 0)
        self.e_clave = self._campo(a, "Contraseña:", 1, secreto=True)
        ttk.Button(a, text="Ingresar", style="Acento.TButton", command=self._seguro(self._ingresar)).grid(
            row=2, column=1, sticky="e", pady=10)
        self.e_clave.bind("<Return>", lambda _e: self._seguro(self._ingresar)())
        ttk.Label(centro, text="Primer ingreso: su usuario y contraseña inicial son su cédula o pasaporte.\n"
                               "El sistema le pedirá cambiar la contraseña.", style="Sub.TLabel",
                  justify="center").pack(pady=(10, 0))

    def _ingresar(self):
        sesion = self._c.iniciar_sesion(self.e_usuario.get(), self.e_clave.get())
        if sesion.debe_cambiar_contrasena:
            self._cambiar(self._cambio_obligatorio)
        else:
            self._ir_al_panel()

    def _ir_al_panel(self):
        if not self._c.es_admin() and not self._c.contacto_completo():
            self._cambiar(self._contacto_obligatorio)
        else:
            self._cambiar(self._panel_admin if self._c.es_admin() else self._panel_aspirante)

    def _contacto_obligatorio(self, p):
        centro = ttk.Frame(p)
        centro.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(centro, text="Datos de contacto", style="Titulo.TLabel").pack()
        ttk.Label(centro, text="Registre al menos un medio de contacto para poder avisarle de su proceso.\n"
                               "Puede dejar el otro vacío.", style="Sub.TLabel", justify="center").pack(pady=(0, 12))
        f = ttk.Frame(centro)
        f.pack()
        correo = self._campo(f, "Correo:", 0)
        telefono = self._campo(f, "Teléfono (09XXXXXXXX):", 1)

        def guardar():
            self._c.actualizar_perfil(correo=correo.get(), telefono=telefono.get())
            self._ir_al_panel()
        ttk.Button(f, text="Guardar y continuar", style="Acento.TButton", command=self._seguro(guardar)).grid(
            row=2, column=1, sticky="e", pady=10)

    def _cambio_obligatorio(self, p):
        centro = ttk.Frame(p)
        centro.place(relx=0.5, rely=0.45, anchor="center")
        ttk.Label(centro, text="Cambie su contraseña", style="Titulo.TLabel").pack()
        ttk.Label(centro, text="Es obligatorio en el primer ingreso. Mínimo 8 caracteres con letras y números.",
                  style="Sub.TLabel").pack(pady=(0, 12))
        f = ttk.Frame(centro)
        f.pack()
        actual = self._campo(f, "Contraseña actual:", 0, True)
        nueva = self._campo(f, "Nueva contraseña:", 1, True)
        repetir = self._campo(f, "Repetir nueva:", 2, True)

        def guardar():
            if nueva.get() != repetir.get():
                raise ValueError("Las contraseñas nuevas no coinciden.")
            self._c.cambiar_contrasena(actual.get(), nueva.get())
            self._ir_al_panel()
        ttk.Button(f, text="Guardar y continuar", style="Acento.TButton", command=self._seguro(guardar)).grid(
            row=3, column=1, sticky="e", pady=10)

    # ------------------------------------------------------------------ aspirante
    def _panel_aspirante(self, p):
        self._encabezado(p, "Aspirante")
        libro = self._libro = ttk.Notebook(p)
        libro.pack(fill="both", expand=True, pady=10)
        self._tab_datos(libro)
        self._tab_inscripcion(libro)
        if self._c.estado_proceso().get("simulador_activo"):
            self._tab_examen(libro)
        self._tab_resultados(libro)

    def _fila_datos(self, padre, pares):
        for i, (k, v) in enumerate(pares):
            ttk.Label(padre, text=k, style="Dato.TLabel").grid(row=i, column=0, sticky="ne", padx=8, pady=4)
            ttk.Label(padre, text=v, wraplength=520, justify="left").grid(row=i, column=1, sticky="nw", pady=4)

    def _tab_datos(self, libro):
        f = ttk.Frame(libro, padding=16)
        libro.add(f, text="Mis datos")
        d = self._c.perfil()
        ttk.Label(f, text="Puede corregir o completar", style="Dato.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        cajas = {}
        for i, (campo, etiqueta) in enumerate((("nombres", "Nombres:"), ("apellidos", "Apellidos:"),
                                               ("correo", "Correo:"), ("telefono", "Teléfono:")), start=1):
            cajas[campo] = self._campo(f, etiqueta, i, ancho=34)
            cajas[campo].insert(0, d[campo])

        def guardar():
            cambios = {c: e.get() for c, e in cajas.items() if e.get().strip() != d[c]}
            if not cambios:
                raise ValueError("No hay cambios que guardar.")
            self._c.actualizar_perfil(**cambios)
            self._info("Datos actualizados.")
            self._recargar()
        ttk.Button(f, text="Guardar cambios", style="Acento.TButton", command=self._seguro(guardar)).grid(
            row=5, column=1, sticky="w", pady=6)
        ttk.Label(f, text="Se necesita al menos un contacto (correo o teléfono).", style="Sub.TLabel").grid(
            row=6, column=1, sticky="w")
        ttk.Separator(f).grid(row=7, column=0, columnspan=3, sticky="ew", pady=10)
        ttk.Label(f, text="Del Registro Nacional (no se editan)", style="Dato.TLabel").grid(row=8, column=0, columnspan=2, sticky="w")
        marco = ttk.Frame(f)
        marco.grid(row=9, column=0, columnspan=2, sticky="w")
        self._fila_datos(marco, [(d["tipo"].capitalize(), d["identificacion"]),
                                 ("Nacimiento", f"{d['fecha_nacimiento']} ({d['edad']} años)"),
                                 ("Nacionalidad", d["nacionalidad"]), ("Nota de grado (sobre 10)", f"{d['nota_grado']:.2f}"),
                                 ("Acciones afirmativas", ", ".join(d["condiciones"]) or "Ninguna")])
        # reportar un dato incorrecto (a la derecha)
        r = ttk.LabelFrame(f, text=" ¿Algún dato del registro está mal? ", padding=10)
        r.grid(row=0, column=3, rowspan=10, sticky="n", padx=24)
        campo = ttk.Combobox(r, values=list(CAMPOS_REPORTABLES), state="readonly", width=24)
        campo.grid(row=0, column=0, pady=4)
        detalle = tk.Text(r, width=30, height=6, wrap="word")
        detalle.grid(row=1, column=0, pady=4)

        def reportar():
            self._c.reportar_dato(campo.get(), detalle.get("1.0", "end"))
            detalle.delete("1.0", "end")
            self._info("Reporte enviado al administrador.")
        ttk.Button(r, text="Reportar dato incorrecto", command=self._seguro(reportar)).grid(row=2, column=0, pady=4)

    def _tab_inscripcion(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Inscripción")
        cat = self._c.catalogo
        ins = self._c.mi_inscripcion()
        if ins:
            ttk.Label(f, text="Usted ya está inscrito", style="Titulo.TLabel").pack(anchor="w")
            marco = ttk.Frame(f)
            marco.pack(anchor="w", pady=10)
            self._fila_datos(marco, [("Facultad", ins.facultad), ("Carrera", ins.carrera), ("Sede", ins.sede),
                                     ("Fecha", f"{ins.fecha:%Y-%m-%d %H:%M}")])
            return
        ttk.Label(f, text="Elija su facultad, carrera y sede", style="Sub.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        fac = ttk.Combobox(f, values=cat.facultades(), state="readonly", width=52)
        car = ttk.Combobox(f, values=[], state="readonly", width=52)
        sed = ttk.Combobox(f, values=cat.sedes(), state="readonly", width=52)
        for i, (t, w) in enumerate((("Facultad:", fac), ("Carrera:", car), ("Sede:", sed)), start=1):
            ttk.Label(f, text=t).grid(row=i, column=0, sticky="e", padx=6, pady=6)
            w.grid(row=i, column=1, sticky="w")
        fac.bind("<<ComboboxSelected>>", lambda _e: (car.configure(values=cat.carreras(fac.get())), car.set("")))

        def inscribir():
            if not (fac.get() and car.get() and sed.get()):
                raise ValueError("Elija facultad, carrera y sede.")
            self._c.inscribirse(fac.get(), car.get(), sed.get())
            self._info("Inscripción registrada.")
            self._recargar()
        ttk.Button(f, text="Inscribirme", style="Acento.TButton", command=self._seguro(inscribir)).grid(
            row=4, column=1, sticky="e", pady=14)

    # --- examen
    def _tab_examen(self, libro):
        self._f_examen = ttk.Frame(libro, padding=20)
        libro.add(self._f_examen, text="Examen")
        self._dibujar_inicio_examen()

    def _limpiar(self, marco):
        for w in marco.winfo_children():
            w.destroy()

    def _dibujar_inicio_examen(self):
        f = self._f_examen
        self._limpiar(f)
        nota = self._c.nota_examen()
        ttk.Label(f, text="Examen de ingreso", style="Titulo.TLabel").pack(anchor="w")
        if nota is not None:
            ttk.Label(f, text="Usted ya rindió el examen. Su nota:", style="Sub.TLabel").pack(anchor="w", pady=(14, 0))
            ttk.Label(f, text=f"{nota:.2f} / 1000", style="Grande.TLabel").pack(anchor="w")
            return
        ttk.Label(f, text="Simulador de la plataforma de evaluación: 80 preguntas, 120 minutos, sorteadas para cada "
                          "aspirante.\nSus respuestas se guardan al elegirlas.", style="Sub.TLabel").pack(anchor="w", pady=10)
        ttk.Button(f, text="Iniciar / continuar examen", style="Acento.TButton",
                   command=self._seguro(self._comenzar_examen)).pack(anchor="w")

    def _comenzar_examen(self):
        self._intento = self._c.iniciar_examen()
        self._actual = next((a.orden for a in self._intento.preguntas if a.respuesta is None), 1)
        self._dibujar_pregunta()
        self._reloj()

    def _dibujar_pregunta(self):
        f = self._f_examen
        self._limpiar(f)
        i = self._intento
        a = i.asignada(self._actual)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text=f"Pregunta {a.orden} de {len(i.preguntas)} · {a.pregunta.materia.value}",
                  style="Dato.TLabel").pack(side="left")
        self._lbl_tiempo = ttk.Label(top, text="", style="Dato.TLabel")
        self._lbl_tiempo.pack(side="right")
        ttk.Label(f, text=a.pregunta.enunciado, style="Pregunta.TLabel", wraplength=860, justify="left").pack(
            anchor="w", pady=14)
        self._var = tk.IntVar(value=-1 if a.respuesta is None else a.respuesta)
        for k, texto in enumerate(a.opciones_mostradas):
            ttk.Radiobutton(f, text=f"{'ABCD'[k]})  {texto}", variable=self._var, value=k,
                            command=self._seguro(lambda: self._guardar_respuesta(a.orden))).pack(anchor="w", pady=3)
        nav = ttk.Frame(f)
        nav.pack(fill="x", pady=14)
        ttk.Button(nav, text="◀ Anterior", command=lambda: self._ir(-1)).pack(side="left")
        ttk.Button(nav, text="Siguiente ▶", command=lambda: self._ir(1)).pack(side="left", padx=6)
        ttk.Button(nav, text="Terminar examen", style="Acento.TButton",
                   command=self._seguro(self._terminar)).pack(side="right")
        self._lbl_avance = ttk.Label(f, text="", style="Sub.TLabel")
        self._lbl_avance.pack(anchor="w")
        grilla = ttk.Frame(f)
        grilla.pack(anchor="w", pady=6)
        for n in i.preguntas:
            ttk.Button(grilla, text=str(n.orden), style="Hecha.TButton" if n.respuesta is not None else "Resp.TButton",
                       command=lambda o=n.orden: self._saltar(o)).grid(row=(n.orden - 1) // 20, column=(n.orden - 1) % 20)
        self._actualizar_avance()
        self._pintar_tiempo()

    def _guardar_respuesta(self, orden):
        self._intento = self._c.responder(orden, self._var.get())
        self._actualizar_avance()

    def _actualizar_avance(self):
        self._lbl_avance.configure(text=f"Respondidas: {self._intento.respondidas()} de {len(self._intento.preguntas)}")

    def _ir(self, paso):
        nuevo = self._actual + paso
        if 1 <= nuevo <= len(self._intento.preguntas):
            self._saltar(nuevo)

    def _saltar(self, orden):
        self._actual = orden
        self._dibujar_pregunta()

    def _pintar_tiempo(self):
        resto = int((self._intento.limite - self._c.ahora()).total_seconds())
        if resto <= 0:
            self._lbl_tiempo.configure(text="Tiempo agotado")
            return False
        self._lbl_tiempo.configure(text=f"Tiempo restante: {resto // 3600:02d}:{resto % 3600 // 60:02d}:{resto % 60:02d}")
        return True

    def _reloj(self):
        if not self._pintar_tiempo():
            self._terminar(automatico=True)
            return
        self._timer = self.raiz.after(1000, self._reloj)

    def _terminar(self, automatico=False):
        if not automatico:
            sin = len(self._intento.preguntas) - self._intento.respondidas()
            if not self._confirmar(f"Tiene {sin} preguntas sin responder. ¿Terminar el examen?"):
                return
        try:
            final = self._c.finalizar_examen()
        except ErrorSASFU:
            final = None
        if self._timer:
            self.raiz.after_cancel(self._timer)
            self._timer = None
        self._dibujar_inicio_examen()
        if final:
            self._info(f"Examen terminado. Su nota: {final.nota:.2f} / 1000")

    # --- resultados
    def _tab_resultados(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Resultados")
        nota = self._c.nota_examen()
        ttk.Label(f, text="Nota del examen", style="Dato.TLabel").pack(anchor="w")
        ttk.Label(f, text="Aún no registrada: la plataforma de evaluación enviará su nota." if nota is None
                  else f"{nota:.2f} / 1000", style="Grande.TLabel" if nota is not None else "Sub.TLabel").pack(
            anchor="w", pady=(0, 14))
        ttk.Label(f, text="Nota final de postulación", style="Dato.TLabel").pack(anchor="w")
        r = self._c.mi_resultado()
        cfg = self._c.como_se_calcula()
        if r is None:
            ttk.Label(f, text="Se mostrará cuando el administrador publique los resultados.", style="Sub.TLabel").pack(anchor="w")
        else:
            ttk.Label(f, text=f"{r.nota_final:.2f}", style="Grande.TLabel").pack(anchor="w")
            ttk.Label(f, text=f"Examen {r.nota_examen:.2f} × {cfg.peso_examen:g}  +  Nota de grado {r.nota_grado:.2f} × "
                              f"{cfg.peso_grado:g}  +  Puntos de acción afirmativa {r.puntos_accion_afirmativa:.2f}",
                      style="Sub.TLabel").pack(anchor="w")
        ttk.Label(f, text="\nCómo se calcula: la nota de grado (0-10) se lleva a escala 1000 y se pondera con el examen; "
                          "se suman los puntos por\nacciones afirmativas que consten en su registro. Los porcentajes los define "
                          "el administrador.", style="Sub.TLabel").pack(anchor="w", pady=10)

    # ------------------------------------------------------------------ administrador
    def _panel_admin(self, p):
        self._encabezado(p, "Administrador")
        self._libro = libro = ttk.Notebook(p)
        libro.pack(fill="both", expand=True, pady=10)
        self._tab_proceso(libro)
        self._tab_banco(libro)
        if self._c.estado_proceso()["codigo"] is not None:       # porcentajes y resultados dependen del proceso
            self._tab_puntajes(libro)
        self._tab_reportados(libro)
        if self._c.estado_proceso()["codigo"] is not None:
            self._tab_reporte(libro)

    def _mostrar_carga(self, titulo, r):
        detalle = "\n".join(r.errores[:8])
        if len(r.errores) > 8:
            detalle += f"\n… y {len(r.errores) - 8} más"
        self._info(f"{titulo}: {r.resumen()}." + (f"\n\nPrimeros errores:\n{detalle}" if detalle else ""))

    def _tab_proceso(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Proceso")
        e = self._c.estado_proceso()
        ttk.Label(f, text="Preparación del proceso (en este orden, antes de abrirlo a los aspirantes)", style="Dato.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        def cargar_registro():
            ruta = filedialog.askopenfilename(parent=self.raiz, filetypes=[("CSV", "*.csv")])
            if ruta:
                self._mostrar_carga("Registro Nacional", self._c.importar_registro(ruta))
                self._recargar()

        def cargar_notas():
            ruta = filedialog.askopenfilename(parent=self.raiz, filetypes=[("Notas", "*.csv *.json *.xlsx")])
            if ruta:
                self._mostrar_carga("Notas del examen", self._c.importar_notas(ruta))
                self._recargar()

        def simulador():
            activo = bool(e.get("simulador_activo"))
            self._c.activar_simulador(not activo)
            self._recargar()

        def habilitar():
            if self._confirmar("Los aspirantes podrán ingresar con su identificación. ¿Habilitar el proceso?"):
                self._c.habilitar_proceso()
                self._info("Proceso habilitado.")
                self._recargar()

        def cerrar():
            if self._confirmar("Se calificarán los exámenes en curso y se cerrará la evaluación. ¿Continuar?"):
                self._info(f"Evaluación cerrada. Exámenes calificados: {self._c.cerrar_evaluacion()}.")
                self._recargar()

        def publicar():
            if self._confirmar("Se calculará la nota final de todos y la configuración quedará bloqueada. ¿Publicar?"):
                self._info(f"Resultados publicados para {self._c.publicar()} aspirantes.")
                self._recargar()
        acciones = {1: ("Cargar CSV…", cargar_registro), 4: ("Activar / desactivar", simulador),
                    5: ("Habilitar", habilitar), 6: ("Cargar notas…", cargar_notas), 7: ("Publicar resultados", publicar)}
        for i, paso in enumerate(self._c.preparacion(), 1):
            marca = "—" if paso.hecho is None else ("✓" if paso.hecho else "○")
            ttk.Label(f, text=f"{marca}  {paso.numero}. {paso.titulo}").grid(row=i, column=0, sticky="w", pady=3)
            ttk.Label(f, text=paso.detalle, style="Sub.TLabel", wraplength=330).grid(row=i, column=1, sticky="w", padx=14)
            if paso.numero == 7:
                caja = ttk.Frame(f)
                caja.grid(row=i, column=2, sticky="w", padx=4)
                ttk.Button(caja, text="Cerrar evaluación", command=self._seguro(cerrar)).pack(side="left")
                ttk.Button(caja, text="Publicar resultados", style="Acento.TButton", command=self._seguro(publicar)).pack(
                    side="left", padx=(6, 0))
            elif paso.numero in acciones and not (paso.numero == 4 and e["codigo"] is None) \
                    and not (paso.numero in (5, 6) and e["codigo"] is None):
                texto, cmd = acciones[paso.numero]
                ttk.Button(f, text=texto, command=self._seguro(cmd)).grid(row=i, column=2, padx=4, sticky="w")
        ttk.Separator(f).grid(row=9, column=0, columnspan=4, sticky="ew", pady=14)
        ttk.Label(f, text="Cronograma (AAAA-MM-DD)", style="Dato.TLabel").grid(row=10, column=0, columnspan=2, sticky="w")
        hoy = self._c.hoy() if hasattr(self._c, "hoy") else date.today()
        ini = e.get("inscripcion", (hoy, hoy))
        ev = e.get("evaluacion", (hoy, hoy))
        campos = []
        for n, (t, v) in enumerate((("Código del proceso (ej. 2026-2):", e["codigo"] or ""),
                                    ("Inicio de inscripción:", ini[0]), ("Fin de inscripción:", ini[1]),
                                    ("Inicio de evaluación:", ev[0]), ("Fin de evaluación:", ev[1])), 11):
            c = self._campo(f, t, n, ancho=14)
            c.insert(0, v if isinstance(v, str) else v.isoformat())
            campos.append(c)
        if e["codigo"] is not None:
            campos[0].state(["disabled"])

        def guardar():
            codigo = (e["codigo"] or campos[0].get()).strip()
            if not codigo:
                raise ValueError("Escriba el código del proceso, por ejemplo 2026-2.")
            fechas = [date.fromisoformat(c.get().strip()) for c in campos[1:]]
            self._c.guardar_cronograma(codigo, *fechas)
            self._info("Cronograma guardado.")
            self._recargar()
        ttk.Button(f, text="Guardar cronograma", command=self._seguro(guardar)).grid(row=16, column=1, sticky="w", pady=8)
        ttk.Label(f, text=f"Fase actual: {e['fase']}", style="Sub.TLabel").grid(row=17, column=0, columnspan=3, sticky="w")

    def _tab_banco(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Banco de preguntas")
        ttk.Label(f, text="Solo se usa si activa el simulador de examen (paso 4). Las notas reales se cargan desde archivo.",
                  style="Sub.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Label(f, text="Preguntas por materia", style="Dato.TLabel").pack(anchor="w")
        tabla = ttk.Treeview(f, columns=("m", "n"), show="headings", height=9)
        tabla.heading("m", text="Materia")
        tabla.heading("n", text="Preguntas")
        tabla.column("n", width=100, anchor="e")
        tabla.pack(anchor="w", pady=8)
        for m, n in self._c.resumen_banco().items():
            tabla.insert("", "end", values=(m.value, n))

        def importar():
            ruta = filedialog.askopenfilename(parent=self.raiz, filetypes=[("CSV", "*.csv")])
            if ruta:
                r = self._c.importar_banco(ruta)
                self._info(f"{r.agregadas} agregadas, {r.repetidas} repetidas, {len(r.errores)} con error.")
                self._recargar()
        ttk.Button(f, text="Importar CSV…", command=self._seguro(importar)).pack(anchor="w")
        ttk.Label(f, text="Columnas: materia, enunciado, opcion_a, opcion_b, opcion_c, opcion_d, correcta (A-D)",
                  style="Sub.TLabel").pack(anchor="w", pady=6)

    def _tab_reportados(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Datos reportados")
        ttk.Label(f, text="Avisos de aspirantes sobre datos del registro que no pueden editar", style="Dato.TLabel").pack(anchor="w")
        t = ttk.Treeview(f, columns=("i", "c", "d", "f"), show="headings", height=12)
        for col, txt, ancho in (("i", "Identificación", 120), ("c", "Campo", 140), ("d", "Detalle", 420), ("f", "Fecha", 130)):
            t.heading(col, text=txt)
            t.column(col, width=ancho)
        t.pack(fill="both", expand=True, pady=6)
        for r in self._c.reportes_pendientes():
            t.insert("", "end", iid=str(r.id), values=(r.identificacion, r.campo, r.detalle, f"{r.fecha:%Y-%m-%d %H:%M}"))

        def atender():
            sel = t.selection()
            if not sel:
                raise ValueError("Seleccione un aviso de la lista.")
            self._c.atender_reporte(int(sel[0]))
            self._recargar()
        ttk.Button(f, text="Marcar como atendido", command=self._seguro(atender)).pack(anchor="w")
        if not t.get_children():
            ttk.Label(f, text="No hay avisos pendientes.", style="Sub.TLabel").pack(anchor="w", pady=6)

    def _tab_puntajes(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Porcentajes y puntos")
        cfg = self._c.como_se_calcula()
        izq = ttk.Frame(f)
        izq.pack(side="left", anchor="n")
        ttk.Label(izq, text="Ponderación (el grado se calcula como 100% − examen)", style="Dato.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w")
        pe = self._campo(izq, "Peso del examen (0-1):", 1, ancho=10)
        pe.insert(0, f"{cfg.peso_examen:g}")
        tope = self._campo(izq, "Tope bloque vulnerabilidad:", 2, ancho=10)
        tope.insert(0, f"{cfg.tope_vulnerabilidad:g}")
        ttk.Label(izq, text="Puntos por condición", style="Dato.TLabel").grid(row=3, column=0, columnspan=4, sticky="w", pady=(10, 0))
        cajas = {}
        for n, c in enumerate(AccionAfirmativa):
            fila, col = 4 + n // 2, (n % 2) * 2
            ttk.Label(izq, text=c.etiqueta + ":").grid(row=fila, column=col, sticky="e", padx=6, pady=3)
            cajas[c] = ttk.Entry(izq, width=6)
            cajas[c].grid(row=fila, column=col + 1, sticky="w", padx=(0, 14))
            cajas[c].insert(0, f"{cfg.puntos[c]:g}")

        def guardar():
            peso = float(pe.get())
            self._c.editar_configuracion(peso_examen=peso, peso_grado=round(1 - peso, 6),
                                         tope_vulnerabilidad=float(tope.get()),
                                         puntos={c: float(e.get()) for c, e in cajas.items()})
            self._info("Configuración guardada y registrada en la auditoría.")
            self._recargar()
        boton = ttk.Button(izq, text="Guardar cambios", style="Acento.TButton", command=self._seguro(guardar))
        boton.grid(row=20, column=3, sticky="e", pady=10)
        if self._c.estado_proceso()["resultados_publicados"]:
            for e in (pe, tope, *cajas.values()):
                e.state(["disabled"])
            boton.state(["disabled"])
            ttk.Label(izq, text="🔒 Resultados publicados: la configuración está bloqueada.", style="Dato.TLabel").grid(
                row=21, column=0, columnspan=4, sticky="w", pady=6)
        a = ttk.Frame(libro, padding=20)
        libro.add(a, text="Auditoría")
        ttk.Label(a, text="Cada cambio de porcentajes o puntos queda registrado", style="Dato.TLabel").pack(anchor="w")
        t = ttk.Treeview(a, columns=("f", "u", "c", "a", "n"), show="headings", height=14)
        for col, txt, ancho in (("f", "Fecha", 150), ("u", "Usuario", 100), ("c", "Campo", 260), ("a", "Antes", 90), ("n", "Después", 90)):
            t.heading(col, text=txt)
            t.column(col, width=ancho)
        t.pack(fill="both", expand=True, pady=6)
        for x in self._c.auditoria():
            t.insert("", "end", values=(f"{x.fecha:%Y-%m-%d %H:%M}", x.usuario, x.campo, x.anterior, x.nuevo))

    def _tab_reporte(self, libro):
        f = ttk.Frame(libro, padding=20)
        libro.add(f, text="Resultados")
        t = ttk.Treeview(f, columns=("i", "e", "g", "p", "n"), show="headings", height=16)
        for col, txt in (("i", "Identificación"), ("e", "Examen"), ("g", "Nota grado (x100)"), ("p", "Puntos afirmativa"), ("n", "NOTA FINAL")):
            t.heading(col, text=txt)
            t.column(col, width=150, anchor="center")
        t.pack(fill="both", expand=True)
        for r in self._c.reporte():
            t.insert("", "end", values=(r.identificacion, f"{r.nota_examen:.2f}", f"{r.nota_grado:.2f}",
                                        f"{r.puntos_accion_afirmativa:.2f}", f"{r.nota_final:.2f}"))
        if not t.get_children():
            ttk.Label(f, text="Aún no hay resultados publicados.", style="Sub.TLabel").pack(anchor="w", pady=8)