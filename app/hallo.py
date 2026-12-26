from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()

response = client.messages.create(
    model = "claude-sonnet-5-5",
    max_tokens=300,
    system="Give short and certain answer",
    messages=[
        {"role": "user", "content": "Explain in two words what is API"}
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)

