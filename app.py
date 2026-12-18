import os
import psycopg
from flask import Flask, jsonify, request
import json
import redis

app = Flask(__name__)

# Conexión a Redis: el host viene de una variable de entorno, igual que la base
cache = redis.Redis(host=os.environ["REDIS_HOST"], port=6379, decode_responses=True)

# Los datos de conexión vienen de VARIABLES DE ENTORNO (-e), no van escritos en el código
def conectar():
    return psycopg.connect(
        host=os.environ["DB_HOST"],          # el NOMBRE del contenedor de la base
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )

def crear_tabla(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS notas (id SERIAL PRIMARY KEY, texto VARCHAR(100))")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/notas")
def listar():
    en_cache = cache.get("notas")                      # 1. ¿Está en Redis?
    if en_cache:
        return jsonify(fuente="cache", notas=json.loads(en_cache))

    with conectar() as conn:                           # 2. Si no, a Postgres
        crear_tabla(conn)
        filas = conn.execute("SELECT id, texto FROM notas ORDER BY id").fetchall()
    notas = [{"id": f[0], "texto": f[1]} for f in filas]

    cache.set("notas", json.dumps(notas), ex=30)       # 3. Guardar en Redis por 30 s
    return jsonify(fuente="base de datos", notas=notas)

@app.post("/notas")                          # guardar una nota nueva
def guardar():
    texto = request.json["texto"]
    with conectar() as conn:
        crear_tabla(conn)
        conn.execute("INSERT INTO notas (texto) VALUES (%s)", (texto,))
    cache.delete("notas")                              # La copia en Redis ya está vieja
    return jsonify(mensaje="nota guardada"), 201