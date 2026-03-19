import os
import pandas as pd
import numpy as np
from typing import Optional
from google.genai import types
from google.adk.agents.callback_context import CallbackContext

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW_DATA_DIR = os.path.join(BASE_DIR, "raw_data")
ARTIFACT_DIR = os.path.join(BASE_DIR, "input_artifacts")
OUTPUT_ARTIFACT_DIR = os.path.join(BASE_DIR, "output_artifacts")

SUBJECT_PATH = os.path.join(RAW_DATA_DIR, "SOLLIST_SubjectResult.xlsx")
OBJECT_PATH = os.path.join(RAW_DATA_DIR, "SOLLIST_ObjectResult.xlsx")

FINAL_ACCESS_CSV = os.path.join(ARTIFACT_DIR, "processed_master.csv")
NO_ACCESS_CSV = os.path.join(ARTIFACT_DIR, "users_with_no_access.csv")
ORPHAN_CSV = os.path.join(ARTIFACT_DIR, "orphan_objects.csv")

ROLE_CHUNK_SIZE = 50000

FINAL_COLS = [
    "user",
    "instance_subject",
    "instance_object",
    "objectname2",
    "objectname1",
    "access_level",
    "role",
    "relationship",
    "GrantType",
]


def ensure_user_session_folder(callback_context: CallbackContext) -> str:
    """
    Create folder structure:

    output_artifacts/<user_id>/<session_id>/

    Used for storing session specific outputs later.
    """

    user_id = callback_context.user_id
    session_id = callback_context.session.id

    session_dir = os.path.join(OUTPUT_ARTIFACT_DIR, user_id, session_id)

    os.makedirs(session_dir, exist_ok=True)

    return session_dir


async def ensure_artifacts(callback_context: CallbackContext) -> Optional[types.Content]:
    
    

    state = callback_context.state

    # -------------------------------------------------
    # CREATE USER / SESSION OUTPUT DIRECTORY
    # -------------------------------------------------

    session_dir = ensure_user_session_folder(callback_context)
    state["session_output_dir"] = session_dir

    # Prevent reprocessing within same session
    if state.get("artifacts_ready"):
        return None

    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    # -------------------------------------------------
    # GLOBAL CHECK: If artifacts already exist
    # -------------------------------------------------

    artifacts_exist = (
        os.path.exists(FINAL_ACCESS_CSV)
        and os.path.exists(NO_ACCESS_CSV)
        and os.path.exists(ORPHAN_CSV)
    )

    if artifacts_exist:
        state["artifacts"] = {
            "processed": FINAL_ACCESS_CSV,
            "no_access": NO_ACCESS_CSV,
            "orphan": ORPHAN_CSV,
        }
        state["artifacts_ready"] = True
        return None

    if not os.path.exists(SUBJECT_PATH) or not os.path.exists(OBJECT_PATH):
        raise FileNotFoundError("Raw SOLLIST Excel files not found in raw_data/")

    # ------------------------------
    # LOAD RAW EXCEL FILES
    # ------------------------------

    subj = pd.read_excel(SUBJECT_PATH, engine="openpyxl")
    obj = pd.read_excel(OBJECT_PATH, engine="openpyxl")

    subj.columns = subj.columns.str.strip()
    obj.columns = obj.columns.str.strip()

    subj = subj.rename(
        columns={
            "User": "user",
            "Group": "group",
            "Group2": "group2",
            "Accesslevel": "access_level",
            "Access Level": "access_level",
            "Instance": "instance_subject",
        }
    )

    obj = obj.rename(
        columns={
            "Group": "role",
            "ObjectName1": "objectname1",
            "ObjectName2": "objectname2",
            "AccessLevel": "access_level",
            "Access level": "access_level",
            "Instance": "instance_object",
        }
    )

    obj["access_level"] = obj["access_level"].replace(r"^\s*$", np.nan, regex=True)

    obj["GrantType"] = obj["access_level"].apply(
        lambda x: "nesting" if pd.isna(x) else "direct_grant"
    )

    # ------------------------------
    # DIRECT VS ROLE
    # ------------------------------

    g2 = subj["group2"]
    g2_str = g2.astype(str).str.strip().str.lower()

    is_empty_group2 = g2.isna() | g2_str.isin(["", "nan", "none", "null"])

    # ------------------------------
    # DIRECT ACCESS
    # ------------------------------

    direct = subj.loc[~is_empty_group2].copy()

    direct_out = pd.DataFrame(
        {
            "user": direct["user"],
            "instance_subject": direct["instance_subject"],
            "instance_object": direct["instance_subject"],
            "objectname2": direct["group"],
            "objectname1": direct["group2"],
            "access_level": direct["access_level"],
            "role": "NA",
            "relationship": "direct",
            "GrantType": "direct_grant",
        }
    )

    direct_out = direct_out[FINAL_COLS]
    direct_out.fillna("NA", inplace=True)
    direct_out.to_csv(FINAL_ACCESS_CSV, index=False)

    # ------------------------------
    # ROLE BASED ACCESS
    # ------------------------------

    role_rows = subj.loc[is_empty_group2, ["user", "group", "instance_subject"]].copy()

    obj_trim = obj[
        [
            "role",
            "objectname1",
            "objectname2",
            "access_level",
            "instance_object",
            "GrantType",
        ]
    ].copy()

    for i in range(0, len(role_rows), ROLE_CHUNK_SIZE):
        chunk = role_rows.iloc[i : i + ROLE_CHUNK_SIZE]

        merged = chunk.merge(obj_trim, left_on="group", right_on="role", how="left")

        out = pd.DataFrame(
            {
                "user": merged["user"],
                "instance_subject": merged["instance_subject"],
                "instance_object": merged["instance_object"],
                "objectname2": merged["objectname2"],
                "objectname1": merged["objectname1"],
                "access_level": merged["access_level"],
                "role": merged["group"],
                "relationship": "via_role",
                "GrantType": merged["GrantType"],
            }
        )

        out.fillna("NA", inplace=True)
        out = out[FINAL_COLS]

        out.to_csv(
            FINAL_ACCESS_CSV,
            mode="a",
            index=False,
            header=False,
        )

    final_df = pd.read_csv(FINAL_ACCESS_CSV)

    # ------------------------------
    # USERS WITH NO ACCESS
    # ------------------------------

    valid_access = final_df[
        (final_df["GrantType"] == "direct_grant")
        & (final_df["objectname1"] != "NA")
    ]

    users_with_access = set(valid_access["user"].dropna().unique())
    all_users = set(subj["user"].dropna().unique())

    users_with_no_access = sorted(list(all_users - users_with_access))

    no_access_df = subj[subj["user"].isin(users_with_no_access)][
        ["user", "instance_subject"]
    ].drop_duplicates()

    no_access_out = pd.DataFrame(
        {
            "user": no_access_df["user"],
            "instance_subject": no_access_df["instance_subject"],
            "instance_object": "NA",
            "objectname2": "NA",
            "objectname1": "NA",
            "access_level": "NA",
            "role": "NA",
            "relationship": "no_access",
            "GrantType": "NA",
        }
    )

    no_access_out = no_access_out[FINAL_COLS]
    no_access_out.to_csv(NO_ACCESS_CSV, index=False)

    # ------------------------------
    # ORPHAN OBJECTS
    # ------------------------------

    real_objects = obj[obj["GrantType"] == "direct_grant"]

    all_objects = set(real_objects["objectname1"].astype(str).str.strip().unique())
    accessed_objects = set(valid_access["objectname1"].astype(str).str.strip().unique())

    orphan_objects = sorted(list(all_objects - accessed_objects))

    orphan_obj_df = real_objects[
        real_objects["objectname1"].isin(orphan_objects)
    ][["objectname1", "objectname2", "instance_object"]].drop_duplicates()

    orphan_out = pd.DataFrame(
        {
            "user": "NA",
            "instance_subject": "NA",
            "instance_object": orphan_obj_df["instance_object"],
            "objectname2": orphan_obj_df["objectname2"],
            "objectname1": orphan_obj_df["objectname1"],
            "access_level": "NA",
            "role": "NA",
            "relationship": "orphan",
            "GrantType": "NA",
        }
    )

    orphan_out = orphan_out[FINAL_COLS]
    orphan_out.to_csv(ORPHAN_CSV, index=False)

    # ------------------------------
    # UPDATE SESSION STATE
    # ------------------------------

    state["artifacts"] = {
        "processed": FINAL_ACCESS_CSV,
        "no_access": NO_ACCESS_CSV,
        "orphan": ORPHAN_CSV,
    }

    state["artifacts_ready"] = True

    return None

