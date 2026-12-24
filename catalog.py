"""Каталог зображень.

Якщо в static/images є файли .jpg/.jpeg/.png/.webp/.gif — застосунок показує їх
(образ Docker тоді не залежить від зовнішніх сервісів). Інакше використовується
віддалений каталог тематичних фото LoremFlickr (ліцензії Creative Commons).
"""
from pathlib import Path

EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

_TOPICS = [
    ("fox", "Лисиця"), ("owl", "Сова"), ("deer", "Олень"), ("wolf", "Вовк"),
    ("bear", "Ведмідь"), ("cat", "Кіт"), ("horse", "Кінь"), ("eagle", "Орел"),
    ("forest", "Ліс"), ("mountains", "Гори"), ("waterfall", "Водоспад"),
    ("lake", "Озеро"), ("sea", "Море"), ("sunset", "Захід сонця"), ("flowers", "Квіти"),
]

REMOTE_IMAGES = [
    {"url": f"https://loremflickr.com/1024/683/{tag}?lock={i + 1}", "title": title}
    for i, (tag, title) in enumerate(_TOPICS)
]


def local_images(folder: Path) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.suffix.lower() in EXTENSIONS)
