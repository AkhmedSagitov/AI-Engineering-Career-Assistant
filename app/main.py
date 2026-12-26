from fastapi import FastAPI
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
SYSTEM = "You are assistant you are helping by searching new jobs and you can understand Russian and English text, always give short answer and certain, use only one language, it is up to Question language!"

app = FastAPI()

class ChatRequest(BaseModel):
    messages: list[dict]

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


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")































