import os
import tempfile
import importlib

# 🇷🇺 Бутстрап Flask-приложения с временной БД
# 🇪🇪 Flask-rakenduse käivitamine ajutise andmebaasiga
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

# 🇷🇺 Регистрация и логин
# 🇪🇪 Registreerimine ja sisselogimine
def _register_and_login(client, username="sorter", password="qwerty1"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True

def _mk(client, **kw):
    # 🇷🇺 Упрощённый помощник для создания задачи
    # 🇪🇪 Lihtsustatud abifunktsioon ülesande loomiseks
    res = client.post("/api/todos", json=kw)
    assert res.get_json()["success"] is True

def _todos(client, **query):
    # 🇷🇺 Получить список задач с учетом query-параметров
    # 🇪🇪 Hangi ülesannete nimekiri päringu parameetritega
    q = "&".join(f"{k}={v}" for k, v in query.items())
    res = client.get(f"/api/todos?{q}" if q else "/api/todos")
    js = res.get_json()
    assert js["success"] is True
    return js["todos"]

def _titles_from(todos):
    return [t["title"] for t in todos]

# 🇷🇺 Проверяем сортировку по разным полям (с учётом, что completed задаётся через PUT)
# 🇪🇪 Kontrollime sortimist erinevate väljade järgi (arvestades, et completed seatakse PUT-iga)
def test_sort_by_various_fields():
    app, client = _bootstrap_app()
    _register_and_login(client)

    # 🇷🇺 Создаём 3 задачи (все будут completed=False, т.к. POST это поле игнорирует)
    # 🇪🇪 Loome 3 ülesannet (kõik completed=False, sest POST ignoreerib seda välja)
    _mk(client, title="A-task", description="desc", priority="high",   due_date="2025-12-10", tags="x")
    _mk(client, title="C-task", description="desc", priority="medium", due_date="2025-12-01", tags="y")
    _mk(client, title="B-task", description="desc", priority="low",    due_date="2025-12-05", tags="z")

    # 🇷🇺 Помечаем "C-task" как выполненную через PUT
    # 🇪🇪 Märgime "C-task" lõpetatuks PUT-iga
    current = _todos(client)
    c_task_id = next(t["id"] for t in current if t["title"] == "C-task")
    upd = client.put(f"/api/todos/{c_task_id}", json={"completed": True})
    assert upd.get_json()["success"] is True

    # title ASC → A, B, C
    asc_by_title = _titles_from(_todos(client, sort_by="title", sort_dir="asc"))
    assert asc_by_title == ["A-task", "B-task", "C-task"]
    # title DESC → C, B, A
    desc_by_title = _titles_from(_todos(client, sort_by="title", sort_dir="desc"))
    assert desc_by_title == ["C-task", "B-task", "A-task"]

    # due_date ASC → 01, 05, 10
    asc_by_due = _titles_from(_todos(client, sort_by="due_date", sort_dir="asc"))
    assert asc_by_due == ["C-task", "B-task", "A-task"]
    # due_date DESC → 10, 05, 01
    desc_by_due = _titles_from(_todos(client, sort_by="due_date", sort_dir="desc"))
    assert desc_by_due == ["A-task", "B-task", "C-task"]

    # completed ASC → все False перед True (монотонно неубывающе)
    # 🇪🇪 completed ASC → kõik False enne True (monotoonselt kasvav)
    asc_completed_todos = _todos(client, sort_by="completed", sort_dir="asc")
    flags = [bool(t["completed"]) for t in asc_completed_todos]
    assert flags == sorted(flags)             # [False, False, True]
    assert flags.count(True) == 1             # ровно один True
