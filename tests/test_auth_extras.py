import os
import tempfile
import importlib

# 🇷🇺 Бутстрап приложения с временной БД
# 🇪🇪 Rakenduse käivitus ajutise andmebaasiga
def _bootstrap_app():
    db = tempfile.NamedTemporaryFile(delete=False)
    os.environ["DB_PATH"] = db.name
    db.close()

    app_module = importlib.import_module("app")
    importlib.reload(app_module)
    app = app_module.app
    app_module.init_db()
    app.testing = True
    return app_module, app, app.test_client()


# 🇷🇺 Вспомогательная регистрация
# 🇪🇪 Abifunktsioon registreerimiseks
def _register(client, username, password):
    r = client.post("/api/register", json={"username": username, "password": password})
    return r.get_json()


# 🇷🇺 Вспомогательный логин
# 🇪🇪 Abifunktsioon sisselogimiseks
def _login(client, username, password):
    r = client.post("/api/login", json={"username": username, "password": password})
    return r.get_json()


# 1) 🇷🇺 Регистрация: пропущенные поля / слишком короткий пароль
#    🇪🇪 Registreerimine: puuduolevad väljad / liiga lühike parool
def test_register_missing_and_short_password():
    app_module, app, client = _bootstrap_app()

    # Нет username
    j1 = client.post("/api/register", json={"password": "qwerty"}).get_json()
    assert j1["success"] is False

    # Нет password
    j2 = client.post("/api/register", json={"username": "no-pass"}).get_json()
    assert j2["success"] is False

    # Пароль < 6
    j3 = client.post("/api/register", json={"username": "shorty", "password": "123"}).get_json()
    assert j3["success"] is False


# 2) 🇷🇺 Регистрация: дубликат логина
#    🇪🇪 Registreerimine: duplikaatkasutajanimi
def test_register_duplicate_username():
    app_module, app, client = _bootstrap_app()

    ok = _register(client, "robin_dup", "qwerty")
    assert ok["success"] is True

    dup = _register(client, "robin_dup", "another")
    assert dup["success"] is False  # "Kasutajanimi on juba kasutusel"


# 3) 🇷🇺 Логин: пропущенные поля / неверный пароль / чувствительность к регистру
#    🇪🇪 Sisselogimine: puudu väljad / vale parool / tõstutundlikkus
def test_login_edge_cases_and_case_sensitivity():
    app_module, app, client = _bootstrap_app()

    _register(client, "CaseUser", "qwerty")

    # Пропущенные поля
    a1 = client.post("/api/login", json={"username": "CaseUser"}).get_json()
    a2 = client.post("/api/login", json={"password": "qwerty"}).get_json()
    assert a1["success"] is False and a2["success"] is False

    # Неверный пароль
    bad = _login(client, "CaseUser", "wrong")
    assert bad["success"] is False

    # Чувствительность к регистру (текущая реализация — чувствительна)
    upper = _login(client, "caseuser", "qwerty")
    assert upper["success"] is False

    # Корректный логин
    good = _login(client, "CaseUser", "qwerty")
    assert good["success"] is True


# 4) 🇷🇺 Доступ к защищённым эндпоинтам до/после логина/логаута
#    🇪🇪 Kaitstud endpointide ligipääs enne/pärast sisselogimist ja väljalogimist
def test_protected_endpoints_require_auth_and_logout_clears_session():
    app_module, app, client = _bootstrap_app()

    # До логина запрещено
    for url in ("/api/user", "/api/todos", "/api/export", "/api/activity"):
        js = client.get(url).get_json()
        assert js["success"] is False

    # Логин
    _register(client, "alice", "qwerty")
    lg = _login(client, "alice", "qwerty")
    assert lg["success"] is True

    # После логина доступ открыт
    u = client.get("/api/user").get_json()
    assert u["success"] is True and u["user"]["username"] == "alice"

    # Логаут
    out = client.post("/api/logout").get_json()
    assert out["success"] is True

    # После логаута снова запрещено
    for url in ("/api/user", "/api/todos", "/api/export", "/api/activity"):
        js2 = client.get(url).get_json()
        assert js2["success"] is False


# 5) 🇷🇺 Повторный логин и стабильность сессии
#    🇪🇪 Korduv sisselogimine ja seansi stabiilsus
def test_relogin_keeps_session_valid():
    app_module, app, client = _bootstrap_app()

    _register(client, "bob", "qwerty")
    assert _login(client, "bob", "qwerty")["success"] is True
    # Повторный логин (ничего плохого не случается)
    assert _login(client, "bob", "qwerty")["success"] is True

    # Доступ к /api/user валиден
    me = client.get("/api/user").get_json()
    assert me["success"] is True and me["user"]["username"] == "bob"


# 6) 🇷🇺 “Странные” имена (юникод, кавычки) — не ломают регистрацию/логин
#    🇪🇪 “Veidrad” kasutajanimed (Unicode, jutumärgid) — ei riku registreerimist/sisselogimist
def test_weird_usernames_allowed_and_safe():
    app_module, app, client = _bootstrap_app()

    weird = "用户'\"🙂"
    ok = _register(client, weird, "qwerty")
    assert ok["success"] is True

    lg = _login(client, weird, "qwerty")
    assert lg["success"] is True

    # Дополнительно убедимся, что /api/user показывает именно этот username
    me = client.get("/api/user").get_json()
    assert me["success"] is True and me["user"]["username"] == weird


# 7) 🇷🇺 Проверяем, что пароль хранится в виде хеша (не в открытом виде)
#    🇪🇺 Kontrollime, et parool salvestatakse räsi kujul (mitte selges tekstis)
def test_password_is_hashed_in_db():
    app_module, app, client = _bootstrap_app()

    username = "hashcheck"
    password = "qwerty"
    _register(client, username, password)

    # Достаём запись напрямую из БД (используем app_module.get_conn())
    conn = app_module.get_conn()
    cur = conn.cursor()
    cur.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = cur.fetchone()
    conn.close()

    assert row is not None
    stored_hash = row[0]
    # WerkZeug по умолчанию даёт префикс 'pbkdf2:sha256:' — проверим, что это не голый пароль
    assert stored_hash != password
    assert "pbkdf2" in stored_hash
