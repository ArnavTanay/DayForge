import uuid


def add(client, headers, path, **body):
    response = client.post(path, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_task_uses_frontend_fields(client, login):
    headers = login()
    client.post("/goals/", json={"title": "Internship"}, headers=headers)
    task = add(client, headers, "/tasks/", title="Apply", about="Three companies", priority="High",
               due="2026-12-24", area="Career", goal="Internship", steps="resume\nsend")

    assert (task["about"], task["priority"], task["due"]) == ("Three companies", "High", "2026-12-24")
    assert (task["area"], task["goal"], task["project"], task["done"]) == ("Career", "Internship", "", "")

    url = f"/tasks/{task['id']}"
    cleared = client.put(url, json={"due": "", "goal": "", "steps": "✓resume\nsend"}, headers=headers).json()
    assert (cleared["due"], cleared["goal"], cleared["steps"]) == ("", "", "✓resume\nsend")
    assert cleared["priority"] == "High"


def test_quick_capture_needs_only_a_title(client, login):
    task = add(client, login(), "/tasks/", title="Idea")
    assert (task["priority"], task["status"], task["repeat"], task["due"]) == ("Normal", "To do", "Never", "")


def test_task_validation(client, login):
    headers = login()
    task = add(client, headers, "/tasks/", title="x")
    for body in ({"title": ""}, {"title": None}, {"priority": "urgent"}, {"due": "tomorrow"},
                 {"completed": True}, {"area": "No such area"}):
        assert client.put(f"/tasks/{task['id']}", json=body, headers=headers).status_code == 422, body


def test_repeating_task_creates_one_next_copy(client, login):
    headers = login()
    task = add(client, headers, "/tasks/", title="Gym", repeat="Weekly", due="2026-12-24", steps="✓warm up")
    url = f"/tasks/{task['id']}"

    for done in ("2026-12-24", "", "2026-12-24"):  # tick, untick, tick again
        client.put(url, json={"done": done}, headers=headers)

    tasks = client.get("/tasks/", headers=headers).json()
    assert len(tasks) == 2
    assert (tasks[1]["due"], tasks[1]["done"], tasks[1]["steps"]) == ("2026-12-31", "", "warm up")


def test_habit_ticks(client, login):
    headers = login()
    habit = add(client, headers, "/habits/", title="Guitar", routine="Evening", area="Hobbies")
    url = f"/habits/{habit['id']}"

    client.put(f"{url}/log/2026-12-24", headers=headers)
    client.put(f"{url}/log/2026-12-23", headers=headers)
    body = client.put(f"{url}/log/2026-12-24", headers=headers).json()
    assert body["log"] == ["2026-12-23", "2026-12-24"]

    assert client.delete(f"{url}/log/2026-12-23", headers=headers).json()["log"] == ["2026-12-24"]
    assert client.put(url, json={"routine": "Morning"}, headers=headers).json()["area"] == "Hobbies"
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get("/habits/", headers=headers).json() == []


def test_habits_and_links_are_private(client, login):
    owner, other = login(uuid.uuid4()), login(uuid.uuid4())
    habit = add(client, owner, "/habits/", title="Mine")
    client.post("/goals/", json={"title": "Private goal"}, headers=owner)

    url = f"/habits/{habit['id']}"
    assert client.get("/habits/", headers=other).json() == []
    assert client.put(url, json={"title": "Taken"}, headers=other).status_code == 404
    assert client.put(f"{url}/log/2026-12-24", headers=other).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    assert client.post("/tasks/", json={"title": "x", "goal": "Private goal"}, headers=other).status_code == 422
