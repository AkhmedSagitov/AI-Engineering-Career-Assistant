from pathlib import Path
from app.db import connect


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

DATA = Path('data')


conn = connect()

RESUME = (BASE_DIR / DATA / "resume.md").read_text(encoding="utf-8")


def short_salary(v: dict) -> str:
    sign = {"RUB": "₽", "USD": "$", "EUR": "€"}[v["currency"]]
    return f"{v['salary_from']:,}-{v['salary_to']:,} {sign}".replace(",", "")


def card(v: dict) -> dict:
    return {"id": v["id"], "title": v["title"], "company": v["company"],
            "format": v["format"], "salary": short_salary(v)}