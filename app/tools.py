import json
import numpy as np
from app.store import RESUME, card, conn
from app.embeddings import embed
from app.rag import search_notes

TOOLS = [
    {
        "name": "filter_vacancies",
        "description": "Filter vacancies from DB by conditions: min-salary, currency and format",
        "input_schema": {
            "type": "object",
            "properties": {
                "min_salary": {"type": "integer", "description": "the min salary border"},
                "currency": {"type": "string", "enum": ["RUB", "USD", "EUR"]},
                "format": {"type": "string", "enum": ["remote", "hybrid", "office"]},
                "keyword": {"type": "string", "description": "The word that should be in text for example RAG or GO"},
            }
        }
    },
    {
        "name": "get_resume",
        "description": "Return CV user, call if compare vacancies is needed",
        "input_schema": {
            "type": "object",
            "properties": {},
        }
    },
    {
        "name": "get_vacancy",
        "description": "Return whole text of vacancy with id",
        "input_schema": {
            "type": "object",
            "properties": {"vacancy_id": {"type": "integer"}},
            "required": ["vacancy_id"],
        }
    },
    {
        "name": "add_application",
        "description": "Call only if user ask for applying for the job",
        "input_schema": {
            "type": "object",
            "properties": {
                "company": {"type": "string"},
                "position": {"type": "string"},
                "vacancy_id": {"type": "integer", "description": "find a vacancy from DB if it exists"},
                "note": {"type": "string", "description": "A Small note: what matches, what should be taken under consideration"},
            },
            "required": ["company", "position"],
        }
    },
    {
        "name": "list_applications",
        "description": "Return all all applies of user from tracker",
        "input_schema": {
            "type": "object",
            "properties": {},
        }
    },
    {
        "name": "update_application",
        "description": "Change application status by request of user, it can be interview, offer and rejected according to user request!",
        "input_schema": {
            "type": "object",
            "properties": {
                "application_id": {"type": "integer"},
                "status": {"type": "string"},
            },
        }
    },
    {
        "name": "delete_application",
        "description": (
            "Delete an existing job application by its ID. "
            "Only delete an application after the user has explicitly confirmed "
            "the deletion. If the user requests deletion, first identify the "
            "application and ask for confirmation. Do not execute this tool "
            "before receiving explicit confirmation. "
            "If the user declines, do not delete anything."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "application_id": {"type": "integer"},
            },
        }
    },
    {
        "name": "search_vacancies",
        "description": "Search for job vacancies based on the meaning of the user's query, for example, 'backend developer working with AI' or 'Go developer in fintech'. Call this tool whenever the user describes a job vacancy in natural language. Returns the most relevant matches, not necessarily all matching vacancies.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to search for, described in natural language."
                },
                "limit": {
                    "type": "integer",
                    "description": "The number of vacancies to return. Defaults to 5."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "search_notes",
        "description": "Find information in the user's notes from previous interviews about what companies asked: questions, coding tasks, and interview stages. Use this when answering questions about interview preparation or specific companies",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What are we searching are ... for example, 'RAG questions' or 'Gateway Labs live coding»"
                }
            },
            "required": ["query"],
        },
    },
]


def filter_vacancies(min_salary=None, currency=None, format=None, keyword=None):

    sql = "SELECT id, title, company, format, salary_from, salary_to, currency FROM vacancies WHERE true"

    params = []

    if min_salary is not None:
        sql += " AND salary_to >= %s"
        params.append(min_salary)
    if currency:
        sql += " AND currency = %s"
        params.append(currency)
    if format:
        sql += " AND format = %s"
        params.append(format)
    if keyword:
        sql += " AND (title ILIKE %s OR text ILIKE %s)"
        params += [f"%{keyword}%", f"%{keyword}%"]
    rows = conn.execute(sql + " ORDER BY id", params).fetchall()

    return [card(r) for r in rows]


def get_resume():
    return RESUME

def get_vacancy(vacancy_id):
    row = conn.execute("SELECT text FROM vacancies WHERE id = %s", (vacancy_id,)).fetchone()
    return row["text"] if row else "Not Found"


def add_application(company, position, vacancy_id=None, note=""):
    row = conn.execute(
        """INSERT INTO applications (company, position, vacancy_id, note)
           VALUES (%s, %s, %s, %s)
           RETURNING id, company, position, vacancy_id, status, note""",
        (company, position, vacancy_id, note),
    ).fetchone()
    return {"added": row}


def list_applications():
    return conn.execute(
        "SELECT id, company, position, vacancy_id, status, note FROM applications ORDER BY id DESC"
    ).fetchall()


def update_application(application_id: int, status: str):
    row = conn.execute(
        """UPDATE applications
           SET status = %s
           WHERE id = %s
           RETURNING id, company, position, vacancy_id, status, note""",
        (status, application_id),
    ).fetchone()

    return {"updated": row} if row else {"error": "Application not found"}


def delete_application(application_id: int):
    row = conn.execute(
        """DELETE FROM applications
           WHERE id = %s
           RETURNING id""",
        (application_id,),
    ).fetchone()

    return {"deleted": row["id"]} if row else {"error": "Application not found"}

def search_vacancies(query, limit=5):

    query_vector = np.array(embed([query])[0])

    rows = conn.execute(
        """SELECT id, title, company, format, salary_from, salary_to, currency,
                  1 - (embedding <=> %s) AS similarity
           FROM vacancies
           ORDER BY embedding <=> %s
           LIMIT %s""",
        (query_vector, query_vector, limit),
    ).fetchall()

    return [{**card(r), "similarity": round(r["similarity"], 2)} for r in rows]

FUNCTIONS = {
    "filter_vacancies": filter_vacancies,
    "get_resume": get_resume,
    "get_vacancy": get_vacancy,
    "add_application": add_application,
    "list_applications": list_applications,
    "update_application": update_application,
    "delete_application": delete_application,
    "search_vacancies": search_vacancies,
    "search_notes": search_notes,
}

def run_tool(name: str, args: dict) -> str:
    #name = "filter_vacancies", args = {"min_salary": 300000, "currency": "RUB"}
    result = FUNCTIONS[name](**args)

    return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)













