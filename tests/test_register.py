import os
import tempfile
import importlib

def test_login():
    #Teeme ajutise andmebaasi faili
    db = tempfile.NamedTemporaryFile(delete=False)
    db_path = db.name
    db.close
    os.environ["DB_PATH"] = db_path

    #Impordime enda rakenduse ja teema andmebaas
    app_module = importlib.import_module("app")
    importlib.reload(app_module)
    app = app_module.app
    app_module.init_db()
    app.testing = True
    client = app.test_client()

    r = client.post ("/api/register", json = {"username": "robin11111111111", "password": "qwerty"})
    assert r.get_json()["success"] is True

    a = client.post ("/api/login", json = {"username": "robin11111111111", "password": "qwerty"})
    assert a.get_json()["success"] is True

    b = client.post ("/api/login", json = {"username": "polekasutajat", "password": "valesalasona"})
    assert b.get_json()["success"] is False