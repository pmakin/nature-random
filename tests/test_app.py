import app as app_module
from app import app


def test_index_ok():
    r = app.test_client().get("/")
    assert r.status_code == 200
    assert "<img" in r.get_data(as_text=True)


def test_health():
    r = app.test_client().get("/health")
    assert r.status_code == 200
    assert r.json["status"] == "ok"
    assert r.headers["Cache-Control"] == "no-store"


def test_api_random_returns_image():
    r = app.test_client().get("/api/random")
    assert r.status_code == 200
    assert r.json["url"]


def test_local_images_preferred(tmp_path, monkeypatch):
    (tmp_path / "red_fox.jpg").write_bytes(b"x")
    monkeypatch.setattr(app_module, "local_images", lambda folder: ["red_fox.jpg"])
    with app.test_request_context():
        src, title = app_module.pick_image()
    assert src.endswith("/static/images/red_fox.jpg")
    assert title == "red fox"


def test_remote_catalog_used_when_no_local(monkeypatch):
    monkeypatch.setattr(app_module, "local_images", lambda folder: [])
    with app.test_request_context():
        src, _ = app_module.pick_image()
    assert src.startswith("https://")
