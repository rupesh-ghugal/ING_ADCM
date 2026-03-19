from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.adk.artifacts import InMemoryArtifactService
from google.genai import types
from agent_with_tools.invocation_logger import log_invocation_event, get_invocation_folder
import sqlite3
import json
import os

from agent_with_tools.agent import root_agent

APP_NAME = "asset_map_app"
USER_ID = "default_user"

DATABASE_URL = "sqlite+aiosqlite:///./agent_with_tools/.adk/session.db"

session_service = DatabaseSessionService(db_url=DATABASE_URL)
artifact_service = InMemoryArtifactService()

runner = Runner(
    app_name=APP_NAME,
    agent=root_agent,
    session_service=session_service,
    artifact_service=artifact_service
)


async def ensure_session(session_id: str):
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id
    )

    if session is None:
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=session_id
        )

    return session


async def run_agent(user_input: str, session_id: str):
    await ensure_session(session_id)

    content = types.Content(
        role="user",
        parts=[types.Part(text=user_input)]
    )

    events = runner.run(
        user_id=USER_ID,
        session_id=session_id,
        new_message=content
    )

    final_text = ""
    for event in events:
        # log intermediate steps
        log_invocation_event(event, USER_ID, session_id)
        # save_intermediate_dataframe("temp.csv", session_id, event, USER_ID)
        print ("Received event:", event)
        if getattr(event, "content", None):
            for part in event.content.parts:
                print("Received part:", part)
                if getattr(part, "text", None):
                    # final_text += part.text
                    final_text = part.text   # overwrite instead of append


    return final_text.strip()


def load_chat_history(session_id: str):

    db_path = os.path.join(
        os.path.dirname(__file__),
        ".adk",
        "session.db"
    )

    if not os.path.exists(db_path):
        return []

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT event_data
        FROM events
        WHERE app_name = ?
        AND user_id = ?
        AND session_id = ?
        ORDER BY timestamp ASC
    """, (APP_NAME, USER_ID, session_id))

    rows = cursor.fetchall()
    conn.close()

    chat_history = []

    for row in rows:
        event_json = row[0]

        if not event_json:
            continue

        try:
            data = json.loads(event_json)
        except:
            continue

        #Skip streaming chunks
        if data.get("partial") is True:
            continue

        content = data.get("content")
        if not content:
            continue

        parts = content.get("parts", [])
        text = ""

        for p in parts:
            if isinstance(p, dict) and "text" in p:
                text += p["text"]

        text = text.strip()
        if not text:
            continue

        if data.get("author") == "user":
            role = "user"
        elif content.get("role") == "model":
            role = "assistant"
        else:
            continue

        chat_history.append({
            "role": role,
            "content": text
        })

    return chat_history

def get_all_users():
    db_path = os.path.join(
        os.path.dirname(__file__),
        ".adk",
        "session.db"
    )

    if not os.path.exists(db_path):
        return []

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id
        FROM sessions
        WHERE app_name = ?
        AND user_id = ?
        ORDER BY update_time ASC
    """, (APP_NAME, USER_ID))

    rows = cursor.fetchall()
    conn.close()
    return [session_id[0] for session_id in rows ]

def save_intermediate_dataframe(path, session_id, event, user_id):

    invocation_id = getattr(event, "invocation_id", None)
    if not invocation_id or not os.path.exists(path):
        return
    folder = get_invocation_folder(user_id, session_id, invocation_id)
    os.makedirs(folder, exist_ok=True)

    # count existing files
    n = len(os.listdir(folder)) + 1

    csv_file = os.path.join(folder, f"temp_dataframe_{n}.csv")

    os.replace(path, csv_file)    
    