import os
import datetime
import pandas as pd
BASE_DIR = os.path.dirname(__file__)

import shutil

RAW_DATA_DIR = os.path.join(BASE_DIR, "raw_data")
ARTIFACT_DIR = os.path.join(BASE_DIR, "input_artifacts")

SUBJECT_FILE = "SOLLIST_SubjectResult.xlsx"
OBJECT_FILE = "SOLLIST_ObjectResult.xlsx"

def get_session_folder(user_id, session_id):
    """
    Create and return the session output folder

    output_artifacts/<user_id>/<session_id>/
    """

    session_dir = os.path.join(
        BASE_DIR,
        "output_artifacts",
        user_id,
        session_id
    )

    os.makedirs(session_dir, exist_ok=True)

    return session_dir

def save_full_conversation(chat_history, user_id, session_id):
    """
    Save full conversation to a text file
    """
    session_dir = get_session_folder(user_id, session_id)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    file_name = f"conversation_{timestamp}.txt"
    file_path = os.path.join(session_dir, file_name)

    with open(file_path, "w", encoding="utf-8") as f:

        f.write("Conversation Log\n")
        f.write("=" * 60 + "\n\n")

        for msg in chat_history:

            role = msg["role"]
            content = msg["content"]

            if role == "user":
                f.write(f"User: {content}\n\n")
            else:
                f.write(f"Agent: {content}\n\n")
    return file_path, file_name


def replace_dataset(subject_file, object_file):
    """
    Replace raw dataset and invalidate artifacts.

    Used by Streamlit uploader.

    Steps:
    1. Delete existing raw_data files
    2. Save new uploaded files
    3. Delete artifacts so preprocessing reruns
    """

    os.makedirs(RAW_DATA_DIR, exist_ok=True)
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
#clear old uploads
    for f in os.listdir(RAW_DATA_DIR):
        path = os.path.join(RAW_DATA_DIR, f)
        if os.path.isfile(path):
            os.remove(path)
#save new uploads
    subject_path = os.path.join(RAW_DATA_DIR, SUBJECT_FILE)
    object_path = os.path.join(RAW_DATA_DIR, OBJECT_FILE)

    with open(subject_path, "wb") as f:
        f.write(subject_file.getbuffer())

    with open(object_path, "wb") as f:
        f.write(object_file.getbuffer())

#delete
    for f in os.listdir(ARTIFACT_DIR):
        path = os.path.join(ARTIFACT_DIR, f)
        if os.path.isfile(path):
            os.remove(path)

    return {
        "subject": subject_path,
        "object": object_path
    }



def get_trimmed_dataframe():
    csv_path = os.path.join(ARTIFACT_DIR, "master_output.csv")

    if not os.path.exists(csv_path):
        return None

    df = pd.read_csv(csv_path)

    def trim(value, segments=2):
        parts = str(value).split("_")
        return "_".join(parts[:segments])

    # def get_asset_name(row):
    #     role = row["group"]
    #     if pd.isna(role) or str(role).upper() == "NA":
    #         return trim(row["object"])
    #     return trim(role) 
    def get_asset_name(row):
        if row["grant_type"] == "direct":
            return trim(row["object"])
        return trim(row["group"])

    trimmed_df = pd.DataFrame({
        "user":      df["user"].apply(trim),
        "Asset_Name": df.apply(get_asset_name, axis=1),
        "role":      df["group"],
        "user_raw":  df["user"],           # full original user string
        "asset_raw": df["object"],    # full original asset string
    })

    return trimmed_df

def search_trimmed_dataframe(trimmed_df, search_input):
    """
    Search trimmed dataframe by user or Asset_Name.
    Returns a dict with user_result and asset_result dataframes.
    """
    search_input = search_input.strip()

    user_match  = trimmed_df[trimmed_df["user"] == search_input]
    asset_match = trimmed_df[trimmed_df["Asset_Name"] == search_input]

    user_result  = None
    asset_result = None

    if not user_match.empty:
        user_result = user_match[["Asset_Name", "role", "instance_subject"]].drop_duplicates().reset_index(drop=True)

    if not asset_match.empty:
        asset_result = asset_match[["user", "role", "instance_subject"]].drop_duplicates().reset_index(drop=True)

    return {
        "search_input": search_input,
        "user_result":  user_result,
        "asset_result": asset_result,
    }
 

#write a function taking the processed_master.csv artifact and trim columns "instance_subject", "user", "role" to first 6 characters, and return the trimmed dataframe. This is for better visualization in Streamlit app.
# import pandas as pd
# artifact = os.path.join(ARTIFACT_DIR, "processed_master.csv")
# def trim_master_csv(artifact):
#     df = pd.read_csv(artifact)
#     for col in ["instance_subject", "user", "role"]:
#         if col in df.columns:
#             df[col] = df[col].astype(str).str[:6]

#     return df