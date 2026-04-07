from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
from datetime import datetime  # <--- IMPORTANTE: Para las fechas

app = Flask(__name__)
app.secret_key = "llave_maestra_sistema_2026"

# --- CONFIGURACIÓN DE ACCESO ---
USUARIO_ADMIN = "admin@empresa.com"
CLAVE_ADMIN = "12345"

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- BASES DE DATOS TEMPORALES ---
inventario = [
    {"id": 1, "nombre": "Laptop Dell", "cantidad": 20},
    {"id": 2, "nombre": "Mouse Logitech", "cantidad": 10}
]
solicitudes = []
tickets = []
usuarios = [
    {"nombre": "Administrador", "correo": USUARIO_ADMIN, "rol": "Administrador", "depto": "Sistemas", "estado": "Activo"}
]

# --- RUTAS DE AUTENTICACIÓN ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo")
        password = request.form.get("password")
        if correo == USUARIO_ADMIN and password == CLAVE_ADMIN:
            session['user_id'] = correo
            flash("Sesión iniciada con éxito", "success")
            return redirect(url_for('bienvenida'))
        flash("Credenciales inválidas", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

@app.route("/")
@login_required
def bienvenida():
    return render_template("bienvenida.html")

# --- HISTORIALES (REPORTES VISUALES) ---

@app.route("/historial_insumos")
@login_required
def historial_insumos():
    # Solo pasamos la lista de solicitudes para visualizar el reporte
    return render_template("historial_insumos.html", solicitudes=solicitudes)

@app.route("/historial_tickets")
@login_required
def historial_tickets():
    # Visualizamos todos los tickets registrados
    return render_template("historial_tickets.html", tickets=tickets)

# --- INVENTARIO Y SOLICITUDES ---

@app.route("/inventario")
@login_required
def inventario_page():
    return render_template("inventario.html", inventario=inventario, solicitudes=solicitudes)

@app.route("/agregar_insumo", methods=["POST"])
@login_required
def agregar_insumo():
    nombre = request.form["nombre"].strip()
    cantidad = int(request.form["cantidad"])
    existe = next((i for i in inventario if i["nombre"].lower() == nombre.lower()), None)
    if existe:
        existe["cantidad"] += cantidad
        flash(f"Stock actualizado para {nombre}", "success")
    else:
        inventario.append({"id": len(inventario)+1, "nombre": nombre, "cantidad": cantidad})
        flash(f"Insumo {nombre} registrado", "success")
    return redirect(url_for("inventario_page"))

@app.route("/solicitar_insumo", methods=["POST"])
@login_required
def solicitar_insumo():
    nombre_ins = request.form["insumo"]
    cant_p = int(request.form["cantidad"])
    user_n = request.form["usuario_nombre"]
    depto = request.form["departamento"]
    fecha_hoy = datetime.now().strftime("%d/%m/%Y %H:%M") # <--- CAPTURA FECHA
    
    item = next((i for i in inventario if i["nombre"] == nombre_ins), None)
    if not item or item["cantidad"] < cant_p:
        flash(f"Error: Stock insuficiente de {nombre_ins}", "danger")
    else:
        solicitudes.append({
            "id": len(solicitudes)+1, 
            "insumo": nombre_ins, 
            "cantidad": cant_p,
            "usuario": user_n, 
            "depto": depto, 
            "estado": "Pendiente",
            "fecha": fecha_hoy # <--- GUARDA FECHA
        })
        flash("Solicitud enviada", "info")
    return redirect(url_for("inventario_page"))

@app.route("/procesar_solicitud/<int:id>/<accion>")
@login_required
def procesar_solicitud(id, accion):
    sol = next((s for s in solicitudes if s["id"] == id), None)
    if sol and accion == "autorizar":
        item = next((i for i in inventario if i["nombre"] == sol["insumo"]), None)
        if item and item["cantidad"] >= sol["cantidad"]:
            item["cantidad"] -= sol["cantidad"]
            sol["estado"] = "Autorizado"
            flash("Pedido autorizado", "success")
    elif sol:
        sol["estado"] = "Rechazado"
        flash("Pedido rechazado", "warning")
    return redirect(url_for("inventario_page"))

# --- SOPORTE TI ---

@app.route("/solicitar_soporte")
@login_required
def solicitar_soporte():
    return render_template("nuevo_ticket.html")

@app.route("/crear_ticket", methods=["POST"])
@login_required
def crear_ticket():
    fecha_hoy = datetime.now().strftime("%d/%m/%Y %H:%M") # <--- CAPTURA FECHA
    tickets.append({
        "folio": f"TK-{len(tickets)+1001}",
        "nombre": request.form["nombre"],
        "departamento": request.form["departamento"],
        "municipio": request.form["municipio"],
        "descripcion": request.form["descripcion"],
        "estado": "Nuevo",
        "fecha": fecha_hoy # <--- GUARDA FECHA
    })
    flash("Ticket enviado con éxito", "success")
    return redirect(url_for("tickets_page"))

@app.route("/tickets")
@login_required
def tickets_page():
    return render_template("tickets.html", tickets=tickets)

@app.route("/actualizar_ticket/<folio>/<nuevo_estatus>")
@login_required
def actualizar_ticket(folio, nuevo_estatus):
    for t in tickets:
        if t["folio"] == folio:
            t["estado"] = nuevo_estatus
    flash(f"Estatus de {folio} cambiado a {nuevo_estatus}", "info")
    return redirect(url_for("tickets_page"))

# --- EDICIÓN Y ELIMINACIÓN ---

@app.route("/editar_insumo", methods=["POST"])
@login_required
def editar_insumo():
    insumo_id = int(request.form["id"])
    nuevo_nombre = request.form["nombre"].strip()
    nueva_cantidad = int(request.form["cantidad"])
    for item in inventario:
        if item["id"] == insumo_id:
            item["nombre"] = nuevo_nombre
            item["cantidad"] = nueva_cantidad
            flash(f"Insumo '{nuevo_nombre}' actualizado.", "success")
            break
    return redirect(url_for("inventario_page"))

@app.route("/eliminar_insumo/<int:id>")
@login_required
def eliminar_insumo(id):
    global inventario
    item = next((i for i in inventario if i["id"] == id), None)
    if item:
        nombre = item["nombre"]
        inventario = [i for i in inventario if i["id"] != id]
        flash(f"Insumo '{nombre}' eliminado.", "warning")
    return redirect(url_for("inventario_page"))

# Secciones restantes
@app.route("/cumpleanos")
@login_required
def cumpleanos(): return render_template("cumpleanos.html")

@app.route("/configuracion")
@login_required
def configuracion(): return render_template("configuracion.html", usuarios=usuarios)

if __name__ == "__main__":
    app.run(debug=True)