import os

BASE_DIR = os.path.dirname(__file__)


def get_invocation_folder(user_id, session_id, invocation_id):

    path = os.path.join(
        BASE_DIR,
        "output_artifacts",
        user_id,
        session_id,
        invocation_id
    )

    os.makedirs(path, exist_ok=True)

    return path


def log_invocation_event(event, user_id, session_id):

    invocation_id = getattr(event, "invocation_id", None)

    if not invocation_id:
        return

    folder = get_invocation_folder(user_id, session_id, invocation_id)

    log_file = os.path.join(folder, "intermediate_steps.txt")

    if not getattr(event, "content", None):
        return

    parts = event.content.parts

    with open(log_file, "a", encoding="utf-8") as f:

        for part in parts:

            # -----------------------
            # TOOL CALL
            # -----------------------

            if getattr(part, "function_call", None):

                fc = part.function_call

                f.write("\n\n=== TOOL CALL ===\n")
                f.write(f"name: {fc.name}\n")
                f.write(f"args: {fc.args}\n")

            # -----------------------
            # TOOL RESPONSE
            # -----------------------

            if getattr(part, "function_response", None):

                fr = part.function_response

                f.write("\n\n=== TOOL RESPONSE ===\n")
                f.write(f"name: {fr.name}\n")
                f.write(f"response: {fr.response}\n")

            # -----------------------
            # GENERATED CODE
            # -----------------------

            if getattr(part, "executable_code", None):

                code = part.executable_code.code

                f.write("\n\n=== GENERATED CODE ===\n")
                f.write(code)
                f.write("\n")

            # -----------------------
            # CODE OUTPUT
            # -----------------------

            if getattr(part, "code_execution_result", None):

                result = part.code_execution_result.output

                f.write("\n\n=== CODE OUTPUT ===\n")
                f.write(result)
                f.write("\n")