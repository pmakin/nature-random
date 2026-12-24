"""Nature Random — Flask-застосунок, що показує випадкове фото тварини або природи."""
import random
from pathlib import Path

from flask import Flask, jsonify, render_template, url_for

from catalog import REMOTE_IMAGES, local_images

BASE_DIR = Path(__file__).resolve().parent
VERSION = (BASE_DIR / "VERSION").read_text().strip()

app = Flask(__name__)


def pick_image():
    """Повертає (url, підпис). Спершу локальні файли з static/images, інакше — віддалений каталог."""
    local = local_images(BASE_DIR / "static" / "images")
    if local:
        name = random.choice(local)
        return url_for("static", filename=f"images/{name}"), Path(name).stem.replace("_", " ").replace("-", " ")
    item = random.choice(REMOTE_IMAGES)
    return item["url"], item["title"]


@app.get("/")
def index():
    src, title = pick_image()
    return render_template("index.html", src=src, title=title, version=VERSION)


@app.get("/api/random")
def api_random():
    src, title = pick_image()
    return jsonify(url=src, title=title)


@app.get("/health")
def health():
    return jsonify(status="ok", version=VERSION)


@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
