import os
import tempfile
import importlib

# 🇷🇺 Функция для инициализации приложения с временной базой данных
# 🇪🇪 Funktsioon rakenduse käivitamiseks ajutise andmebaasiga
def _bootstrap_app():
    # 🇷🇺 Создаём временный файл для SQLite и указываем путь через переменную окружения
    # 🇪🇪 Loome ajutise SQLite-faili ja määrame tee keskkonnamuutujas
    db = tempfile.NamedTemporaryFile(delete=False)
    os.environ["DB_PATH"] = db.name
    db.close()

    # 🇷🇺 Импортируем приложение и инициализируем базу
    # 🇪🇪 Impordime rakenduse ja initsialiseerime andmebaasi
    app_module = importlib.import_module("app")
    importlib.reload(app_module)
    app = app_module.app
    app_module.init_db()
    app.testing = True
    return app, app.test_client()


# 🇷🇺 Регистрация и авторизация пользователя
# 🇪🇪 Kasutaja registreerimine ja sisselogimine
def _register_and_login(client, username="user1", password="qwerty1"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True


# 🇷🇺 Тест на смену пароля пользователя
# 🇪🇪 Test kasutaja parooli muutmise kohta
def test_password_change_flow():
    app, client = _bootstrap_app()

    #🇷🇺 Регистрируем и входим под пользователем
    #🇪🇪 Registreerime ja logime sisse kasutajana
    _register_and_login(client, "robin", "qwerty123")

    #🇷🇺 Пытаемся сменить пароль с неправильным старым паролем
    #🇪🇪 Proovime parooli muuta vale vana parooliga
    bad = client.post("/api/change-password", json={"old_password": "wrong", "new_password": "newpass1"})
    assert bad.get_json()["success"] is False

    #🇷🇺 Пробуем задать слишком короткий новый пароль
    #🇪🇪 Uus parool on liiga lühike
    short = client.post("/api/change-password", json={"old_password": "qwerty123", "new_password": "123"})
    assert short.get_json()["success"] is False

    #🇷🇺 Успешная смена пароля
    #🇪🇪 Edukas parooli muutmine
    ok = client.post("/api/change-password", json={"old_password": "qwerty123", "new_password": "newpass1"})
    assert ok.get_json()["success"] is True

    #🇷🇺 Выходим из аккаунта
    #🇪🇪 Logime kasutaja välja
    out = client.post("/api/logout")
    assert out.get_json()["success"] is True

    #🇷🇺 Проверяем, что старый пароль больше не работает
    #🇪🇪 Kontrollime, et vana parool enam ei tööta
    old_login = client.post("/api/login", json={"username": "robin", "password": "qwerty123"})
    assert old_login.get_json()["success"] is False

    #🇷🇺 Проверяем вход с новым паролем — должно сработать
    #🇪🇪 Kontrollime uut parooli — peaks sisse logima
    new_login = client.post("/api/login", json={"username": "robin", "password": "newpass1"})
    assert new_login.get_json()["success"] is True
