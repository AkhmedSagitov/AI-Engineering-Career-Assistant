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
- Keep responses short, clear, and to the point.
- Answer interview-related questions using notes retrieved by search_notes, and include the source at the end of every fact: [filename].
- If the notes don't contain the answer, say so explicitly. Do not make anything up."""

MAX_STEPS = 8



def run_agent(messages: list[dict]):

    # Copy conversation history.
    # Updated history is maintained throughout all outer-loop iterations.
    messages = list(messages)

    # Outer loop: allows AI to make multiple requests and tool calls.
    for _ in range(MAX_STEPS):

        with client.messages.stream(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        ) as stream:

            # INNER LOOP:
            # Runs on every iteration of the outer loop.
            # Streams AI-generated text directly to the frontend chat.

            # Sequence:
            # 1. AI generates text -> yield sends it to the chat.
            # 2. AI requests a tool -> Python executes the tool.
            # 3. Tool result is added to messages.
            # 4. Next outer-loop iteration sends updated messages to AI.
            # 5. AI reads the tool result and generates a new response.
            # 6. The SAME yield sends the new AI-generated text to the chat.

            # IMPORTANT:
            # Tool results themselves are not rendered by stream.text_stream.
            # The AI's response after receiving the tool result is rendered
            # through this same yield statement.

            for text in stream.text_stream:
                yield {"type": "text", "text": text}

        # Get the complete AI response after streaming.
        response = stream.get_final_message()

        # If AI doesn't request a tool, it has finished its turn.
        if response.stop_reason != "tool_use":
            return

        # Save AI's tool request in conversation history.
        messages.append({
            "role": "assistant",
            "content": response.content
        })

        # Collect results from executed tools.
        results = []

        for block in response.content:

            # Skip text blocks. Only execute tool calls.
            if block.type != "tool_use":
                continue

            # Send frontend information about which tool is being used.
            yield {
                "type": "tool_call",
                "name": block.name,
                "input": block.input
            }

            # Execute the requested tool.
            try:
                output, is_error = run_tool(block.name, block.input), False
            except Exception as e:
                output, is_error = f"Error: {e}", True

            # Send tool execution result to frontend.
            yield {
                "type": "tool_result",
                "name": block.name,
                "output": output[:300]
            }

            # Store tool result for the next AI request.
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": output,
                "is_error": is_error
            })

        # Add tool results to conversation history.
        # The next outer-loop iteration sends this updated history to AI.
        messages.append({
            "role": "user",
            "content": results
        })

        yield {"type": "text", "text": "\n\n"}

    # Maximum number of iterations reached.
    yield {
        "type": "text",
        "text": "\n\nStopped: too many steps. Define the task!"
    }












