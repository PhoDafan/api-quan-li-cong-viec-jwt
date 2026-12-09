from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


def _email() -> str:
    return f"tasks-{uuid4().hex}@example.com"


def _register_and_login(client: TestClient) -> dict[str, str]:
    email = _email()
    password = "matkhau123"
    created = client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    assert created.status_code == 201
    token = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def owner(client: TestClient):
    return _register_and_login(client)


def test_tasks_require_login(client: TestClient):
    assert client.get("/tasks").status_code == 401
    assert client.post("/tasks", json={"title": "Việc A"}).status_code == 401
    assert client.get("/tasks/1").status_code == 401
    assert client.patch("/tasks/1", json={"title": "Sửa"}).status_code == 401
    assert client.delete("/tasks/1").status_code == 401


def test_create_list_and_hide_owner_id(client: TestClient, owner):
    created = client.post(
        "/tasks",
        headers=owner,
        json={
            "title": "Làm báo cáo",
            "description": "Bản nháp",
            "priority": "high",
            "due_date": "2026-12-20",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["title"] == "Làm báo cáo"
    assert body["status"] == "todo"
    assert body["priority"] == "high"
    assert "owner_id" not in body
    assert "hashed_password" not in body

    listed = client.get("/tasks", headers=owner)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert len(listed.json()["items"]) == 1
    assert listed.json()["page"] == 1
    assert listed.json()["page_size"] == 10
    assert listed.json()["items"][0]["id"] == body["id"]
    assert "owner_id" not in listed.json()["items"][0]


def test_user_cannot_see_or_change_someone_elses_task(
    client: TestClient, owner
):
    other_headers = _register_and_login(client)
    created = client.post(
        "/tasks",
        headers=other_headers,
        json={"title": "Việc riêng"},
    )
    task_id = created.json()["id"]

    assert client.get("/tasks", headers=owner).json()["items"] == []
    missing = client.get("/tasks/999999", headers=owner)
    foreign = client.get(f"/tasks/{task_id}", headers=owner)
    assert missing.status_code == 404
    assert foreign.status_code == 404
    assert missing.json() == foreign.json()

    assert (
        client.patch(
            f"/tasks/{task_id}",
            headers=owner,
            json={"title": "Chiếm việc"},
        ).status_code
        == 404
    )
    assert client.delete(f"/tasks/{task_id}", headers=owner).status_code == 404
    assert client.get(f"/tasks/{task_id}", headers=other_headers).status_code == 200

def test_list_filters_sorts_and_paginates(client: TestClient, owner):
    tasks = [
        {
            "title": "Báo cáo tuần",
            "status": "doing",
            "priority": "high",
            "due_date": "2026-12-10",
        },
        {
            "title": "Báo cáo tháng",
            "status": "doing",
            "priority": "low",
            "due_date": "2026-12-05",
        },
        {
            "title": "Gọi khách hàng",
            "status": "todo",
            "priority": "medium",
            "due_date": "2026-12-15",
        },
    ]
    for task in tasks:
        response = client.post("/tasks", headers=owner, json=task)
        assert response.status_code == 201

    params = {
        "status": "doing",
        "search": "báo cáo",
        "due_before": "2026-12-10",
        "sort_by": "due_date",
        "order": "asc",
        "page_size": 1,
    }
    first_page = client.get("/tasks", headers=owner, params=params)
    assert first_page.status_code == 200
    assert first_page.json()["total"] == 2
    assert first_page.json()["page"] == 1
    assert first_page.json()["page_size"] == 1
    assert [task["title"] for task in first_page.json()["items"]] == [
        "Báo cáo tháng"
    ]

    low_priority = client.get(
        "/tasks",
        headers=owner,
        params={"priority": "low"},
    )
    assert [task["title"] for task in low_priority.json()["items"]] == [
        "Báo cáo tháng"
    ]

    params["page"] = 2
    second_page = client.get("/tasks", headers=owner, params=params)
    assert [task["title"] for task in second_page.json()["items"]] == [
        "Báo cáo tuần"
    ]

    priority_order = client.get(
        "/tasks",
        headers=owner,
        params={"sort_by": "priority", "order": "asc"},
    )
    assert [
        task["priority"] for task in priority_order.json()["items"]
    ] == ["low", "medium", "high"]


@pytest.mark.parametrize(
    "params",
    [
        {"status": "invalid"},
        {"priority": "urgent"},
        {"due_before": "not-a-date"},
        {"sort_by": "title"},
        {"order": "forward"},
        {"page": 0},
        {"page_size": 51},
    ],
)
def test_list_rejects_invalid_query_values(client: TestClient, owner, params):
    response = client.get("/tasks", headers=owner, params=params)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == next(iter(params))
    assert response.json()["detail"][0]["msg"]


def test_patch_updates_only_sent_fields_and_updated_at(
    client: TestClient, owner
):
    created = client.post(
        "/tasks",
        headers=owner,
        json={"title": "Ban đầu", "description": "Giữ lại", "priority": "low"},
    )
    task_id = created.json()["id"]
    before = created.json()["updated_at"]

    updated = client.patch(
        f"/tasks/{task_id}",
        headers=owner,
        json={"title": "Đã sửa", "status": "doing"},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "Đã sửa"
    assert body["status"] == "doing"
    assert body["description"] == "Giữ lại"
    assert body["priority"] == "low"
    assert body["updated_at"] != before
    assert "owner_id" not in body


def test_delete_returns_204_and_task_is_gone(client: TestClient, owner):
    created = client.post("/tasks", headers=owner, json={"title": "Xóa tôi"})
    task_id = created.json()["id"]

    deleted = client.delete(f"/tasks/{task_id}", headers=owner)
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/tasks/{task_id}", headers=owner).status_code == 404
