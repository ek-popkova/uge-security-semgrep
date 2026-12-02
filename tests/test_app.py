# TP3 Part C - small tests of the application, run after the upgrade of the dependencies
import sqlite3
import pytest
import app as shop


@pytest.fixture
def client(tmp_path, monkeypatch):
    db = tmp_path / "shop.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE users(name TEXT, pwd TEXT)")
    con.execute("CREATE TABLE products(id INTEGER, name TEXT, price REAL)")
    con.execute("INSERT INTO products VALUES (1, 'pen', 1.5), (2, 'book', 12.0)")
    con.commit()
    con.close()
    monkeypatch.setattr(shop, "DB", str(db))
    return shop.app.test_client()


def test_health(client):
    assert client.get("/health").data == b"ok"


def test_search(client):
    assert client.get("/products?q=pen").get_json() == [{"id": 1, "name": "pen", "price": 1.5}]


def test_sql_injection_does_not_work(client):
    # with the old f-string this returned every product
    assert client.get("/products?q=' OR '1'='1").get_json() == []


def test_password_is_not_md5(client):
    assert client.post("/register", data={"user": "alice", "password": "azerty"}).data == b"ok"
    pwd = sqlite3.connect(shop.DB).execute("SELECT pwd FROM users").fetchone()[0]
    assert pwd.startswith("scrypt:") and "azerty" not in pwd
