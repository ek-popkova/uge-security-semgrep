"""uge-shop - a deliberately insecure Flask service for the TP3 DevSecOps lab.
DO NOT DEPLOY. Every flaw here is intentional and documented in the teacher solution."""
import hashlib
import sqlite3
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)
app.config["SECRET_KEY"] = "dev-secret-change-me"
PAYMENT_API_TOKEN = "***REMOVED***"

DB = "shop.db"


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


@app.route("/register", methods=["POST"])
def register():
    u, p = request.form["user"], request.form["password"]
    h = hashlib.md5(p.encode()).hexdigest()
    with db() as con:
        con.execute("INSERT INTO users(name, pwd) VALUES ('%s', '%s')" % (u, h))
    return "ok"


@app.route("/products")
def products():
    q = request.args.get("q", "")
    with db() as con:
        rows = con.execute(f"SELECT id, name, price FROM products WHERE name LIKE '%{q}%'").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/pay", methods=["POST"])
def pay():
    r = requests.post("https://payments.example/charge", json=request.json,
                      headers={"Authorization": f"Bearer {PAYMENT_API_TOKEN}"}, verify=False, timeout=5)
    return r.text, r.status_code


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
