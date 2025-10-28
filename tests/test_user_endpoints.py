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

def _register_and_login(client, username="userx", password="qwertyX"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True

# 🇷🇺 Тестируем /api/user, смену ника, экспорт/импорт, активити, удаление аккаунта и 401-кейсы
# 🇪🇪 Testime /api/user, kasutajanime vahetust, ekspordi/importi, aktiivsust, konto kustutamist ja autoriseerimata juhtumeid
def test_user_flow_and_unauthorized():
    app, client = _bootstrap_app()

    # --- 🇷🇺 Без логина: доступ запрещён ---
    # --- 🇪🇪 Ilma sisselogimata: keelatud ---
    for url in ("/api/user", "/api/todos", "/api/export", "/api/activity"):
        js = client.get(url).get_json()
        assert js["success"] is False

    # 🇷🇺 Регистрируем и логинимся
    # 🇪🇪 Registreerime ja logime sisse
    _register_and_login(client, "userx", "qwertyX")

    # 🇷🇺 /api/user → вернёт id и username
    # 🇪🇪 /api/user → tagastab id ja kasutajanime
    u = client.get("/api/user").get_json()
    assert u["success"] is True and u["user"]["username"] == "userx"

    # 🇷🇺 Профиль: смена имени (успешно)
    # 🇪🇪 Profiil: nime muutmine (edukas)
    ch = client.post("/api/user/profile", json={"username": "newname"}).get_json()
    assert ch["success"] is True
    u2 = client.get("/api/user").get_json()
    assert u2["user"]["username"] == "newname"

    # 🇷🇺 Попытка занять имя, которое уже используется — в той же БД!
    # 🇪🇪 Proov võtta juba kasutusel olev nimi — samas andmebaasis!
    #   Регистрируем "taken" в том же клиенте/БД (register не меняет текущую сессию)
    reg_taken = client.post("/api/register", json={"username": "taken", "password": "pass123"}).get_json()
    assert reg_taken["success"] is True
    #   Пытаемся переименоваться в "taken"
    clash = client.post("/api/user/profile", json={"username": "taken"}).get_json()
    assert clash["success"] is False

    # 🇷🇺 Создадим пару задач, проверим экспорт
    # 🇪🇪 Loome paar ülesannet, kontrollime eksporti
    client.post("/api/todos", json={"title": "Task1", "description": "d1"})
    client.post("/api/todos", json={"title": "Task2", "description": "d2"})
    exp = client.get("/api/export").get_json()
    assert exp["success"] is True and len(exp["items"]) == 2

    # 🇷🇺 Импорт ещё одной записи
    # 🇪🇪 Impordime veel ühe kirje
    imp = client.post("/api/import", json={"items": [
        {"title": "Imported", "description": "via test", "priority": "high", "completed": False, "tags": "x"}
    ]}).get_json()
    assert imp["success"] is True

    todos = client.get("/api/todos").get_json()["todos"]
    assert {t["title"] for t in todos} >= {"Task1", "Task2", "Imported"}

    # 🇷🇺 Активности должны существовать (login/create/import/...)
    # 🇪🇪 Aktiivsused peaksid olemas olema (login/create/import/...)
    act = client.get("/api/activity").get_json()
    assert act["success"] is True and len(act["logs"]) >= 2

    # 🇷🇺 Удаление аккаунта полностью
    # 🇪🇪 Kustutame konto täielikult
    delacc = client.delete("/api/user").get_json()
    assert delacc["success"] is True

    # 🇷🇺 После удаления любые защищенные эндпоинты → success=False
    # 🇪🇪 Pärast kustutamist kaitstud endpointid → success=False
    for url in ("/api/user", "/api/todos", "/api/export", "/api/activity"):
        js2 = client.get(url).get_json()
        assert js2["success"] is False
