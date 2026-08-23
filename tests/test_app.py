from app import app


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_create_list_and_delete_todo():
    client = app.test_client()

    create_response = client.post("/todos", json={"title": "Write CI pipeline"})
    assert create_response.status_code == 201
    todo_id = create_response.get_json()["id"]

    list_response = client.get("/todos")
    assert list_response.status_code == 200
    titles = [t["title"] for t in list_response.get_json()]
    assert "Write CI pipeline" in titles

    delete_response = client.delete(f"/todos/{todo_id}")
    assert delete_response.status_code == 204


def test_create_todo_without_title_fails():
    client = app.test_client()
    response = client.post("/todos", json={})
    assert response.status_code == 400
