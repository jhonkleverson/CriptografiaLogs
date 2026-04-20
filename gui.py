# =============================================================================
# gui.py — Sistema de Notas POJAREZ  v2
# CAMBIOS v2:
#   - Login usa email como usuario
#   - Botón "Actualizar contraseña" en todos los paneles
#   - Tab "Administradores" (CRUD) en PanelAdmin
#   - Formulario Materia incluye 4 fechas opcionales
#   - Formulario Nota muestra fechas de la materia seleccionada (solo lectura)
#   - Lógica del 2T: promedio < 51 habilita campo nota_2t; una vez ingresado
#     los parciales se bloquean y solo se puede editar nota_2t
#   - Docentes requieren campo documento
# =============================================================================

import tkinter as tk
from tkinter import ttk, messagebox

import auth
import db
import log_chain


# ---------------------------------------------------------------------------
# Paleta de colores
# ---------------------------------------------------------------------------
COLOR_BG        = "#F0F4F8"
COLOR_HEADER    = "#1A3C6E"
COLOR_ACCENT    = "#2E7D32"
COLOR_DANGER    = "#C62828"
COLOR_WARN      = "#E65100"
COLOR_TEXT_LIGHT= "#FFFFFF"
COLOR_ROW_A     = "#FFFFFF"
COLOR_ROW_B     = "#E8EEF4"
FONT_TITLE      = ("Segoe UI", 14, "bold")
FONT_SUBTITLE   = ("Segoe UI", 11, "bold")
FONT_NORMAL     = ("Segoe UI", 10)
FONT_SMALL      = ("Segoe UI", 9)


# ===========================================================================
# Ventana de Login
# ===========================================================================

class VentanaLogin(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Notas POJAREZ — Iniciar Sesión")
        self.resizable(False, False)
        self.configure(bg=COLOR_BG)
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"420x360+{(sw-420)//2}+{(sh-360)//2}")
        self._construir()

    def _construir(self):
        frm_top = tk.Frame(self, bg=COLOR_HEADER, height=90)
        frm_top.pack(fill="x")
        tk.Label(frm_top, text="🎓 POJAREZ", font=("Segoe UI", 18, "bold"),
                 bg=COLOR_HEADER, fg=COLOR_TEXT_LIGHT).pack(pady=(12,2))
        tk.Label(frm_top, text="Sistema de Gestión de Notas",
                 font=FONT_SMALL, bg=COLOR_HEADER, fg="#B0C4DE").pack()

        frm = tk.Frame(self, bg=COLOR_BG, padx=40, pady=20)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Correo electrónico", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        self.ent_user = tk.Entry(frm, font=FONT_NORMAL)
        self.ent_user.pack(fill="x", pady=(2,12))

        tk.Label(frm, text="Contraseña", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        self.ent_pass = tk.Entry(frm, font=FONT_NORMAL, show="•")
        self.ent_pass.pack(fill="x", pady=(2,20))
        self.ent_pass.bind("<Return>", lambda e: self._ingresar())

        tk.Button(frm, text="Ingresar", font=FONT_SUBTITLE,
                  bg=COLOR_HEADER, fg=COLOR_TEXT_LIGHT,
                  activebackground="#254F8A", relief="flat",
                  padx=10, pady=6, cursor="hand2",
                  command=self._ingresar).pack(fill="x")

        self.lbl_error = tk.Label(frm, text="", fg=COLOR_DANGER,
                                  bg=COLOR_BG, font=FONT_SMALL)
        self.lbl_error.pack(pady=(8,0))
        self.ent_user.focus()

    def _ingresar(self):
        username = self.ent_user.get().strip()
        password = self.ent_pass.get().strip()
        if not username or not password:
            self.lbl_error.config(text="⚠ Complete usuario y contraseña.")
            return
        usuario = auth.login(username, password)
        if usuario is None:
            self.lbl_error.config(text="✗ Usuario o contraseña incorrectos.")
            self.ent_pass.delete(0, "end")
            return
        self.destroy()
        if usuario.rol == "administrador":
            PanelAdmin().mainloop()
        elif usuario.rol == "docente":
            PanelDocente().mainloop()
        else:
            PanelEstudiante().mainloop()


# ===========================================================================
# Utilidades compartidas
# ===========================================================================

def _crear_treeview(parent, columnas, anchos):
    frame = tk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=6, pady=4)
    vsb = ttk.Scrollbar(frame, orient="vertical")
    hsb = ttk.Scrollbar(frame, orient="horizontal")
    ids   = [c[0] for c in columnas]
    tree  = ttk.Treeview(frame, columns=ids, show="headings",
                          yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    vsb.config(command=tree.yview)
    hsb.config(command=tree.xview)
    for (cid, head), ancho in zip(columnas, anchos):
        tree.heading(cid, text=head)
        tree.column(cid, width=ancho, minwidth=40, anchor="center")
    vsb.pack(side="right",  fill="y")
    hsb.pack(side="bottom", fill="x")
    tree.pack(fill="both", expand=True)
    tree.tag_configure("par",   background=COLOR_ROW_A)
    tree.tag_configure("impar", background=COLOR_ROW_B)
    return tree


def _poblar_tree(tree, filas):
    tree.delete(*tree.get_children())
    for i, fila in enumerate(filas):
        tag = "par" if i % 2 == 0 else "impar"
        tree.insert("", "end", values=fila, tags=(tag,))


def _frame_busqueda(parent, callback):
    frm = tk.Frame(parent, bg=COLOR_BG)
    frm.pack(fill="x", padx=6, pady=(6,0))
    tk.Label(frm, text="🔍 Buscar:", font=FONT_NORMAL, bg=COLOR_BG).pack(side="left")
    ent = tk.Entry(frm, font=FONT_NORMAL, width=30)
    ent.pack(side="left", padx=6)
    ent.bind("<KeyRelease>", lambda e: callback(ent.get()))
    return ent


def _barra_botones(parent, botones):
    frm = tk.Frame(parent, bg=COLOR_BG, pady=4)
    frm.pack(fill="x", padx=6)
    for texto, cmd, color in botones:
        tk.Button(frm, text=texto, command=cmd,
                  bg=color, fg=COLOR_TEXT_LIGHT, font=FONT_SMALL,
                  relief="flat", padx=8, pady=4, cursor="hand2"
                  ).pack(side="left", padx=3)
    return frm


def _titulo_seccion(parent, texto):
    frm = tk.Frame(parent, bg=COLOR_HEADER, height=30)
    frm.pack(fill="x")
    tk.Label(frm, text=texto, font=FONT_SUBTITLE,
             bg=COLOR_HEADER, fg=COLOR_TEXT_LIGHT, padx=10).pack(side="left", pady=4)


def _validar_nota(valor):
    try:
        f = float(valor)
    except ValueError:
        raise ValueError(f"'{valor}' no es un número válido.")
    if not (0 <= f <= 100):
        raise ValueError(f"La nota {f} está fuera del rango 0-100.")
    return f


def _entry_label(parent, label, show=None):
    """Crea Label + Entry y retorna el Entry."""
    tk.Label(parent, text=label, font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
    kw = {"font": FONT_NORMAL}
    if show:
        kw["show"] = show
    ent = tk.Entry(parent, **kw)
    ent.pack(fill="x", pady=(0,8))
    return ent


# ===========================================================================
# Diálogo: Cambio de contraseña (todos los roles)
# ===========================================================================

class DialogoCambioPassword(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Actualizar contraseña")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.geometry("380x320")
        self._construir()

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=24, pady=16)
        frm.pack(fill="both", expand=True)

        # Advertencia de seguridad
        tk.Label(frm, text="🔒 Por razones de seguridad, se recomienda cambiar\n"
                            "su contraseña predeterminada (número de documento).",
                 font=FONT_SMALL, bg="#FFF8E1", fg="#5D4037",
                 relief="groove", padx=8, pady=6, wraplength=310,
                 justify="left").pack(fill="x", pady=(0,12))

        self.ent_actual   = _entry_label(frm, "Contraseña actual *",   show="•")
        self.ent_nueva    = _entry_label(frm, "Nueva contraseña *",     show="•")
        self.ent_confirmar= _entry_label(frm, "Confirmar contraseña *", show="•")

        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

    def _guardar(self):
        actual    = self.ent_actual.get()
        nueva     = self.ent_nueva.get()
        confirmar = self.ent_confirmar.get()

        if not actual or not nueva or not confirmar:
            messagebox.showwarning("Campos requeridos",
                "Complete todos los campos.", parent=self)
            return
        if not auth.verificar_password_actual(actual):
            messagebox.showerror("Error",
                "La contraseña actual es incorrecta.", parent=self)
            return
        if nueva != confirmar:
            messagebox.showerror("Error",
                "La nueva contraseña y la confirmación no coinciden.", parent=self)
            return
        if len(nueva) < 4:
            messagebox.showwarning("Contraseña débil",
                "La contraseña debe tener al menos 4 caracteres.", parent=self)
            return

        usuario_id = auth.obtener_usuario_id()
        db.actualizar_password(usuario_id, nueva)
        messagebox.showinfo("Éxito", "✅ Contraseña actualizada correctamente.")
        self.destroy()


# ===========================================================================
# Diálogo: Administrador
# ===========================================================================

class DialogoAdministrador(tk.Toplevel):
    def __init__(self, parent, adm=None):
        super().__init__(parent)
        self.title("Administrador")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.resultado = None
        self._adm = adm
        self._construir()
        self.geometry("380x300")

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)
        self._ent = {}
        for label, key in [("Nombre *","nombre"),("Apellido *","apellido"),
                            ("Email *","email"),("Documento *","documento")]:
            self._ent[key] = _entry_label(frm, label)
        if self._adm:
            self._ent["nombre"].insert(0,    self._adm.nombre)
            self._ent["apellido"].insert(0,  self._adm.apellido)
            self._ent["email"].insert(0,     self._adm.email)
            self._ent["documento"].insert(0, self._adm.documento)

        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

    def _guardar(self):
        datos = {k: v.get().strip() for k, v in self._ent.items()}
        if not all(datos.values()):
            messagebox.showwarning("Campos requeridos",
                "Todos los campos son obligatorios.", parent=self)
            return
        self.resultado = datos
        self.destroy()


# ===========================================================================
# Diálogo: Estudiante
# ===========================================================================

class DialogoEstudiante(tk.Toplevel):
    def __init__(self, parent, estudiante=None):
        super().__init__(parent)
        self.title("Estudiante")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.resultado = None
        self._est = estudiante
        self._construir()
        self.geometry("380x300")

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)
        self._ent = {}
        for label, key in [("Nombre *","nombre"),("Apellido *","apellido"),
                            ("Documento *","documento"),("Email *","email")]:
            self._ent[key] = _entry_label(frm, label)
        if self._est:
            self._ent["nombre"].insert(0,    self._est.nombre)
            self._ent["apellido"].insert(0,  self._est.apellido)
            self._ent["documento"].insert(0, self._est.documento)
            self._ent["email"].insert(0,     self._est.email)

        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

    def _guardar(self):
        datos = {k: v.get().strip() for k, v in self._ent.items()}
        if not all(datos.values()):
            messagebox.showwarning("Campos requeridos",
                "Todos los campos son obligatorios.", parent=self)
            return
        self.resultado = datos
        self.destroy()


# ===========================================================================
# Diálogo: Docente (ahora incluye documento)
# ===========================================================================

class DialogoDocente(tk.Toplevel):
    def __init__(self, parent, docente=None):
        super().__init__(parent)
        self.title("Docente")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.resultado = None
        self._doc = docente
        self._construir()
        self.geometry("380x300")

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)
        self._ent = {}
        for label, key in [("Nombre *","nombre"),("Apellido *","apellido"),
                            ("Email *","email"),("Documento *","documento")]:
            self._ent[key] = _entry_label(frm, label)
        if self._doc:
            self._ent["nombre"].insert(0,    self._doc.nombre)
            self._ent["apellido"].insert(0,  self._doc.apellido)
            self._ent["email"].insert(0,     self._doc.email)
            self._ent["documento"].insert(0, self._doc.documento)

        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

    def _guardar(self):
        datos = {k: v.get().strip() for k, v in self._ent.items()}
        if not all(datos.values()):
            messagebox.showwarning("Campos requeridos",
                "Todos los campos son obligatorios.", parent=self)
            return
        self.resultado = datos
        self.destroy()


# ===========================================================================
# Diálogo: Materia (con fechas opcionales)
# ===========================================================================

class DialogoMateria(tk.Toplevel):
    def __init__(self, parent, materia=None):
        super().__init__(parent)
        self.title("Materia")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.resultado = None
        self._mat = materia
        self._construir()
        self.geometry("420x420")

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)

        self._ent = {}
        for label, key in [("Nombre *","nombre"),("Código *","codigo"),
                            ("Descripción","descripcion")]:
            self._ent[key] = _entry_label(frm, label)

        # Fechas opcionales (YYYY-MM-DD)
        tk.Label(frm, text="Fechas de evaluación (YYYY-MM-DD, opcionales)",
                 font=("Segoe UI", 9, "italic"), bg=COLOR_BG, fg="#546E7A"
                 ).pack(anchor="w", pady=(4,0))

        frm_fechas = tk.Frame(frm, bg=COLOR_BG)
        frm_fechas.pack(fill="x")
        self._ent_fechas = {}
        for label, key in [("Parcial 1","fecha_parcial1"),("Parcial 2","fecha_parcial2"),
                            ("Parcial 3","fecha_parcial3"),("2do Turno","fecha_2t")]:
            col = tk.Frame(frm_fechas, bg=COLOR_BG)
            col.pack(side="left", expand=True, fill="x", padx=2)
            tk.Label(col, text=label, font=FONT_SMALL, bg=COLOR_BG).pack()
            ent = tk.Entry(col, font=FONT_SMALL, width=11, justify="center")
            ent.pack()
            self._ent_fechas[key] = ent

        if self._mat:
            self._ent["nombre"].insert(0,      self._mat.nombre)
            self._ent["codigo"].insert(0,      self._mat.codigo)
            self._ent["descripcion"].insert(0, self._mat.descripcion)
            for key in ["fecha_parcial1","fecha_parcial2","fecha_parcial3","fecha_2t"]:
                val = getattr(self._mat, key, None)
                if val:
                    self._ent_fechas[key].insert(0, val)

        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

    def _guardar(self):
        datos = {k: v.get().strip() for k, v in self._ent.items()}
        if not datos["nombre"] or not datos["codigo"]:
            messagebox.showwarning("Campos requeridos",
                "Nombre y Código son obligatorios.", parent=self)
            return
        for key, ent in self._ent_fechas.items():
            val = ent.get().strip()
            datos[key] = val if val else None
        self.resultado = datos
        self.destroy()


# ===========================================================================
# Diálogo: Nota (con fechas de la materia y lógica 2T)
# ===========================================================================

class DialogoNota(tk.Toplevel):
    """
    Formulario de nota con regla del 2T:
    - Al seleccionar materia → muestra sus fechas de parciales (solo lectura).
    - Si promedio < 51, se habilita campo nota_2t.
    - Si nota_2t tiene valor, los parciales se bloquean.
    """
    def __init__(self, parent, estudiantes, materias,
                 nota_dict=None, solo_materias_ids=None):
        super().__init__(parent)
        self.title("Nota")
        self.resizable(False, False)
        self.grab_set()
        self.configure(bg=COLOR_BG)
        self.resultado = None
        self._estudiantes = estudiantes
        self._materias = [m for m in materias
                          if solo_materias_ids is None or m.id in solo_materias_ids]
        self._nota = nota_dict
        self._construir()
        self.geometry("460x520")

    def _construir(self):
        frm = tk.Frame(self, bg=COLOR_BG, padx=20, pady=12)
        frm.pack(fill="both", expand=True)

        # Estudiante
        tk.Label(frm, text="Estudiante *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        self._cb_est = ttk.Combobox(frm, state="readonly", font=FONT_NORMAL)
        self._cb_est["values"] = [f"{e.id} | {e.nombre} {e.apellido}" for e in self._estudiantes]
        self._cb_est.pack(fill="x", pady=(0,8))

        # Materia
        tk.Label(frm, text="Materia *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        self._cb_mat = ttk.Combobox(frm, state="readonly", font=FONT_NORMAL)
        self._cb_mat["values"] = [f"{m.id} | {m.nombre} ({m.codigo})" for m in self._materias]
        self._cb_mat.pack(fill="x", pady=(0,4))
        self._cb_mat.bind("<<ComboboxSelected>>", self._on_materia_change)

        # Fechas de la materia (solo lectura)
        frm_fechas = tk.Frame(frm, bg="#EEF2F7", relief="groove", bd=1)
        frm_fechas.pack(fill="x", pady=(0,8))
        tk.Label(frm_fechas, text="Fechas de evaluación:",
                 font=FONT_SMALL, bg="#EEF2F7", fg="#37474F").grid(
                 row=0, column=0, columnspan=4, sticky="w", padx=6, pady=(4,0))
        self._lbl_fechas = {}
        for i, (key, label) in enumerate([
            ("fecha_parcial1","Parcial 1"), ("fecha_parcial2","Parcial 2"),
            ("fecha_parcial3","Parcial 3"), ("fecha_2t","2do Turno")
        ]):
            tk.Label(frm_fechas, text=f"{label}:", font=FONT_SMALL,
                     bg="#EEF2F7", fg="#546E7A").grid(row=1, column=i*2, sticky="w", padx=(6,0))
            lbl = tk.Label(frm_fechas, text="—", font=FONT_SMALL,
                           bg="#EEF2F7", fg="#1A3C6E", width=11)
            lbl.grid(row=1, column=i*2+1, sticky="w", padx=(0,6), pady=(0,4))
            self._lbl_fechas[key] = lbl

        # Parciales
        frm_parc = tk.Frame(frm, bg=COLOR_BG)
        frm_parc.pack(fill="x", pady=(0,6))
        self._ent_p = []
        for i, label in enumerate(["Parcial 1 *","Parcial 2 *","Parcial 3 *"]):
            col = tk.Frame(frm_parc, bg=COLOR_BG)
            col.pack(side="left", expand=True, fill="x", padx=3)
            tk.Label(col, text=label, font=FONT_NORMAL, bg=COLOR_BG).pack()
            ent = tk.Entry(col, font=FONT_NORMAL, width=8, justify="center")
            ent.pack()
            ent.bind("<FocusOut>", self._on_parcial_change)
            self._ent_p.append(ent)

        # Promedio calculado
        frm_prom = tk.Frame(frm, bg=COLOR_BG)
        frm_prom.pack(fill="x", pady=(2,0))
        tk.Label(frm_prom, text="Promedio:", font=FONT_NORMAL, bg=COLOR_BG).pack(side="left")
        self._lbl_promedio = tk.Label(frm_prom, text="—",
                                      font=("Segoe UI", 10, "bold"), bg=COLOR_BG)
        self._lbl_promedio.pack(side="left", padx=6)
        self._lbl_estado = tk.Label(frm_prom, text="", font=FONT_SMALL, bg=COLOR_BG)
        self._lbl_estado.pack(side="left")

        # Nota 2T
        frm_2t = tk.Frame(frm, bg="#FFF8E1", relief="groove", bd=1)
        frm_2t.pack(fill="x", pady=6)
        tk.Label(frm_2t, text="2do Turno (recuperación):",
                 font=FONT_SMALL, bg="#FFF8E1", fg="#E65100").pack(side="left", padx=8, pady=4)
        self._ent_2t = tk.Entry(frm_2t, font=FONT_NORMAL, width=8,
                                 justify="center", state="disabled")
        self._ent_2t.pack(side="left", padx=4)
        self._lbl_2t_estado = tk.Label(frm_2t, text="", font=FONT_SMALL,
                                        bg="#FFF8E1", fg="#E65100")
        self._lbl_2t_estado.pack(side="left", padx=4)

        # Observación
        tk.Label(frm, text="Observación", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        self._ent_obs = tk.Entry(frm, font=FONT_NORMAL)
        self._ent_obs.pack(fill="x", pady=(0,8))

        # Botones
        frm_btn = tk.Frame(self, bg=COLOR_BG)
        frm_btn.pack(pady=8)
        tk.Button(frm_btn, text="Guardar", command=self._guardar,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left", padx=6)
        tk.Button(frm_btn, text="Cancelar", command=self.destroy,
                  bg="#757575", fg="white", font=FONT_NORMAL,
                  relief="flat", padx=12, pady=4).pack(side="left")

        # Pre-llenar si es edición
        if self._nota:
            for i, e in enumerate(self._estudiantes):
                if e.id == self._nota["estudiante_id"]:
                    self._cb_est.current(i); break
            self._cb_est.config(state="disabled")

            for i, m in enumerate(self._materias):
                if m.id == self._nota["materia_id"]:
                    self._cb_mat.current(i); break
            self._cb_mat.config(state="disabled")
            self._on_materia_change()

            nota_2t = self._nota.get("nota_2t")
            if nota_2t is not None:
                # Tiene 2T: bloquear parciales, habilitar solo 2T
                for ent in self._ent_p:
                    ent.config(state="disabled")
                self._ent_2t.config(state="normal")
                self._ent_2t.insert(0, str(nota_2t))
                self._lbl_2t_estado.config(text="(editable)")
            else:
                for j, val in enumerate([self._nota["parcial1"],
                                          self._nota["parcial2"],
                                          self._nota["parcial3"]]):
                    self._ent_p[j].insert(0, str(val))
                self._on_parcial_change()

            self._ent_obs.insert(0, self._nota.get("observacion",""))

    def _on_materia_change(self, event=None):
        """Actualiza las etiquetas de fechas al seleccionar una materia."""
        sel = self._cb_mat.get()
        if not sel:
            return
        mat_id = int(sel.split("|")[0].strip())
        mat = next((m for m in self._materias if m.id == mat_id), None)
        if mat:
            for key in ["fecha_parcial1","fecha_parcial2","fecha_parcial3","fecha_2t"]:
                val = getattr(mat, key, None)
                self._lbl_fechas[key].config(text=val if val else "—")

    def _on_parcial_change(self, event=None):
        """Calcula el promedio y habilita/deshabilita el campo 2T según corresponda."""
        try:
            vals = [float(e.get()) for e in self._ent_p if e.get().strip()]
            if len(vals) == 3:
                prom = sum(vals) / 3
                self._lbl_promedio.config(text=f"{prom:.2f}")
                if prom < 51:
                    self._lbl_estado.config(text="⚠ REPROBADO → habilita 2T",
                                             fg=COLOR_DANGER)
                    if self._ent_2t["state"] == "disabled":
                        self._ent_2t.config(state="normal")
                    self._lbl_2t_estado.config(text="(ingrese nota 2T)")
                else:
                    self._lbl_estado.config(text="✓ APROBADO", fg=COLOR_ACCENT)
                    self._ent_2t.config(state="disabled")
                    self._ent_2t.delete(0, "end")
                    self._lbl_2t_estado.config(text="")
        except ValueError:
            self._lbl_promedio.config(text="—")

    def _guardar(self):
        if not self._cb_est.get() or not self._cb_mat.get():
            messagebox.showwarning("Requerido",
                "Seleccione estudiante y materia.", parent=self)
            return

        est_id = int(self._cb_est.get().split("|")[0].strip())
        mat_id = int(self._cb_mat.get().split("|")[0].strip())

        nota_2t_val = None
        tiene_2t = (self._ent_2t["state"] != "disabled" and self._ent_2t.get().strip())

        if tiene_2t:
            # Si tiene 2T, validar solo ese campo; los parciales pueden ser anteriores
            try:
                nota_2t_val = _validar_nota(self._ent_2t.get())
            except ValueError as exc:
                messagebox.showerror("Nota inválida", str(exc), parent=self)
                return
            # Leer parciales originales si están deshabilitados
            try:
                parciales = [_validar_nota(e.get()) for e in self._ent_p]
            except ValueError:
                parciales = [0.0, 0.0, 0.0]  # fallback si están vacíos/deshabilitados
        else:
            try:
                parciales = [_validar_nota(e.get()) for e in self._ent_p]
            except ValueError as exc:
                messagebox.showerror("Nota inválida", str(exc), parent=self)
                return

        self.resultado = {
            "estudiante_id": est_id,
            "materia_id":    mat_id,
            "parcial1":      parciales[0],
            "parcial2":      parciales[1],
            "parcial3":      parciales[2],
            "nota_2t":       nota_2t_val,
            "observacion":   self._ent_obs.get().strip(),
        }
        self.destroy()


# ===========================================================================
# Encabezado compartido con botón "Actualizar contraseña"
# ===========================================================================

def _crear_encabezado(ventana, titulo, cerrar_sesion_cmd):
    """Crea la barra superior con título, usuario y botones."""
    frm_top = tk.Frame(ventana, bg=COLOR_HEADER)
    frm_top.pack(fill="x")
    tk.Label(frm_top, text=titulo, font=FONT_TITLE,
             bg=COLOR_HEADER, fg=COLOR_TEXT_LIGHT, padx=14
             ).pack(side="left", pady=8)

    tk.Button(frm_top, text="Cerrar Sesión", command=cerrar_sesion_cmd,
              bg=COLOR_DANGER, fg=COLOR_TEXT_LIGHT,
              font=FONT_SMALL, relief="flat", padx=8, pady=4
              ).pack(side="right", padx=8, pady=8)

    tk.Button(frm_top, text="🔒 Actualizar contraseña",
              command=lambda: DialogoCambioPassword(ventana),
              bg=COLOR_WARN, fg=COLOR_TEXT_LIGHT,
              font=FONT_SMALL, relief="flat", padx=8, pady=4
              ).pack(side="right", padx=4, pady=8)

    usuario = auth.usuario_activo()
    tk.Label(frm_top, text=f"👤 {usuario.username}",
             font=FONT_SMALL, bg=COLOR_HEADER, fg="#B0C4DE"
             ).pack(side="right", padx=6)


# ===========================================================================
# Panel del Administrador
# ===========================================================================

class PanelAdmin(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Notas POJAREZ — Administrador")
        self.state("zoomed")
        self.configure(bg=COLOR_BG)
        self._construir()

    def _construir(self):
        _crear_encabezado(self, "🎓 POJAREZ — Panel de Administración",
                          self._cerrar_sesion)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)

        tabs = [
            ("_tab_administradores", "  Administradores  "),
            ("_tab_estudiantes",     "  Estudiantes  "),
            ("_tab_docentes",        "  Docentes  "),
            ("_tab_materias",        "  Materias  "),
            ("_tab_asignaciones",    "  Asignaciones  "),
            ("_tab_inscripciones",   "  Inscripciones  "),
            ("_tab_notas",           "  Notas  "),
            ("_tab_logs",            "  Logs & Verificación  "),
        ]
        for attr, label in tabs:
            frm = tk.Frame(nb, bg=COLOR_BG)
            setattr(self, attr, frm)
            nb.add(frm, text=label)

        self._construir_tab_administradores()
        self._construir_tab_estudiantes()
        self._construir_tab_docentes()
        self._construir_tab_materias()
        self._construir_tab_asignaciones()
        self._construir_tab_inscripciones()
        self._construir_tab_notas()
        self._construir_tab_logs()

    def _cerrar_sesion(self):
        auth.logout()
        self.destroy()
        VentanaLogin().mainloop()

    # -----------------------------------------------------------------------
    # Tab: Administradores
    # -----------------------------------------------------------------------

    def _construir_tab_administradores(self):
        tab = self._tab_administradores
        _titulo_seccion(tab, "🛡 Gestión de Administradores")
        _barra_botones(tab, [
            ("➕ Nuevo",    self._nuevo_admin,    COLOR_ACCENT),
            ("✏ Editar",   self._editar_admin,   COLOR_HEADER),
            ("🗑 Eliminar", self._eliminar_admin, COLOR_DANGER),
            ("🔄 Actualizar", self._cargar_admins, "#546E7A"),
        ])
        cols = [("id","ID"),("nombre","Nombre"),("apellido","Apellido"),
                ("email","Email"),("documento","Documento")]
        self._tree_adm = _crear_treeview(tab, cols, [50,140,140,220,120])
        self._cargar_admins()

    def _cargar_admins(self):
        data  = db.listar_administradores()
        filas = [(a.id, a.nombre, a.apellido, a.email, a.documento) for a in data]
        _poblar_tree(self._tree_adm, filas)

    def _nuevo_admin(self):
        dlg = DialogoAdministrador(self)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            adm_id = db.crear_administrador(d["nombre"], d["apellido"],
                                             d["email"], d["documento"])
            db.crear_usuario(d["email"], d["documento"], "administrador", adm_id)
            messagebox.showinfo("Éxito",
                f"Administrador creado.\n"
                f"Usuario: {d['email']}\n"
                f"Contraseña inicial: {d['documento']}")
            self._cargar_admins()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_admin(self):
        sel = self._tree_adm.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un administrador.")
            return
        adm_id = int(self._tree_adm.item(sel[0])["values"][0])
        adm    = db.obtener_administrador(adm_id)
        dlg    = DialogoAdministrador(self, adm)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            db.actualizar_administrador(adm_id, d["nombre"], d["apellido"],
                                         d["email"], d["documento"])
            messagebox.showinfo("Éxito", "Administrador actualizado.")
            self._cargar_admins()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _eliminar_admin(self):
        sel = self._tree_adm.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un administrador.")
            return
        adm_id = int(self._tree_adm.item(sel[0])["values"][0])
        if not messagebox.askyesno("Confirmar", "¿Eliminar este administrador?"):
            return
        if not db.eliminar_administrador(adm_id):
            messagebox.showerror("No permitido",
                "No se puede eliminar el último administrador del sistema.")
            return
        db.eliminar_usuario_por_persona(adm_id, "administrador")
        messagebox.showinfo("Éxito", "Administrador eliminado.")
        self._cargar_admins()

    # -----------------------------------------------------------------------
    # Tab: Estudiantes
    # -----------------------------------------------------------------------

    def _construir_tab_estudiantes(self):
        tab = self._tab_estudiantes
        _titulo_seccion(tab, "👥 Gestión de Estudiantes")
        _frame_busqueda(tab, self._buscar_estudiantes)
        _barra_botones(tab, [
            ("➕ Nuevo",    self._nuevo_estudiante,    COLOR_ACCENT),
            ("✏ Editar",   self._editar_estudiante,   COLOR_HEADER),
            ("🗑 Eliminar", self._eliminar_estudiante, COLOR_DANGER),
            ("🔄 Actualizar", self._cargar_estudiantes, "#546E7A"),
        ])
        cols = [("id","ID"),("nombre","Nombre"),("apellido","Apellido"),
                ("documento","Documento"),("email","Email")]
        self._tree_est = _crear_treeview(tab, cols, [50,140,140,120,220])
        self._cargar_estudiantes()

    def _cargar_estudiantes(self, termino=""):
        data  = db.buscar_estudiantes(termino) if termino else db.listar_estudiantes()
        filas = [(e.id, e.nombre, e.apellido, e.documento, e.email) for e in data]
        _poblar_tree(self._tree_est, filas)

    def _buscar_estudiantes(self, t):
        self._cargar_estudiantes(t)

    def _nuevo_estudiante(self):
        dlg = DialogoEstudiante(self)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            est_id = db.crear_estudiante(d["nombre"], d["apellido"],
                                          d["documento"], d["email"])
            # Usuario = email, contraseña inicial = documento
            db.crear_usuario(d["email"], d["documento"], "estudiante", est_id)
            messagebox.showinfo("Éxito",
                f"Estudiante creado.\n"
                f"Usuario: {d['email']}\n"
                f"Contraseña inicial: {d['documento']}")
            self._cargar_estudiantes()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_estudiante(self):
        sel = self._tree_est.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un estudiante.")
            return
        est_id = int(self._tree_est.item(sel[0])["values"][0])
        est    = db.obtener_estudiante(est_id)
        dlg    = DialogoEstudiante(self, est)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            db.actualizar_estudiante(est_id, d["nombre"], d["apellido"],
                                     d["documento"], d["email"])
            messagebox.showinfo("Éxito", "Estudiante actualizado.")
            self._cargar_estudiantes()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _eliminar_estudiante(self):
        sel = self._tree_est.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un estudiante.")
            return
        est_id = int(self._tree_est.item(sel[0])["values"][0])
        if not messagebox.askyesno("Confirmar", "¿Eliminar este estudiante?"):
            return
        if not db.eliminar_estudiante(est_id):
            messagebox.showerror("Error",
                "No se puede eliminar: tiene notas registradas.")
            return
        db.eliminar_usuario_por_persona(est_id, "estudiante")
        messagebox.showinfo("Éxito", "Estudiante eliminado.")
        self._cargar_estudiantes()

    # -----------------------------------------------------------------------
    # Tab: Docentes
    # -----------------------------------------------------------------------

    def _construir_tab_docentes(self):
        tab = self._tab_docentes
        _titulo_seccion(tab, "👨‍🏫 Gestión de Docentes")
        _frame_busqueda(tab, self._buscar_docentes)
        _barra_botones(tab, [
            ("➕ Nuevo",    self._nuevo_docente,    COLOR_ACCENT),
            ("✏ Editar",   self._editar_docente,   COLOR_HEADER),
            ("🗑 Eliminar", self._eliminar_docente, COLOR_DANGER),
            ("🔄 Actualizar", self._cargar_docentes, "#546E7A"),
        ])
        cols = [("id","ID"),("nombre","Nombre"),("apellido","Apellido"),
                ("email","Email"),("documento","Documento")]
        self._tree_doc = _crear_treeview(tab, cols, [50,140,140,220,120])
        self._cargar_docentes()

    def _cargar_docentes(self, termino=""):
        data  = db.buscar_docentes(termino) if termino else db.listar_docentes()
        filas = [(d.id, d.nombre, d.apellido, d.email, d.documento) for d in data]
        _poblar_tree(self._tree_doc, filas)

    def _buscar_docentes(self, t):
        self._cargar_docentes(t)

    def _nuevo_docente(self):
        dlg = DialogoDocente(self)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            doc_id = db.crear_docente(d["nombre"], d["apellido"],
                                       d["email"], d["documento"])
            db.crear_usuario(d["email"], d["documento"], "docente", doc_id)
            messagebox.showinfo("Éxito",
                f"Docente creado.\n"
                f"Usuario: {d['email']}\n"
                f"Contraseña inicial: {d['documento']}")
            self._cargar_docentes()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_docente(self):
        sel = self._tree_doc.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un docente.")
            return
        doc_id = int(self._tree_doc.item(sel[0])["values"][0])
        doc    = db.obtener_docente(doc_id)
        dlg    = DialogoDocente(self, doc)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            db.actualizar_docente(doc_id, d["nombre"], d["apellido"],
                                   d["email"], d["documento"])
            messagebox.showinfo("Éxito", "Docente actualizado.")
            self._cargar_docentes()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _eliminar_docente(self):
        sel = self._tree_doc.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione un docente.")
            return
        doc_id = int(self._tree_doc.item(sel[0])["values"][0])
        if not messagebox.askyesno("Confirmar", "¿Eliminar este docente?"):
            return
        db.eliminar_docente(doc_id)
        db.eliminar_usuario_por_persona(doc_id, "docente")
        messagebox.showinfo("Éxito", "Docente eliminado.")
        self._cargar_docentes()

    # -----------------------------------------------------------------------
    # Tab: Materias
    # -----------------------------------------------------------------------

    def _construir_tab_materias(self):
        tab = self._tab_materias
        _titulo_seccion(tab, "📚 Gestión de Materias")
        _frame_busqueda(tab, self._buscar_materias)
        _barra_botones(tab, [
            ("➕ Nueva",    self._nueva_materia,    COLOR_ACCENT),
            ("✏ Editar",   self._editar_materia,   COLOR_HEADER),
            ("🗑 Eliminar", self._eliminar_materia, COLOR_DANGER),
            ("🔄 Actualizar", self._cargar_materias, "#546E7A"),
        ])
        cols = [("id","ID"),("nombre","Nombre"),("codigo","Código"),
                ("descripcion","Descripción"),
                ("fp1","F.Parcial1"),("fp2","F.Parcial2"),
                ("fp3","F.Parcial3"),("f2t","F.2T")]
        self._tree_mat = _crear_treeview(tab, cols,
            [40,160,80,240,90,90,90,90])
        self._cargar_materias()

    def _cargar_materias(self, termino=""):
        data  = db.buscar_materias(termino) if termino else db.listar_materias()
        filas = [(m.id, m.nombre, m.codigo, m.descripcion,
                  m.fecha_parcial1 or "—", m.fecha_parcial2 or "—",
                  m.fecha_parcial3 or "—", m.fecha_2t or "—") for m in data]
        _poblar_tree(self._tree_mat, filas)

    def _buscar_materias(self, t):
        self._cargar_materias(t)

    def _nueva_materia(self):
        dlg = DialogoMateria(self)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            db.crear_materia(d["nombre"], d["codigo"], d["descripcion"],
                             d.get("fecha_parcial1"), d.get("fecha_parcial2"),
                             d.get("fecha_parcial3"), d.get("fecha_2t"))
            messagebox.showinfo("Éxito", "Materia registrada.")
            self._cargar_materias()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_materia(self):
        sel = self._tree_mat.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione una materia.")
            return
        mat_id = int(self._tree_mat.item(sel[0])["values"][0])
        mat    = db.obtener_materia(mat_id)
        dlg    = DialogoMateria(self, mat)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            db.actualizar_materia(mat_id, d["nombre"], d["codigo"], d["descripcion"],
                                   d.get("fecha_parcial1"), d.get("fecha_parcial2"),
                                   d.get("fecha_parcial3"), d.get("fecha_2t"))
            messagebox.showinfo("Éxito", "Materia actualizada.")
            self._cargar_materias()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _eliminar_materia(self):
        sel = self._tree_mat.selection()
        if not sel:
            messagebox.showwarning("Selección", "Seleccione una materia.")
            return
        mat_id = int(self._tree_mat.item(sel[0])["values"][0])
        if not messagebox.askyesno("Confirmar", "¿Eliminar esta materia?"):
            return
        if not db.eliminar_materia(mat_id):
            messagebox.showerror("Error",
                "No se puede eliminar: la materia tiene notas asociadas.")
            return
        messagebox.showinfo("Éxito", "Materia eliminada.")
        self._cargar_materias()

    # -----------------------------------------------------------------------
    # Tab: Asignaciones
    # -----------------------------------------------------------------------

    def _construir_tab_asignaciones(self):
        tab = self._tab_asignaciones
        _titulo_seccion(tab, "🔗 Asignaciones Docente — Materia")
        _barra_botones(tab, [
            ("➕ Asignar",    self._asignar,    COLOR_ACCENT),
            ("🗑 Desasignar", self._desasignar, COLOR_DANGER),
            ("🔄 Actualizar", self._cargar_asignaciones, "#546E7A"),
        ])
        cols = [("id","ID"),("docente","Docente"),("materia","Materia"),("codigo","Código")]
        self._tree_asig = _crear_treeview(tab, cols, [50,200,200,100])
        self._cargar_asignaciones()

    def _cargar_asignaciones(self):
        data  = db.listar_asignaciones()
        filas = [(r["id"], r["docente"], r["materia"], r["codigo"]) for r in data]
        _poblar_tree(self._tree_asig, filas)

    def _asignar(self):
        docentes = db.listar_docentes()
        materias = db.listar_materias()
        if not docentes or not materias:
            messagebox.showwarning("Sin datos",
                "Debe haber docentes y materias registrados.")
            return
        win = tk.Toplevel(self)
        win.title("Asignar Docente a Materia")
        win.grab_set()
        win.configure(bg=COLOR_BG)
        win.geometry("360x180")
        frm = tk.Frame(win, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)
        tk.Label(frm, text="Docente *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        cb_doc = ttk.Combobox(frm, state="readonly")
        cb_doc["values"] = [f"{d.id} | {d.nombre} {d.apellido}" for d in docentes]
        cb_doc.pack(fill="x", pady=(0,8))
        tk.Label(frm, text="Materia *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        cb_mat = ttk.Combobox(frm, state="readonly")
        cb_mat["values"] = [f"{m.id} | {m.nombre} ({m.codigo})" for m in materias]
        cb_mat.pack(fill="x", pady=(0,8))
        def _ok():
            if not cb_doc.get() or not cb_mat.get():
                messagebox.showwarning("Requerido","Seleccione ambos.", parent=win)
                return
            ok = db.asignar_docente_materia(int(cb_doc.get().split("|")[0]),
                                             int(cb_mat.get().split("|")[0]))
            if not ok:
                messagebox.showwarning("Duplicado","Esa asignación ya existe.", parent=win)
                return
            messagebox.showinfo("Éxito","Asignación creada.", parent=win)
            win.destroy()
            self._cargar_asignaciones()
        tk.Button(frm, text="Asignar", command=_ok,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=10).pack()

    def _desasignar(self):
        sel = self._tree_asig.selection()
        if not sel:
            messagebox.showwarning("Selección","Seleccione una asignación.")
            return
        asig_id = int(self._tree_asig.item(sel[0])["values"][0])
        found = next((r for r in db.listar_asignaciones() if r["id"] == asig_id), None)
        if not found or not messagebox.askyesno("Confirmar","¿Eliminar asignación?"):
            return
        db.desasignar_docente_materia(found["docente_id"], found["materia_id"])
        messagebox.showinfo("Éxito","Asignación eliminada.")
        self._cargar_asignaciones()

    # -----------------------------------------------------------------------
    # Tab: Inscripciones
    # -----------------------------------------------------------------------

    def _construir_tab_inscripciones(self):
        tab = self._tab_inscripciones
        _titulo_seccion(tab, "📋 Inscripciones Estudiante — Materia")
        _barra_botones(tab, [
            ("➕ Inscribir",    self._inscribir,    COLOR_ACCENT),
            ("🗑 Desinscribir", self._desinscribir, COLOR_DANGER),
            ("🔄 Actualizar",   self._cargar_inscripciones, "#546E7A"),
        ])
        cols = [("id","ID"),("estudiante","Estudiante"),("materia","Materia"),("codigo","Código")]
        self._tree_insc = _crear_treeview(tab, cols, [50,200,200,100])
        self._cargar_inscripciones()

    def _cargar_inscripciones(self):
        data  = db.listar_inscripciones()
        filas = [(r["id"],r["estudiante"],r["materia"],r["codigo"]) for r in data]
        _poblar_tree(self._tree_insc, filas)

    def _inscribir(self):
        estudiantes = db.listar_estudiantes()
        materias    = db.listar_materias()
        if not estudiantes or not materias:
            messagebox.showwarning("Sin datos","Debe haber estudiantes y materias.")
            return
        win = tk.Toplevel(self)
        win.title("Inscribir Estudiante en Materia")
        win.grab_set()
        win.configure(bg=COLOR_BG)
        win.geometry("360x180")
        frm = tk.Frame(win, bg=COLOR_BG, padx=20, pady=14)
        frm.pack(fill="both", expand=True)
        tk.Label(frm, text="Estudiante *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        cb_est = ttk.Combobox(frm, state="readonly")
        cb_est["values"] = [f"{e.id} | {e.nombre} {e.apellido}" for e in estudiantes]
        cb_est.pack(fill="x", pady=(0,8))
        tk.Label(frm, text="Materia *", font=FONT_NORMAL, bg=COLOR_BG).pack(anchor="w")
        cb_mat = ttk.Combobox(frm, state="readonly")
        cb_mat["values"] = [f"{m.id} | {m.nombre} ({m.codigo})" for m in materias]
        cb_mat.pack(fill="x", pady=(0,8))
        def _ok():
            if not cb_est.get() or not cb_mat.get():
                messagebox.showwarning("Requerido","Seleccione ambos.", parent=win)
                return
            ok = db.inscribir_estudiante_materia(int(cb_est.get().split("|")[0]),
                                                   int(cb_mat.get().split("|")[0]))
            if not ok:
                messagebox.showwarning("Duplicado","Esa inscripción ya existe.", parent=win)
                return
            messagebox.showinfo("Éxito","Estudiante inscrito.", parent=win)
            win.destroy()
            self._cargar_inscripciones()
        tk.Button(frm, text="Inscribir", command=_ok,
                  bg=COLOR_ACCENT, fg="white", font=FONT_NORMAL,
                  relief="flat", padx=10).pack()

    def _desinscribir(self):
        sel = self._tree_insc.selection()
        if not sel:
            messagebox.showwarning("Selección","Seleccione una inscripción.")
            return
        insc_id = int(self._tree_insc.item(sel[0])["values"][0])
        found = next((r for r in db.listar_inscripciones() if r["id"] == insc_id), None)
        if not found or not messagebox.askyesno("Confirmar","¿Eliminar inscripción?"):
            return
        db.desinscribir_estudiante_materia(found["estudiante_id"], found["materia_id"])
        messagebox.showinfo("Éxito","Inscripción eliminada.")
        self._cargar_inscripciones()

    # -----------------------------------------------------------------------
    # Tab: Notas (Admin)
    # -----------------------------------------------------------------------

    def _construir_tab_notas(self):
        tab = self._tab_notas
        _titulo_seccion(tab, "📝 Gestión de Notas")
        _barra_botones(tab, [
            ("➕ Nueva Nota",  self._nueva_nota,    COLOR_ACCENT),
            ("✏ Editar",      self._editar_nota,   COLOR_HEADER),
            ("🗑 Eliminar",    self._eliminar_nota, COLOR_DANGER),
            ("🔄 Actualizar",  self._cargar_notas_admin, "#546E7A"),
        ])
        cols = [
            ("id","ID"),("estudiante","Estudiante"),("documento","Doc."),
            ("materia","Materia"),("codigo","Cód."),
            ("p1","P1"),("p2","P2"),("p3","P3"),
            ("prom","Prom."),("2t","2T"),("estado","Estado"),
            ("fecha","Fecha"),("obs","Observación"),
        ]
        self._tree_notas = _crear_treeview(tab, cols,
            [35,150,90,130,65,60,60,60,65,60,90,130,180])
        self._cargar_notas_admin()

    def _cargar_notas_admin(self):
        data  = db.listar_notas_admin()
        filas = [_fila_nota(r) for r in data]
        _poblar_tree(self._tree_notas, filas)

    def _nueva_nota(self):
        estudiantes = db.listar_estudiantes()
        materias    = db.listar_materias()
        dlg = DialogoNota(self, estudiantes, materias)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        try:
            nota_id = db.crear_nota(d["estudiante_id"], d["materia_id"],
                                    d["parcial1"], d["parcial2"], d["parcial3"],
                                    d["observacion"])
            if d["nota_2t"] is not None:
                db.actualizar_nota(nota_id, d["parcial1"], d["parcial2"],
                                   d["parcial3"], d["observacion"], d["nota_2t"])
            log_chain.registrar_log_crear(nota_id, auth.usuario_activo().username)
            messagebox.showinfo("Éxito", "Nota registrada.")
            self._cargar_notas_admin()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_nota(self):
        sel = self._tree_notas.selection()
        if not sel:
            messagebox.showwarning("Selección","Seleccione una nota.")
            return
        nota_id = int(self._tree_notas.item(sel[0])["values"][0])
        nota    = db.obtener_nota(nota_id)
        if nota is None:
            messagebox.showerror("Error","Nota no encontrada.")
            return
        estudiantes = db.listar_estudiantes()
        materias    = db.listar_materias()
        dlg = DialogoNota(self, estudiantes, materias, nota_dict=nota)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        p1_ant = nota["parcial1"]; p2_ant = nota["parcial2"]; p3_ant = nota["parcial3"]
        _2t_ant = nota["nota_2t"]
        d = dlg.resultado
        try:
            db.actualizar_nota(nota_id, d["parcial1"], d["parcial2"],
                               d["parcial3"], d["observacion"], d["nota_2t"])
            log_chain.registrar_log_modificar(
                nota_id, p1_ant, p2_ant, p3_ant, _2t_ant,
                auth.usuario_activo().username)
            messagebox.showinfo("Éxito","Nota actualizada.")
            self._cargar_notas_admin()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _eliminar_nota(self):
        sel = self._tree_notas.selection()
        if not sel:
            messagebox.showwarning("Selección","Seleccione una nota.")
            return
        nota_id = int(self._tree_notas.item(sel[0])["values"][0])
        nota    = db.obtener_nota(nota_id)
        if nota is None:
            return
        if not messagebox.askyesno("Confirmar",
                "¿Eliminar esta nota? (quedará registrado en los logs)"):
            return
        log_chain.registrar_log_eliminar(
            nota_id,
            nota["parcial1"], nota["parcial2"], nota["parcial3"],
            nota["nota_2t"],
            f"{nota['estudiante_nombre']} - {nota['documento']}",
            f"{nota['materia_nombre']} - {nota['codigo']}",
            auth.usuario_activo().username
        )
        db.eliminar_nota_soft(nota_id)
        messagebox.showinfo("Éxito","Nota eliminada (soft-delete).")
        self._cargar_notas_admin()

    # -----------------------------------------------------------------------
    # Tab: Logs
    # -----------------------------------------------------------------------

    def _construir_tab_logs(self):
        tab = self._tab_logs
        _titulo_seccion(tab, "🔐 Logs Encadenados & Verificación de Integridad")
        frm_btn = tk.Frame(tab, bg=COLOR_BG, pady=8)
        frm_btn.pack(fill="x", padx=6)
        tk.Button(frm_btn, text="🛡 VERIFICAR INTEGRIDAD",
                  command=self._verificar_integridad,
                  bg=COLOR_HEADER, fg=COLOR_TEXT_LIGHT,
                  font=("Segoe UI", 11, "bold"),
                  relief="flat", padx=14, pady=7, cursor="hand2"
                  ).pack(side="left", padx=4)
        tk.Button(frm_btn, text="🔄 Recargar",
                  command=self._cargar_logs,
                  bg="#546E7A", fg=COLOR_TEXT_LIGHT,
                  font=FONT_SMALL, relief="flat", padx=10, pady=6
                  ).pack(side="left", padx=4)
        self._lbl_estado_log = tk.Label(frm_btn, text="", font=FONT_SUBTITLE, bg=COLOR_BG)
        self._lbl_estado_log.pack(side="left", padx=16)

        cols = [
            ("id","#"),("timestamp","Timestamp"),("accion","Acción"),
            ("id_nota","Nota"),("estudiante","Estudiante"),("materia","Materia"),
            ("p1a","P1 Ant"),("p2a","P2 Ant"),("p3a","P3 Ant"),
            ("p1n","P1 Nvo"),("p2n","P2 Nvo"),("p3n","P3 Nvo"),
            ("2ta","2T Ant"),("2tn","2T Nvo"),
            ("usuario","Usuario"),("hash_ant","Hash Ant."),("hash_act","Hash Act."),
        ]
        self._tree_logs = _crear_treeview(tab, cols,
            [35,150,80,55,170,170,60,60,60,60,60,60,60,60,90,160,160])
        self._cargar_logs()

    def _cargar_logs(self):
        data = db.listar_logs()
        filas = [(
            r["id"], r["timestamp"], r["accion"], r["id_nota"],
            r["estudiante_info"], r["materia_info"],
            r["parcial1_anterior"], r["parcial2_anterior"], r["parcial3_anterior"],
            r["parcial1_nuevo"],    r["parcial2_nuevo"],    r["parcial3_nuevo"],
            r["nota_2t_anterior"],  r["nota_2t_nueva"],
            r["usuario"],
            r["hash_anterior"][:14]+"…", r["hash_actual"][:14]+"…",
        ) for r in data]
        _poblar_tree(self._tree_logs, filas)

    def _verificar_integridad(self):
        intacta, errores = log_chain.verificar_integridad()
        if intacta:
            self._lbl_estado_log.config(text="✅ Cadena íntegra", fg=COLOR_ACCENT)
            messagebox.showinfo("Verificación",
                "✅ La cadena de logs está ÍNTEGRA.\n"
                "Todos los hashes coinciden. No se detectaron alteraciones.")
        else:
            self._lbl_estado_log.config(
                text=f"❌ {len(errores)} bloque(s) comprometido(s)", fg=COLOR_DANGER)
            detalle = "\n".join(f"• Log #{e['id']}: {e['problema']}" for e in errores)
            messagebox.showerror("¡ALERTA DE INTEGRIDAD!",
                f"❌ Se detectaron {len(errores)} bloque(s) comprometido(s):\n\n"
                f"{detalle}\n\n"
                "La cadena de logs ha sido ALTERADA.")


# ===========================================================================
# Panel del Docente
# ===========================================================================

class PanelDocente(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Notas POJAREZ — Docente")
        self.state("zoomed")
        self.configure(bg=COLOR_BG)
        self._docente_id = auth.obtener_persona_id()
        self._construir()

    def _construir(self):
        _crear_encabezado(self, "🎓 POJAREZ — Panel Docente", self._cerrar_sesion)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self._tab_mis_materias = tk.Frame(nb, bg=COLOR_BG)
        self._tab_notas        = tk.Frame(nb, bg=COLOR_BG)
        nb.add(self._tab_mis_materias, text="  Mis Materias  ")
        nb.add(self._tab_notas,        text="  Notas  ")
        self._construir_mis_materias()
        self._construir_notas_docente()

    def _cerrar_sesion(self):
        auth.logout()
        self.destroy()
        VentanaLogin().mainloop()

    def _construir_mis_materias(self):
        tab = self._tab_mis_materias
        _titulo_seccion(tab, "📚 Mis Materias Asignadas")
        _barra_botones(tab, [("🔄 Actualizar", self._cargar_mis_materias, "#546E7A")])
        cols = [("id","ID"),("nombre","Nombre"),("codigo","Código"),
                ("descripcion","Descripción"),("fp1","F.P1"),("fp2","F.P2"),
                ("fp3","F.P3"),("f2t","F.2T"),("estudiantes","Estudiantes")]
        self._tree_mis_mat = _crear_treeview(tab, cols,
            [40,160,80,260,90,90,90,90,90])
        self._cargar_mis_materias()

    def _cargar_mis_materias(self):
        materias = db.materias_de_docente(self._docente_id)
        filas = []
        for m in materias:
            cant = len(db.estudiantes_de_materia(m.id))
            filas.append((m.id, m.nombre, m.codigo, m.descripcion,
                          m.fecha_parcial1 or "—", m.fecha_parcial2 or "—",
                          m.fecha_parcial3 or "—", m.fecha_2t or "—", cant))
        _poblar_tree(self._tree_mis_mat, filas)

    def _construir_notas_docente(self):
        tab = self._tab_notas
        _titulo_seccion(tab, "📝 Notas de Mis Materias")
        _barra_botones(tab, [
            ("➕ Nueva Nota", self._nueva_nota_docente,   COLOR_ACCENT),
            ("✏ Editar",     self._editar_nota_docente,  COLOR_HEADER),
            ("🔄 Actualizar", self._cargar_notas_docente, "#546E7A"),
        ])
        cols = [
            ("id","ID"),("estudiante","Estudiante"),("documento","Doc."),
            ("materia","Materia"),("codigo","Cód."),
            ("p1","P1"),("p2","P2"),("p3","P3"),
            ("prom","Prom."),("2t","2T"),("estado","Estado"),
            ("fecha","Fecha"),("obs","Observación"),
        ]
        self._tree_notas_doc = _crear_treeview(tab, cols,
            [35,150,90,130,65,60,60,60,65,60,90,130,180])
        self._cargar_notas_docente()

    def _cargar_notas_docente(self):
        data  = db.listar_notas_docente(self._docente_id)
        filas = [_fila_nota(r) for r in data]
        _poblar_tree(self._tree_notas_doc, filas)

    def _nueva_nota_docente(self):
        materias_doc = db.materias_de_docente(self._docente_id)
        if not materias_doc:
            messagebox.showwarning("Sin materias","No tiene materias asignadas.")
            return
        ids_mat = {m.id for m in materias_doc}
        estudiantes = []
        for m in materias_doc:
            for e in db.estudiantes_de_materia(m.id):
                if e not in estudiantes:
                    estudiantes.append(e)
        dlg = DialogoNota(self, estudiantes, materias_doc, solo_materias_ids=ids_mat)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        d = dlg.resultado
        if not auth.puede_modificar_notas(materia_id=d["materia_id"]):
            messagebox.showerror("Permiso denegado","No tiene permiso para esa materia.")
            return
        try:
            nota_id = db.crear_nota(d["estudiante_id"], d["materia_id"],
                                    d["parcial1"], d["parcial2"], d["parcial3"],
                                    d["observacion"])
            if d["nota_2t"] is not None:
                db.actualizar_nota(nota_id, d["parcial1"], d["parcial2"],
                                   d["parcial3"], d["observacion"], d["nota_2t"])
            log_chain.registrar_log_crear(nota_id, auth.usuario_activo().username)
            messagebox.showinfo("Éxito","Nota registrada.")
            self._cargar_notas_docente()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _editar_nota_docente(self):
        sel = self._tree_notas_doc.selection()
        if not sel:
            messagebox.showwarning("Selección","Seleccione una nota.")
            return
        nota_id = int(self._tree_notas_doc.item(sel[0])["values"][0])
        if not auth.puede_modificar_notas(nota_id=nota_id):
            messagebox.showerror("Permiso denegado","No puede modificar esta nota.")
            return
        nota = db.obtener_nota(nota_id)
        if nota is None:
            return
        materias_doc = db.materias_de_docente(self._docente_id)
        estudiantes  = []
        for m in materias_doc:
            for e in db.estudiantes_de_materia(m.id):
                if e not in estudiantes:
                    estudiantes.append(e)
        dlg = DialogoNota(self, estudiantes, materias_doc, nota_dict=nota)
        self.wait_window(dlg)
        if dlg.resultado is None:
            return
        p1_ant = nota["parcial1"]; p2_ant = nota["parcial2"]; p3_ant = nota["parcial3"]
        _2t_ant = nota["nota_2t"]
        d = dlg.resultado
        try:
            db.actualizar_nota(nota_id, d["parcial1"], d["parcial2"],
                               d["parcial3"], d["observacion"], d["nota_2t"])
            log_chain.registrar_log_modificar(
                nota_id, p1_ant, p2_ant, p3_ant, _2t_ant,
                auth.usuario_activo().username)
            messagebox.showinfo("Éxito","Nota actualizada.")
            self._cargar_notas_docente()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))


# ===========================================================================
# Panel del Estudiante
# ===========================================================================

class PanelEstudiante(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Notas POJAREZ — Mis Notas")
        self.geometry("960x520")
        self.configure(bg=COLOR_BG)
        self._est_id = auth.obtener_persona_id()
        self._construir()

    def _construir(self):
        _crear_encabezado(self, "🎓 POJAREZ — Mis Notas", self._cerrar_sesion)
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        tab = tk.Frame(nb, bg=COLOR_BG)
        nb.add(tab, text="  📊 Mis Notas  ")
        _titulo_seccion(tab, "📊 Mis Notas")
        _barra_botones(tab, [("🔄 Actualizar", self._cargar_notas, "#546E7A")])
        cols = [
            ("materia","Materia"),("codigo","Código"),
            ("p1","Parcial 1"),("p2","Parcial 2"),("p3","Parcial 3"),
            ("promedio","Promedio"),("2t","2T"),("estado","Estado"),
            ("fecha","Fecha"),("obs","Observación"),
        ]
        self._tree = _crear_treeview(tab, cols, [170,70,70,70,70,80,70,90,130,220])
        frm_res = tk.Frame(self, bg=COLOR_BG, pady=6)
        frm_res.pack(fill="x", padx=12)
        self._lbl_resumen = tk.Label(frm_res, text="", font=FONT_NORMAL, bg=COLOR_BG)
        self._lbl_resumen.pack(anchor="w")
        self._cargar_notas()

    def _cerrar_sesion(self):
        auth.logout()
        self.destroy()
        VentanaLogin().mainloop()

    def _cargar_notas(self):
        data = db.listar_notas_estudiante(self._est_id)
        filas = []
        notas_finales = []
        for r in data:
            nota_2t = r["nota_2t"]
            prom    = round((r["parcial1"] + r["parcial2"] + r["parcial3"]) / 3, 2)
            if nota_2t is not None:
                nota_final = nota_2t
                estado = "✓ APROBADO 2T" if nota_2t >= 51 else "✗ REPROBADO 2T"
            elif prom >= 51:
                nota_final = prom
                estado = "✓ APROBADO"
            else:
                nota_final = prom
                estado = "✗ REPROBADO"
            notas_finales.append(nota_final)
            filas.append((
                r["materia_nombre"], r["codigo"],
                r["parcial1"], r["parcial2"], r["parcial3"],
                prom, nota_2t if nota_2t is not None else "—",
                estado, r["fecha_registro"], r["observacion"]
            ))
        _poblar_tree(self._tree, filas)
        if notas_finales:
            gpa = round(sum(notas_finales) / len(notas_finales), 2)
            self._lbl_resumen.config(
                text=f"Total materias: {len(data)}  |  Promedio general: {gpa}")
        else:
            self._lbl_resumen.config(text="Sin notas registradas aún.")


# ===========================================================================
# Helper: construir fila de nota para Treeview (admin y docente)
# ===========================================================================

def _fila_nota(r: dict) -> tuple:
    """Construye la tupla de columnas para una fila de nota en el Treeview."""
    prom    = round((r["parcial1"] + r["parcial2"] + r["parcial3"]) / 3, 2)
    nota_2t = r.get("nota_2t")
    if nota_2t is not None:
        estado = "✓ APROBADO 2T" if nota_2t >= 51 else "✗ REPROBADO 2T"
    elif prom >= 51:
        estado = "✓ APROBADO"
    else:
        estado = "✗ REPROBADO → 2T"
    return (
        r["id"],
        r.get("estudiante_nombre", ""),
        r.get("documento", ""),
        r.get("materia_nombre", ""),
        r.get("codigo", ""),
        r["parcial1"], r["parcial2"], r["parcial3"],
        prom,
        nota_2t if nota_2t is not None else "—",
        estado,
        r["fecha_registro"],
        r.get("observacion", ""),
    )
