import uuid

import pytest

from app import planner

TODAY = "2026-12-24"
PLAN = {"today": TODAY, "start": f"{TODAY}T17:00:00+05:30", "day_end": "2026-12-25T00:00:00+05:30"}


def add(client, headers, path, **body):
    response = client.post(path, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize("path,body,change", [
    ("/goals/", {"title": "G", "level": "Monthly", "due": TODAY, "progress": "20"}, {"progress": 50}),
    ("/projects/", {"title": "P", "status": "Active", "area": "Career"}, {"status": "Done"}),
    ("/events/", {"title": "E", "date": TODAY, "time": "09:30"}, {"time": ""}),
    ("/notes/", {"title": "N", "body": "text", "tags": "Journal"}, {"body": "new"}),
    ("/areas/", {"title": "Travel"}, {"about": "Trips"}),
    ("/focus/", {"d": TODAY, "m": 25, "t": "Study"}, {"m": 50}),
])
def test_crud_is_private(client, login, path, body, change):
    owner, other = login(uuid.uuid4()), login(uuid.uuid4())
    item = add(client, owner, path, **body)
    url = f"{path}{item['id']}"

    assert client.put(url, json=change, headers=owner).status_code == 200
    updated = client.get(url, headers=owner).json()
    assert all(updated[k] == v for k, v in change.items())

    for method in ("get", "delete"):
        assert getattr(client, method)(url, headers=other).status_code == 404
    assert client.put(url, json=change, headers=other).status_code == 404
    assert client.get(path).status_code == 401
    assert client.delete(url, headers=owner).status_code == 204


def test_links_follow_renames_and_titles_stay_unique(client, login):
    headers = login()
    goal = add(client, headers, "/goals/", title="Old")
    child = add(client, headers, "/goals/", title="Child", level="Weekly", parent="Old")
    add(client, headers, "/projects/", title="P", goal="Old")

    assert client.post("/goals/", json={"title": "Old"}, headers=headers).status_code == 409
    client.put(f"/goals/{goal['id']}", json={"title": "New"}, headers=headers)
    assert client.get(f"/goals/{child['id']}", headers=headers).json()["parent"] == "New"
    assert client.get("/projects/", headers=headers).json()[0]["goal"] == "New"
    assert client.put(f"/goals/{goal['id']}", json={"parent": "Child"}, headers=headers).status_code == 422


def test_plan_without_ai_then_approve(client, login):
    headers = login()
    client.put("/profile", json={"study_hours": 1}, headers=headers)
    for title, priority in (("low", "Low"), ("high", "High"), ("normal", "Normal")):
        add(client, headers, "/tasks/", title=title, priority=priority)

    plan = client.post("/plan/suggest", json=PLAN, headers=headers).json()
    assert (plan["source"], plan["minutes_used"]) == ("rules", 60)
    assert [i["title"] for i in plan["items"]] == ["high", "normal"]
    assert [d["title"] for d in plan["dropped"]] == ["low"]
    assert all(t["due"] == "" for t in client.get("/tasks/", headers=headers).json())  # nothing saved yet

    items = [{"id": i["id"], "start": i["start"]} for i in plan["items"]]
    assert client.post("/plan/approve", json={"today": TODAY, "items": items}, headers=login()).json() == {"approved": 0}
    assert client.post("/plan/approve", json={"today": TODAY, "items": items}, headers=headers).json() == {"approved": 2}
    assert [t["due"] for t in client.get("/tasks/", headers=headers).json()] == ["", TODAY, TODAY]


def test_plan_checks_what_the_ai_returns(client, login, monkeypatch):
    headers = login()
    client.put("/profile", json={"study_hours": 1}, headers=headers)
    first = add(client, headers, "/tasks/", title="a", about="private")["id"]
    second = add(client, headers, "/tasks/", title="b")["id"]
    sent = []

    def fake(tasks, budget):
        sent.extend(tasks)
        return planner.AIPlan(plan=[{"id": 999999, "minutes": 10, "reason": "made up"},
                                    {"id": second, "minutes": 45, "reason": "first"},
                                    {"id": first, "minutes": 45, "reason": "too much"}], dropped=[])

    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setattr(planner, "ask_gemini", fake)
    plan = client.post("/plan/suggest", json=PLAN, headers=headers).json()

    assert (plan["source"], plan["minutes_used"]) == ("ai", 45)
    assert [i["id"] for i in plan["items"]] == [second]
    assert [d["id"] for d in plan["dropped"]] == [first]
    assert "private" not in str(sent)


def test_plan_survives_an_ai_failure(client, login, monkeypatch):
    def broken(tasks, budget):
        raise TimeoutError("secret details")

    headers = login()
    add(client, headers, "/tasks/", title="a")
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setattr(planner, "ask_gemini", broken)
    response = client.post("/plan/suggest", json=PLAN, headers=headers)

    assert response.status_code == 200
    assert response.json()["source"] == "rules" and response.json()["items"]
    assert "secret" not in response.text


def test_analytics(client, login):
    headers = login()
    add(client, headers, "/tasks/", title="a", done=TODAY)
    add(client, headers, "/focus/", d=TODAY, m=25)
    add(client, headers, "/focus/", d=TODAY, m=50)
    habit = add(client, headers, "/habits/", title="h")
    client.put(f"/habits/{habit['id']}/log/{TODAY}", headers=headers)

    week = client.get(f"/analytics/?today={TODAY}", headers=headers).json()
    assert (len(week["days"]), week["tasks_done"][-1], week["focus_minutes"][-1]) == (7, 1, 75)
    assert week["habits"][0]["log"] == [TODAY]
    month = client.get(f"/analytics/?today={TODAY}&period=month", headers=headers).json()
    assert len(month["days"]) == 30
    assert client.get(f"/analytics/?today={TODAY}", headers=login()).json()["tasks_done"][-1] == 0


def test_backup_round_trip_reset_and_bad_file(client, login):
    headers, other = login(uuid.uuid4()), login(uuid.uuid4())
    add(client, other, "/tasks/", title="not mine")

    # The shape the frontend saves today, extra keys included
    backup = {
        "name": "A", "dark": 1, "seen": 1,
        "areas": [{"id": 10, "title": "Career"}],
        "goals": [{"id": 1, "title": "G", "level": "Yearly", "area": "Career", "progress": "20"}],
        "projects": [{"id": 2, "title": "P", "status": "Active", "goal": "G"}],
        "tasks": [{"id": 1766500000000, "title": "T", "goal": "G", "project": "P", "due": TODAY},
                  {"id": 3, "title": "captured"}],
        "habits": [{"id": 4, "title": "H", "log": [TODAY, TODAY]}],
        "events": [{"id": 5, "title": "E", "date": TODAY, "time": ""}],
        "notes": [{"id": 6, "title": "N", "body": "b"}],
        "focus": [{"d": TODAY, "m": 25, "t": "T"}],
    }
    assert client.post("/backup/import", json=backup, headers=headers).status_code == 200
    exported = client.get("/backup/export", headers=headers).json()
    assert (exported["name"], exported["tasks"][0]["goal"], exported["tasks"][0]["project"]) == ("A", "G", "P")
    assert exported["habits"][0]["log"] == [TODAY]
    assert client.post("/backup/import", json=exported, headers=headers).status_code == 200
    assert len(client.get("/backup/export", headers=headers).json()["tasks"]) == 2

    bad = {**backup, "tasks": [{"title": "x", "due": "<img>"}]}
    assert client.post("/backup/import", json=bad, headers=headers).status_code == 422
    assert len(client.get("/tasks/", headers=headers).json()) == 2

    assert client.delete("/backup/data", headers=headers).status_code == 204
    assert client.get("/tasks/", headers=headers).json() == []
    assert len(client.get("/areas/", headers=headers).json()) == 8
    assert len(client.get("/tasks/", headers=other).json()) == 1
