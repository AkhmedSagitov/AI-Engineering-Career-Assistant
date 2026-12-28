from pathlib import Path
import json


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

DATA = Path('data')
VACANCIES = json.loads((BASE_DIR / DATA / "vacancies.json").read_text(encoding="utf-8"))
RESUME = (BASE_DIR / DATA / "resume.md").read_text(encoding="utf-8")

APPLICATIONS= []


def short_salary(v: dict) -> str:
    sign = {"RUB": "₽", "USD": "$", "EUR": "€"}[v["currency"]]
    return f"{v['salary_from']:,}-{v['salary_to']:,} {sign}".replace(",", "")