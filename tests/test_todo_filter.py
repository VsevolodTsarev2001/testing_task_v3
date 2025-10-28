import os
import tempfile
import importlib

# 🇷🇺 Бутстрап
# 🇪🇪 Käivitus
def _bootstrap_app():
    db = tempfile.NamedTemporaryFile(delete=False)
    os.environ["DB_PATH"] = db.name
    db.close()
    app_module = importlib.import_module("app")
    importlib.reload(app_module)
    app = app_module.app
    app_module.init_db()
    app.testing = True
    return app, app.test_client()

def _register_and_login(client, username="filterer", password="qwerty2"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True

def _mk(client, **kw):
    res = client.post("/api/todos", json=kw)
    assert res.get_json()["success"] is True

# 🇷🇺 Проверяем фильтрацию по тегам и комбинацию с поиском
# 🇪🇪 Kontrollime filtreerimist siltide järgi ja koos otsinguga
def test_filter_by_tag_and_combined_with_search():
    app, client = _bootstrap_app()
    _register_and_login(client)

    _mk(client, title="Math homework", description="algebra",  tags="school,home",   priority="high")
    _mk(client, title="Buy milk",      description="grocery",  tags="home,market",   priority="low")
    _mk(client, title="Pay invoice",   description="finance",  tags="work,urgent",   priority="medium")
    _mk(client, title="Clean room",    description="weekend",  tags="",              priority="low")

    # 🇷🇺 Фильтр по тегу: tag=home → две задачи
    # 🇪🇪 Sildi järgi: tag=home → kaks ülesannet
    resp = client.get("/api/todos?tag=home").get_json()
    assert resp["success"] is True
    titles = {t["title"] for t in resp["todos"]}
    assert titles == {"Math homework", "Buy milk"}

    # 🇷🇺 Пустой тег — ничего не фильтрует (вернутся все)
    # 🇪🇪 Tühi silt — ei filtreeri (tulevad kõik)
    all_resp = client.get("/api/todos?tag=").get_json()
    assert all_resp["success"] is True
    assert len(all_resp["todos"]) == 4

    # 🇷🇺 Комбинация: tag=home и q=milk → только "Buy milk"
    # 🇪🇪 Kombinatsioon: tag=home ja q=milk → ainult "Buy milk"
    combo = client.get("/api/todos?tag=home&q=milk").get_json()
    assert combo["success"] is True
    assert [t["title"] for t in combo["todos"]] == ["Buy milk"]
