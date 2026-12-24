import uuid


def test_no_token_is_rejected(client):
    for path in ("/auth/me", "/profile", "/tasks/", "/goals/"):
        assert client.get(path).status_code == 401


def test_bad_and_expired_tokens_are_rejected(client, login):
    assert client.get("/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401
    assert client.get("/auth/me", headers=login(expires_in=-60)).status_code == 401


def test_current_user(client, login):
    user_id = uuid.uuid4()
    response = client.get("/auth/me", headers=login(user_id))
    assert response.json() == {"id": str(user_id)}


def test_profile_defaults_and_update(client, login):
    headers = login(uuid.uuid4())
    assert client.get("/profile", headers=headers).json() == {
        "name": "", "yearly_goal": "", "dark": False, "study_hours": 3.0, "study_start": "17:00"}

    changes = {"name": " Arnav ", "yearly_goal": "Ship DayForge", "dark": True}
    body = client.put("/profile", json=changes, headers=headers).json()
    assert (body["name"], body["yearly_goal"], body["dark"]) == ("Arnav", "Ship DayForge", True)

    client.put("/profile", json={"yearly_goal": "Get an internship"}, headers=headers)
    goals = client.get("/goals/", headers=headers).json()
    assert [g["title"] for g in goals] == ["Get an internship"]


def test_profile_validation(client, login):
    headers = login()
    for body in ({"study_hours": 0}, {"study_start": "25:00"}, {"name": None}, {"user_id": "x"}):
        assert client.put("/profile", json=body, headers=headers).status_code == 422


def test_users_cannot_see_each_other(client, login):
    first, second = login(uuid.uuid4()), login(uuid.uuid4())
    client.put("/profile", json={"name": "A", "yearly_goal": "Private"}, headers=first)
    task = client.post("/tasks/", json={"title": "Secret"}, headers=first).json()

    assert client.get("/profile", headers=second).json()["yearly_goal"] == ""
    assert client.get("/tasks/", headers=second).json() == []
    assert client.get(f"/tasks/{task['id']}", headers=second).status_code == 404


def test_cors_allows_only_the_frontend(client):
    def preflight(origin):
        return client.options("/profile", headers={"Origin": origin, "Access-Control-Request-Method": "PUT"})

    assert preflight("http://localhost:3000").headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in preflight("https://evil.example").headers
