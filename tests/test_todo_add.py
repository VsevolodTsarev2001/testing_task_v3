import os
import tempfile
import importlib
from datetime import datetime, timedelta, timezone

#🇷🇺 Вспомогательная функция для загрузки приложения с временной БД
#🇪🇪 Abifunktsioon rakenduse laadimiseks ajutise andmebaasiga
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


#🇷🇺 Регистрация и вход пользователя
#🇪🇪 Kasutaja registreerimine ja sisselogimine
def _register_and_login(client, username="user2", password="qwerty2"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.get_json()["success"] is True
    a = client.post("/api/login", json={"username": username, "password": password})
    assert a.get_json()["success"] is True


#🇷🇺 Основной тест на создание, фильтрацию и сортировку To-Do задач
#🇪🇪 Põhitest To-Do ülesannete loomise, filtreerimise ja sortimise jaoks
def test_todo_create_and_list_filters_sort():
    app, client = _bootstrap_app()
    _register_and_login(client)

    # 🇷🇺 Генерируем даты с временной зоной (без DeprecationWarning)
    # 🇪🇪 Loome tähtajad koos ajatsooni arvestusega (ilma hoiatusteta)
    due1 = (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()
    due2 = (datetime.now(timezone.utc) + timedelta(days=5)).date().isoformat()

    #🇷🇺 Пустой заголовок — ошибка
    #🇪🇪 Tühi pealkiri — viga
    bad = client.post("/api/todos", json={"title": "", "description": "x"})
    assert bad.get_json()["success"] is False

    #🇷🇺 Создаём две задачи
    #🇪🇪 Loome kaks ülesannet
    t1 = client.post("/api/todos", json={
        "title": "Osta piim",
        "description": "2 pudelit",
        "priority": "high",
        "due_date": due1,
        "tags": "pood,koju"
    })
    assert t1.get_json()["success"] is True

    t2 = client.post("/api/todos", json={
        "title": "Kirjuta essee",
        "description": "Ajaloo teema",
        "priority": "low",
        "due_date": due2,
        "tags": "kool"
    })
    assert t2.get_json()["success"] is True

    #🇷🇺 Получаем список всех задач
    #🇪🇪 Hangime kõigi ülesannete nimekirja
    lst = client.get("/api/todos")
    data = lst.get_json()
    assert data["success"] is True
    todos = data["todos"]
    assert len(todos) == 2

    titles = {t["title"] for t in todos}
    assert {"Osta piim", "Kirjuta essee"} <= titles

    #🇷🇺 Поиск по ключевому слову
    #🇪🇪 Otsing märksõna järgi
    search = client.get("/api/todos?q=piim")
    sdata = search.get_json()
    assert sdata["success"] is True
    assert len(sdata["todos"]) == 1
    assert sdata["todos"][0]["title"] == "Osta piim"

    #🇷🇺 Фильтр по тегу
    #🇪🇪 Filtreerimine sildi järgi
    tag = client.get("/api/todos?tag=kool")
    tdata = tag.get_json()
    assert tdata["success"] is True
    assert len(tdata["todos"]) == 1
    assert tdata["todos"][0]["title"] == "Kirjuta essee"

    #🇷🇺 Проверка сортировки по дате выполнения (по возрастанию)
    #🇪🇪 Kontrollime tähtaegade järgi sortimist (kasvavalt)
    sorted_asc = client.get("/api/todos?sort_by=due_date&sort_dir=asc")
    asc_todos = sorted_asc.get_json()["todos"]
    assert asc_todos[0]["due_date"] <= asc_todos[-1]["due_date"]

    #🇷🇺 Обновляем задачу — отмечаем как выполненную
    #🇪🇪 Uuendame ülesannet — märgime lõpetatuks
    todo_id = todos[0]["id"]
    upd = client.put(f"/api/todos/{todo_id}", json={"completed": True, "tags": "done,koju"})
    assert upd.get_json()["success"] is True

    #🇷🇺 Проверяем, что статус обновился
    #🇪🇪 Kontrollime, et staatus oleks uuendatud
    after = client.get("/api/todos")
    again = {t["id"]: t for t in after.get_json()["todos"]}
    assert again[todo_id]["completed"] is True
    assert "done" in (again[todo_id]["tags"] or "")
