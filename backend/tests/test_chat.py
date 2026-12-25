import uuid

from app import chat_routers
from app.chat_routers import Action, AIReply

TODAY = "2026-12-25"
ASK = {"today": TODAY, "messages": [{"role": "user", "text": "plan my day"}]}


def action(type, id=0, title="", date="", time="", priority="", done=False, text=""):
    return Action(type=type, id=id, title=title, date=date, time=time, priority=priority, done=done, text=text)


def fake_ai(monkeypatch, *actions):
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setattr(chat_routers, "ask_gemini", lambda system, messages: AIReply(reply="ok", actions=list(actions)))


def test_chat_adds_and_updates(client, login, monkeypatch):
    headers = login()
    task = client.post("/tasks/", json={"title": "Old"}, headers=headers).json()
    fake_ai(monkeypatch,
            action("add_task", title="Revise DBMS", priority="High"),
            action("update_task", id=task["id"], done=True),
            action("add_event", title="Exam", date="2026-12-28", time="10:00"),
            action("add_habit", title="Read"),
            action("add_note", title="Idea", text="body"),
            action("add_event", title="Bad", date="soon"))

    result = client.post("/chat/", json=ASK, headers=headers).json()
    assert len(result["actions"]) == 6 and result["actions"][-1].startswith("Skipped")
    tasks = client.get("/tasks/", headers=headers).json()
    assert [(t["title"], t["due"], t["done"]) for t in tasks] == [("Old", "", TODAY), ("Revise DBMS", TODAY, "")]
    for path in ("/events/", "/habits/", "/notes/"):
        assert len(client.get(path, headers=headers).json()) == 1


def test_chat_cannot_touch_another_users_task(client, login, monkeypatch):
    owner, other = login(uuid.uuid4()), login(uuid.uuid4())
    task = client.post("/tasks/", json={"title": "Mine"}, headers=owner).json()
    fake_ai(monkeypatch, action("update_task", id=task["id"], title="Taken"))

    assert client.post("/chat/", json=ASK, headers=other).json()["actions"][0].startswith("Skipped")
    assert client.get("/tasks/", headers=owner).json()[0]["title"] == "Mine"


def test_chat_needs_login_and_a_key(client, login):
    assert client.post("/chat/", json=ASK).status_code == 401
    assert client.post("/chat/", json=ASK, headers=login()).status_code == 503
