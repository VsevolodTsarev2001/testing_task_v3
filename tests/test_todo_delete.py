import os
import tempfile
import importlib

#🇷🇺 Функция для запуска приложения с временной базой данных
#🇪🇪 Funktsioon rakenduse käivitamiseks ajutise andmebaasiga
def _bootstrap_app():
    db = tempfile.NamedTemporaryFile(delete=False)
    os.environ["DB_PATH"] = db.name
    db.close()

    #🇷🇺 Импортируем и инициализируем приложение Flask
    #🇪🇪 Impordime ja initsialiseerime Flask-rakenduse
    app_module = importlib.import_module("app")
    importlib.reload(app_module)
    app = app_module.app
    app_module.init_db()
    app.testing = True
    return app, app.test_client()


#🇷🇺 Регистрация и вход пользователя
#🇪🇪 Kasutaja registreerimine ja sisselogimine
def _register_and_login(client, username="user3", password="qwerty3"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True


#🇷🇺 Тест проверки удаления задач (в том числе повторного)
#🇪🇪 Test ülesannete kustutamise kontrollimiseks (ka topeltkustutamine)
def test_todo_delete_flow_and_idempotency():
    app, client = _bootstrap_app()
    _register_and_login(client)

    #🇷🇺 Создаём 2 задачи
    #🇪🇪 Loome kaks ülesannet
    for title in ("Task A", "Task B"):
        res = client.post("/api/todos", json={"title": title, "description": "", "priority": "medium"})
        assert res.get_json()["success"] is True

    #🇷🇺 Получаем список задач и выбираем первую
    #🇪🇪 Hangime ülesannete nimekirja ja valime esimese
    lst = client.get("/api/todos")
    data = lst.get_json()
    assert data["success"] is True
    todos = data["todos"]
    assert len(todos) == 2
    victim_id = todos[0]["id"]

    #🇷🇺 Удаляем первую задачу
    #🇪🇪 Kustutame esimese ülesande
    d = client.delete(f"/api/todos/{victim_id}")
    assert d.get_json()["success"] is True

    #🇷🇺 Проверяем, что осталась только одна задача
    #🇪🇪 Kontrollime, et alles on vaid üks ülesanne
    after = client.get("/api/todos").get_json()["todos"]
    assert len(after) == 1
    assert all(t["id"] != victim_id for t in after)

    #🇷🇺 Повторная попытка удалить ту же задачу — ожидается ошибка
    #🇪🇪 Sama ülesande uuesti kustutamine — peab tagastama vea
    d2 = client.delete(f"/api/todos/{victim_id}")
    assert d2.get_json()["success"] is False

    #🇷🇺 Удаляем оставшуюся задачу — список должен стать пустым
    #🇪🇪 Kustutame viimase ülesande — nimekiri peab tühjaks jääma
    last_id = after[0]["id"]
    d3 = client.delete(f"/api/todos/{last_id}")
    assert d3.get_json()["success"] is True

    #🇷🇺 Проверяем, что задач больше нет
    #🇪🇪 Kontrollime, et ühtegi ülesannet enam pole
    empty = client.get("/api/todos").get_json()["todos"]
    assert empty == []
