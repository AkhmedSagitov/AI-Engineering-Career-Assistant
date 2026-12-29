from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import json
from fastapi.responses import StreamingResponse
from pathlib import Path

from app.store import RESUME, card, conn
from app.agent import MODEL, client, run_agent
from app.agent import MODEL, client, run_agent


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"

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
    return response.parsed_output



def event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
def chat(request: ChatRequest):
    def events():
        try:
            for e in run_agent(request.messages):
                yield event(e)
        except Exception as e:
            yield event({"type": "error", "message": str(e)})

        yield event({"type": "done"})

    return StreamingResponse(events(), media_type="text/event-stream")



@app.get("/api/vacancies")
def list_vacancies():
    rows = conn.execute(
        "SELECT id, title, company, city, format, salary_from, salary_to, currency FROM vacancies ORDER BY id"
    ).fetchall()
    return [{**card(r), "city": r["city"]} for r in rows]


@app.get("/api/vacancies/{vacancy_id}")
def get_vacancy(vacancy_id: int):
    row = conn.execute(
        "SELECT id, title, company, city, format, salary_from, salary_to, currency, experience, text "
        "FROM vacancies WHERE id = %s",
        (vacancy_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Not found")
    return row


@app.get("/api/applications")
def list_applications():
    return conn.execute(
        "SELECT id, company, position, vacancy_id, status, note FROM applications ORDER BY id DESC"
    ).fetchall()


@app.get("/api/resume")
def get_resume():
    return {"text": RESUME}


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")































