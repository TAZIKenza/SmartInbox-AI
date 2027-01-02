import base64

from app.connectors import gmail_sync
from app.models import ConnectedAccount, Message
from sqlalchemy import select

from test_gmail_connection import env, finish, start  # noqa: F401


def b64(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


EMAIL = {
    "threadId": "t1", "internalDate": "1798797600000",
    "payload": {
        "mimeType": "text/html",
        "headers": [{"name": "From", "value": "Prof <p@ecole.ma>"},
                    {"name": "Subject", "value": "Rapport"}],
        "body": {"data": b64("<style>p{}</style><p>Envoie le rapport.</p>")},
    },
}


def test_html_email_becomes_plain_text():
    parsed = gmail_sync.parse_email(EMAIL)
    assert parsed["content"] == "Envoie le rapport."
    assert parsed["sender"] == "Prof"


def test_sync_twice_creates_no_duplicate(env, monkeypatch):  # noqa: F811
    client, Session = env
    finish(client, start(client)["state"][0])

    async def no_enrich(*args):
        return None

    monkeypatch.setattr(gmail_sync, "_access_token", lambda token: "a")
    monkeypatch.setattr(gmail_sync, "_get", lambda url, token, params:
                        {"messages": [{"id": "m1"}]} if url == gmail_sync.API else EMAIL)
    monkeypatch.setattr(gmail_sync, "_enrich", no_enrich)
    monkeypatch.setattr(gmail_sync, "run_core",
                        lambda message, db: type("A", (), {"id": "x"})())
    with Session() as db:
        account_id = db.scalar(select(ConnectedAccount)).id
    url = f"/api/connectors/{account_id}/sync"
    assert client.post(url).json() == {"imported": 1}
    assert client.post(url).json() == {"imported": 0}
    with Session() as db:
        assert len(db.scalars(select(Message)).all()) == 1


def test_expired_authorisation_is_reported(env, monkeypatch):  # noqa: F811
    client, Session = env
    finish(client, start(client)["state"][0])
    monkeypatch.setattr(gmail_sync, "_access_token", lambda token: None)
    with Session() as db:
        account_id = db.scalar(select(ConnectedAccount)).id
    assert client.post(f"/api/connectors/{account_id}/sync").status_code == 409


def test_links_are_removed():
    text = "Projet\r\n<https://a.com/x?email=b@c.com>\r\n\r\n\r\nDate limite https://d.com/y"
    assert gmail_sync.clean_text(text) == "Projet\n\nDate limite"
