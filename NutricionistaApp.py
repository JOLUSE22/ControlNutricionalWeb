import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for
import plotly.graph_objs as go
import plotly
import json

# --- CONFIG ---
DB_PATH = "datos_nutricion.db"

# --- BASE DE DATOS ---
def crear_base_datos():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dni TEXT,
            nombre TEXT,
            grado TEXT,
            fecha_registro TEXT,
            peso REAL,
            altura REAL,
            imc REAL,
            observaciones TEXT
        )
    ''')
    conn.commit()
    conn.close()

crear_base_datos()

# --- FLASK ---
app = Flask(__name__)

def calcular_imc(peso, altura_cm):
    altura_m = altura_cm / 100
    return round(peso / (altura_m ** 2), 2)

def obtener_pacientes():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM pacientes ORDER BY fecha_registro ASC")
    pacientes = c.fetchall()
    conn.close()
    return pacientes

def obtener_datos_grafico(paciente_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT fecha_registro,peso,imc FROM pacientes WHERE id=? ORDER BY fecha_registro ASC", (paciente_id,))
    datos = c.fetchall()
    conn.close()
    return datos

# --- RUTAS ---
@app.route("/")
def index():
    pacientes = obtener_pacientes()
    return render_template("index.html", pacientes=pacientes)

@app.route("/agregar", methods=["POST"])
def agregar():
    nombre = request.form["nombre"]
    dni = request.form["dni"]
    grado = request.form["grado"]
    fecha_str = request.form["fecha"]
    fecha = datetime.strptime(fecha_str, "%Y-%m-%d").strftime("%d/%m/%Y")
    peso = float(request.form["peso"])
    altura = float(request.form["altura"])
    imc = calcular_imc(peso, altura)
    observaciones = request.form["observaciones"]

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT INTO pacientes (dni,nombre,grado,fecha_registro,peso,altura,imc,observaciones)
        VALUES (?,?,?,?,?,?,?,?)
    ''', (dni,nombre,grado,fecha,peso,altura,imc,observaciones))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/grafico/<int:paciente_id>")
def grafico(paciente_id):
    datos = obtener_datos_grafico(paciente_id)
    if not datos:
        return "No hay datos para este paciente"

    fechas = [d[0] for d in datos]
    pesos = [d[1] for d in datos]
    imcs = [d[2] for d in datos]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fechas, y=pesos, mode='lines+markers', name='Peso (kg)'))
    fig.add_trace(go.Scatter(x=fechas, y=imcs, mode='lines+markers', name='IMC'))
    fig.update_layout(title="Evolución del paciente", xaxis_title="Fecha", yaxis_title="Valor")

    graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    return render_template("grafico.html", graphJSON=graphJSON)

# --- EJECUCION PARA HOSTING ---
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
