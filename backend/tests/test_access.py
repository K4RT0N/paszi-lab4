from uuid import uuid4

import pytest

PASSWORD = "TestPass42!"


@pytest.fixture
def scenario(client_and_db):
    client, _db = client_and_db
    owner, recipient, outsider = [f"test_{uuid4().hex[:16]}" for _ in range(3)]
    for login in (owner, recipient, outsider):
        response = client.post("/api/register", json={"login": login, "password": PASSWORD})
        assert response.status_code == 201
    sign_in(client, owner)
    response = client.post("/api/resources", json={"content": "Текст владельца"})
    assert response.status_code == 201
    path = f"/api/resources/{response.json()['id']}"
    return client, path, owner, recipient, outsider


def sign_in(client, login):
    assert client.post("/api/login", json={"login": login, "password": PASSWORD}).status_code == 200


def save_permissions(client, path, recipient, **permissions):
    return client.put(path + "/permissions", json={"login": recipient, **permissions})


def test_owner_can_grant_individual_permissions(scenario):
    client, path, owner, recipient, _outsider = scenario
    assert save_permissions(client, path, recipient, can_read=True).status_code == 200

    sign_in(client, recipient)
    assert client.get(path).json() == {"content": "Текст владельца"}
    assert client.put(path, json={"content": "Новый текст"}).status_code == 403
    assert client.delete(path).status_code == 403

    sign_in(client, owner)
    assert save_permissions(client, path, recipient, can_update=True, can_delete=True).status_code == 200
    sign_in(client, recipient)
    assert client.get(path).status_code == 403
    assert client.put(path, json={"content": "Новый текст"}).status_code == 200

    sign_in(client, owner)
    assert client.get(path).json() == {"content": "Новый текст"}
    sign_in(client, recipient)
    assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404


def test_user_without_permission_is_denied(scenario):
    client, path, owner, recipient, outsider = scenario
    assert save_permissions(client, path, recipient, can_read=True).status_code == 200
    assert client.post("/api/logout").status_code == 200
    assert client.get(path).status_code == 401

    sign_in(client, outsider)
    assert client.get(path).status_code == 403
    assert client.put(path, json={"content": "Чужой текст"}).status_code == 403
    assert client.delete(path).status_code == 403
    assert save_permissions(client, path, outsider, can_read=True).status_code == 403

    sign_in(client, recipient)
    assert save_permissions(client, path, outsider, can_read=True).status_code == 403
    sign_in(client, owner)
    assert save_permissions(client, path, recipient).status_code == 200
    sign_in(client, recipient)
    assert client.get(path).status_code == 403
