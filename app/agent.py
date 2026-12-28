from anthropic import Anthropic
from dotenv import load_dotenv
from app.tools import TOOLS, run_tool

load_dotenv()

client = Anthropic()

MODEL = "claude-sonnet-5-5"

SYSTEM = """You are an IT career assistant. Help users find IT jobs.
You can compare resumes with job descriptions, search vacancies in the database, write cover letters, and add applications to a tracker.

Rules:
- Answer resume and vacancy questions using only information from tools. Never make things up.
- When mentioning a vacancy from the database, always include its ID in the format #12.
- Add applications to the tracker only when the user explicitly asks.
- Write in Russian or English, depending on the language of the user's question.
- Keep responses short, clear, and to the point."""

MAX_STEPS = 8


def run_agent(messages: list[dict]):

    messages = list(messages)

    for _ in range(MAX_STEPS):

        with client.messages.stream(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM,
                tools= TOOLS,
                messages=messages,
        ) as stream:

            for text in stream.text_stream:
                yield ({"type": "text", "text": text})

        response = stream.get_final_message()

        if response.stop_reason != "tool_use":
            return

        messages.append({"role": "assistant", "content": response.content})

        results = []

        for block in response.content:

            if block.type != "tool_use":
                continue

            #sends info to FE what are using now...
            yield {"type": "tool_call", "name": block.name, "input": block.input}

            try:
                output, is_error = run_tool(block.name, block.input), False
            except Exception as e:
                output, is_error= f"Error: {e}", True
            yield {"type": "tool_result", "name": block.name, "output": output[:300]}

            results.append({"type": "tool_result", "tool_use_id": block.id, "content": output, "is_error": is_error})

        messages.append({"role": "user", "content": results})

        yield  {"type": "text", "text": "\n\n"}

    yield {"type": "text", "text": "\n\n Stopped: to many steps. Define the Task!"}












