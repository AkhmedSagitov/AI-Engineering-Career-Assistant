import json

from app.store import RESUME, VACANCIES, short_salary, APPLICATIONS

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
]



def filter_vacancies(min_salary=None, currency=None, format=None, keyword=None):

    result = []

    for v in VACANCIES:

        if min_salary is not None and v["salary_to"] < min_salary:
            continue
        if currency and v["currency"] != currency:
            continue
        if format and v["format"] != format:
            continue
        if keyword and keyword.lower() not in (v["title"] + v["text"]).lower():
            continue

        result.append({"id": v["id"], "title": v["title"], "company": v["company"], "format": v["format"], "salary": short_salary(v)})

    return result


def get_resume():
    return RESUME

def get_vacancy(vacancy_id):
    for v in VACANCIES:
        if v["id"] == vacancy_id:
            return v["text"]
    return "Not found"


def add_application(company, position, vacancy_id=None, note=None):

    for a in APPLICATIONS:
        if a["company"] == company and a["vacancy_id"] == vacancy_id:
            return {"already_exit"}

    app = {"id": len(APPLICATIONS) + 1, "company": company, "position": position, "vacancy_id": vacancy_id, "status": "sent", "note": note}
    APPLICATIONS.append(app)

    return {"added": app}


def list_applications():
    return APPLICATIONS


def update_application(application_id: int, status: str):
    for a in APPLICATIONS:
        if a["id"] == application_id and a["status"] != status:
            a["status"] = status
    print(APPLICATIONS)
    return {"updated": application_id}

def delete_application(application_id: int):
    for a in APPLICATIONS:
        if a["id"] == application_id:
            APPLICATIONS.remove(a)

    print(APPLICATIONS)
    return {"updated": application_id}

FUNCTIONS = {
    "filter_vacancies": filter_vacancies,
    "get_resume": get_resume,
    "get_vacancy": get_vacancy,
    "add_application": add_application,
    "list_applications": list_applications,
    "update_application": update_application,
    "delete_application": delete_application
}

def run_tool(name: str, args: dict) -> str:
    #name = "filter_vacancies", args = {"min_salary": 300000, "currency": "RUB"}
    result = FUNCTIONS[name](**args)

    return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)























