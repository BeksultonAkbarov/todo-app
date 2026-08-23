import os
import time

import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "todos")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "postgres")


def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def init_db():
    # depends_on in docker-compose only waits for the db container to start,
    # not for Postgres inside it to be ready to accept connections — so we
    # retry a few times instead of crashing on the first attempt.
    last_error = None
    for _ in range(10):
        try:
            conn = get_connection()
            with conn, conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS todos (
                        id SERIAL PRIMARY KEY,
                        title TEXT NOT NULL,
                        done BOOLEAN NOT NULL DEFAULT FALSE
                    )
                    """
                )
            conn.close()
            return
        except psycopg2.OperationalError as e:
            last_error = e
            time.sleep(2)
    raise RuntimeError(f"Could not connect to database: {last_error}")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/todos")
def list_todos():
    conn = get_connection()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT id, title, done FROM todos ORDER BY id")
        rows = cur.fetchall()
    conn.close()
    return jsonify(rows)


@app.post("/todos")
def create_todo():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    if not title:
        return jsonify(error="title is required"), 400

    conn = get_connection()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            "INSERT INTO todos (title, done) VALUES (%s, FALSE) RETURNING id, title, done",
            (title,),
        )
        todo = cur.fetchone()
    conn.close()
    return jsonify(todo), 201


@app.delete("/todos/<int:todo_id>")
def delete_todo(todo_id):
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute("DELETE FROM todos WHERE id = %s", (todo_id,))
        deleted = cur.rowcount
    conn.close()
    if deleted == 0:
        return jsonify(error="not found"), 404
    return "", 204


init_db()

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG") == "1"
    app.run(host="0.0.0.0", port=5000, debug=debug)
