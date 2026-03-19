import asyncio
import uuid
from dotenv import load_dotenv

load_dotenv()

from agent_with_tools.runner import run_agent


async def main():
    session_id = input("Enter session_id (or press Enter for new): ").strip()

    if not session_id:
        session_id = str(uuid.uuid4())

    print("Using session_id:", session_id)

    while True:
        user_input = input("You: ")

        if user_input.lower() in ["exit", "quit"]:
            break

        response = await run_agent(user_input, session_id)

        print("\nSession ID:", session_id)
        print("Agent:", response)
        print("-" * 50)


if __name__ == "__main__":
    asyncio.run(main())