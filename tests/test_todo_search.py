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

def _register_and_login(client, username="searcher", password="qwerty3"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True

def _mk(client, **kw):
    res = client.post("/api/todos", json=kw)
    assert res.get_json()["success"] is True

# 🇷🇺 Поиск по полям title/description (q)
# 🇪🇪 Otsing väljadest title/description (q)
def test_search_in_title_and_description():
    app, client = _bootstrap_app()
    _register_and_login(client)

    _mk(client, title="Write essay",      description="history topic",     tags="school")
    _mk(client, title="Fix bicycle",      description="change chain",      tags="home")
    _mk(client, title="Grocery shopping", description="buy milk and eggs", tags="market")

    # 🇷🇺 Ищем по слову 'milk' → должна найтись одна задача по description
    # 🇪🇪 Otsime sõna 'milk' → peab leidma ühe ülesande description'i alusel
    r1 = client.get("/api/todos?q=milk").get_json()
    assert r1["success"] is True
    assert [t["title"] for t in r1["todos"]] == ["Grocery shopping"]

    # 🇷🇺 Ищем по слову 'essay' → найдёт по title
    # 🇪🇪 Otsime 'essay' → leiab pealkirja järgi
    r2 = client.get("/api/todos?q=essay").get_json()
    assert r2["success"] is True
    assert [t["title"] for t in r2["todos"]] == ["Write essay"]

    # 🇷🇺 Ищем по слову, которого нет
    # 🇪🇪 Otsime sõna, mida pole
    r3 = client.get("/api/todos?q=unicorn").get_json()
    assert r3["success"] is True
    assert r3["todos"] == []

    # 🇷🇺 Поиск + сортировка: q=write, sort_by=title desc
    # 🇪🇪 Otsing + sorteerimine: q=write, sort_by=title desc
    _mk(client, title="Write report", description="science", tags="school")
    r4 = client.get("/api/todos?q=write&sort_by=title&sort_dir=desc").get_json()
    assert r4["success"] is True
    assert [t["title"] for t in r4["todos"]] == ["Write report", "Write essay"]
