def test_create_task_returns_201(client):
    response = client.post("/tasks", json={"title": "Write report"})

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["title"] == "Write report"
    assert body["status"] == "todo"


def test_invalid_status_is_rejected(client):
    response = client.post(
        "/tasks", json={"title": "Write report", "status": "invalid"}
    )

    assert response.status_code == 422


def test_blank_title_is_rejected(client):
    response = client.post("/tasks", json={"title": "   "})

    assert response.status_code == 422


def test_unknown_id_returns_404(client):
    assert client.get("/tasks/999").status_code == 404
    assert client.patch("/tasks/999", json={"status": "done"}).status_code == 404
    assert client.delete("/tasks/999").status_code == 404


def test_non_positive_id_is_rejected(client):
    response = client.get("/tasks/0")

    assert response.status_code == 422


def test_client_cannot_set_id(client):
    response = client.post("/tasks", json={"title": "Write report", "id": 999})

    assert response.status_code == 422


def test_patch_status_changes_only_status(client):
    created = client.post(
        "/tasks", json={"title": "Write report", "description": "Draft"}
    ).json()

    response = client.patch(f"/tasks/{created['id']}", json={"status": "done"})

    assert response.status_code == 200
    assert response.json() == {**created, "status": "done"}


def test_patch_null_title_is_rejected(client):
    created = client.post("/tasks", json={"title": "Write report"}).json()

    response = client.patch(f"/tasks/{created['id']}", json={"title": None})

    assert response.status_code == 422


def test_delete_then_get_returns_404(client):
    created = client.post("/tasks", json={"title": "Write report"}).json()

    assert client.delete(f"/tasks/{created['id']}").status_code == 204
    assert client.get(f"/tasks/{created['id']}").status_code == 404


def test_too_long_description_is_rejected(client):
    response = client.post(
        "/tasks", json={"title": "Write report", "description": "a" * 2001}
    )

    assert response.status_code == 422


def test_too_long_title_is_rejected(client):
    response = client.post("/tasks", json={"title": "a" * 201})

    assert response.status_code == 422
