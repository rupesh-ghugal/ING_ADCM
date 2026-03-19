import os
import pandas as pd
import asyncio

from agent_with_tools.callbacks.preprocess_callback import ensure_artifacts


def load_artifact(artifact_type: str, tool_context=None, **kwargs):
    """
    Loads a preprocessed artifact CSV.

    Enhancements:
    - Auto-triggers ensure_artifacts() if artifacts are missing
    - Handles deleted artifact files after dataset replacement
    - Validates artifact_type
    - Returns useful metadata
    """

    if tool_context is None or tool_context.session is None:
        raise ValueError("Session not available in tool context.")

    session = tool_context.session
    state = session.state

    if "artifacts" not in state or not state.get("artifacts_ready"):
        # Run preprocessing callback
        asyncio.run(ensure_artifacts(tool_context))

    artifact_map = state.get("artifacts", {})
    valid_types = {"processed", "no_access", "orphan"}

    if artifact_type not in valid_types:
        raise ValueError(
            f"Invalid artifact_type '{artifact_type}'. "
            f"Valid options: {', '.join(valid_types)}"
        )

    file_path = artifact_map.get(artifact_type)

    if not file_path:
        raise RuntimeError(
            f"Artifact path for '{artifact_type}' not found in session state."
        )

    if not os.path.exists(file_path):

        #Force regeneration
        state["artifacts_ready"] = False
        asyncio.run(ensure_artifacts(tool_context))
        file_path = state["artifacts"][artifact_type]

        if not os.path.exists(file_path):
            raise FileNotFoundError(
                f"Artifact file still missing after rebuild: {file_path}"
            )
    df = pd.read_csv(file_path)

    return {
        "artifact_type": artifact_type,
        "path": file_path,
        "rows": int(len(df)),
        "columns": list(df.columns),
        "preview": df.head(5).to_dict(orient="records"),
    }