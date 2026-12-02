"""uge-shop - a deliberately insecure Flask service for the TP3 DevSecOps lab.
TP3: the flaws found by Semgrep are fixed (secrets from the environment, parameterised SQL,
salted password hash, TLS verification on, no debug mode)."""
import os
import sqlite3
import requests
from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash


def read_secret(name):
    """Read a secret from a file (Kubernetes secret mounted as a file) or from an environment variable."""
    path = os.environ.get(name + "_FILE")
    if path:
        with open(path) as f:
            return f.read().strip()
    return os.environ.get(name, "")


app = Flask(__name__)
app.config["SECRET_KEY"] = read_secret("FLASK_SECRET_KEY")
PAYMENT_API_TOKEN = read_secret("PAYMENT_API_TOKEN")

DB = os.environ.get("DB_PATH", "shop.db")


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


@app.route("/health")
def health():
    return "ok"


@app.route("/register", methods=["POST"])
def register():
    u, p = request.form["user"], request.form["password"]
    h = generate_password_hash(p)  # scrypt with a random salt
    with db() as con:
        con.execute("INSERT INTO users(name, pwd) VALUES (?, ?)", (u, h))
    return "ok"


@app.route("/products")
def products():
    q = request.args.get("q", "")
    with db() as con:
        rows = con.execute("SELECT id, name, price FROM products WHERE name LIKE ?", (f"%{q}%",)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/pay", methods=["POST"])
def pay():
    r = requests.post("https://payments.example/charge", json=request.json,
                      headers={"Authorization": f"Bearer {PAYMENT_API_TOKEN}"}, timeout=5)
    return r.text, r.status_code


if __name__ == "__main__":
    # only for local tests, in the container the app runs with gunicorn
    app.run(host="127.0.0.1", port=5000)
