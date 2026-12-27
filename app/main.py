from anthropic.types.organization import spend_limit_auto_raise_reverts_to
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from anthropic import Anthropic
from dotenv import load_dotenv
from pydantic import BaseModel
import json
from fastapi.responses import StreamingResponse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

load_dotenv()

client = Anthropic()

MODEL = "claude-sonnet-5-5"
SYSTEM = "if you give an answer,You are assistant you are helping by searching new jobs and you can understand Russian and English text, always give short answer and certain, use only one language, it is up to Question language!"


DATA = Path('data')
VACANCIES = json.loads((BASE_DIR / DATA / "vacancies.json").read_text(encoding="utf-8"))
RESUME = (BASE_DIR / DATA / "resume.md").read_text(encoding="utf-8")
app = FastAPI()

class ChatRequest(BaseModel):
    messages: list[dict]

class Match(BaseModel):
    score: int
    strengths: list[str]
    gaps: list[str]

class VacancyAnalysis(BaseModel):
    title: str
    company: str
    salary_from: int | None
    salary_to: int | None
    currency: str | None
    format: str  | None
    skills: list[str]
    match: Match



class AnalyzeRequest(BaseModel):
    text: str


@app.post("/api/vacancies/analyze")
def analyze_vacancy(request: AnalyzeRequest) -> VacancyAnalysis:
    response = client.messages.parse(
        model=MODEL,
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": "Check vacancy and give a fair matching score.\n\n"
            f"<vacancy>\n{request.text}\n</vacancy>\n\n<resume>\n{RESUME}\n</resume>",
        }],
        output_format=VacancyAnalysis,
    )
    print("request", request, "\n\n\n\n")
    print("response", response.parsed_output)
    return response.parsed_output



def event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
def chat(request: ChatRequest):
    def events():
        try:
            with client.messages.stream(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM,
                messages=request.messages,
            ) as stream:
                for text in stream.text_stream:
                    yield event({"type": "text", "text": text})
        except Exception as e:
            yield event({"type": "error", "message": str(e)})
        yield event({"type": "done"})

    return StreamingResponse(events(), media_type="text/event-stream")



@app.get("/api/vacancies")
def list_vacancies():
    return [
        {"id": v["id"],
        "title": v["title"],
        "company": v["company"],
        "city": v["city"],
        "format": v["format"],
        "salary": short_salary(v)} for v in VACANCIES
    ]


@app.get("/api/vacancies/{vacancy_id}")
def get_vacancy(vacancy_id: int):
    for v in VACANCIES:
        if v["id"] == vacancy_id:
            return v
    raise HTTPException(status_code=404, detail="Not found")


@app.get("/api/resume")
def get_vacancy():
    return {"text": RESUME}


def short_salary(v: dict) -> str:
    sign = {"RUB": "₽", "USD": "$", "EUR": "€"}[v["currency"]]
    return f"{v['salary_from']:,}-{v['salary_to']:,} {sign}".replace(",", "")





app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")































