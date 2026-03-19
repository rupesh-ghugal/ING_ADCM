
# import streamlit as st
# import uuid
# import asyncio
# from dotenv import load_dotenv
# import pandas as pd
# import os

# load_dotenv()

# from agent_with_tools.runner import run_agent, load_chat_history
# from agent_with_tools.helpers import get_trimmed_dataframe, save_full_conversation, replace_dataset
# from agent_with_tools.runner import get_all_users

# st.set_page_config(page_title="Object Map ", layout="wide")
# st.title("Object Dependency & Consumer Map")

# # if st.button("🔗 Link Analysis"):
# #     try:
# #         trimmed_df = get_trimmed_dataframe()
# #         st.session_state["trimmed_df"] = trimmed_df
# #         st.session_state["show_link_analysis"] = True
# #     except FileNotFoundError as e:
# #         st.error(str(e))

# # if st.session_state.get("show_link_analysis") and "trimmed_df" in st.session_state:
# #     st.markdown("---")
# #     st.subheader("🔗 Link Analysis — Trimmed Data")
# #     trimmed_df = st.session_state["trimmed_df"]
# #     st.success(f"Loaded {len(trimmed_df)} rows")

# #     search_input = st.text_input(
# #         "Enter a User or Asset Name to search",
# #         placeholder="e.g. DM_VTX or BE_DM_BBS"
# #     )

# #     if search_input:
# #         results = search_trimmed_dataframe(trimmed_df, search_input)

# #         if results["user_result"] is not None:
# #             st.markdown(f"### 👤 Assets that `{search_input}` has access to:")
# #             st.success(f"{len(results['user_result'])} record(s) found")
# #             st.dataframe(results["user_result"], use_container_width=True)

# #         if results["asset_result"] is not None:
# #             st.markdown(f"### 🗂️ Roles and Users linked to asset `{search_input}`:")
# #             st.success(f"{len(results['asset_result'])} record(s) found")
# #             st.dataframe(results["asset_result"], use_container_width=True)

# #         if results["user_result"] is None and results["asset_result"] is None:
# #             st.warning(f"No results found for '{search_input}'.")

# #     st.markdown("---")


# USER_ID = "default_user"

# if "session_id" not in st.session_state:
#     st.session_state.session_id = ""

# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []

# def render_assistant(text):
#     # Fixed HTML so the green box actually renders
#     st.markdown(
#         f"""
#         <div style="
#             background-color: #e6f4ea;
#             padding: 12px;
#             border-radius: 10px;
#             border-left: 5px solid #2e7d32;
#             color: #1b5e20;
#             font-weight: 500;
#         ">
#         {text}
#         </div>
#         """,
#         unsafe_allow_html=True
#     )

# # Sidebar
# # with st.sidebar:
# #     st.header("Session Control")
# #     options=get_all_users()
# #     session_input = st.selectbox(
# #         "Select a Session ID (leave blank for new)",
# #         options,
# #         index=None,
# #         placeholder="Type to search"
# #     )

# #     if st.button("Start / Resume Session"):

# #         if session_input:
# #             st.session_state.session_id = session_input.strip()
# #         else:
# #             st.session_state.session_id = str(uuid.uuid4())

# #         history = load_chat_history(st.session_state.session_id)
# #         st.session_state.chat_history = history

# #         st.success(f"Session: {st.session_state.session_id}")


# with st.sidebar:
#     st.header("Session Control")

#     options = get_all_users()

#     session_input = st.selectbox(
#         "Select a Session ID (leave blank for new)",
#         options,
#         index=None,
#         placeholder="Type to search"
#     )

#     if st.button("Start / Resume Session"):

#         if session_input:
#             st.session_state.session_id = session_input.strip()
#         else:
#             st.session_state.session_id = str(uuid.uuid4())

#         history = load_chat_history(st.session_state.session_id)
#         st.session_state.chat_history = history

#         st.success(f"Session: {st.session_state.session_id}")

#     # ------------------------------------
#     # DATASET MANAGEMENT
#     # ------------------------------------

#     st.markdown("---")
#     st.header("Dataset Management")

#     subject_file = st.file_uploader(
#         "Upload SOLLIST Subject File",
#         type=["xlsx"],
#         key="subject_upload"
#     )

#     object_file = st.file_uploader(
#         "Upload SOLLIST Object File",
#         type=["xlsx"],
#         key="object_upload"
#     )

#     confirm_replace = st.checkbox(
#         "Confirm replacing existing dataset"
#     )

#     if st.button("Upload New Dataset"):

#         if not subject_file or not object_file:
#             st.warning("Please upload both Subject and Object files.")
#             st.stop()

#         if not confirm_replace:
#             st.warning("Please confirm dataset replacement.")
#             st.stop()

#         try:

#             replace_dataset(subject_file, object_file)

#             st.success(
#                 "New dataset uploaded successfully. "
#                 "Processing will run automatically on next query."
#             )

#             #reset chat history so old answers don't confuse user
#             st.session_state.chat_history = []

#         except Exception as e:
#             st.error(f"Dataset upload failed: {e}")
# # Display history
# for msg in st.session_state.chat_history:
#     with st.chat_message(msg["role"]):
#         if msg["role"] == "assistant":
#             render_assistant(msg["content"])
#         else:
#             st.markdown(msg["content"])

# # Chat Input
# if prompt := st.chat_input("Type your message..."):

#     if not st.session_state.session_id:
#         st.warning("Start or resume a session first.")
#         st.stop()

#     # Show user message
#     with st.chat_message("user"):
#         st.markdown(prompt)

#     st.session_state.chat_history.append({
#         "role": "user",
#         "content": prompt
#     })

#     # Run agent with spinner and error handling
#     with st.spinner("Thinking..."):
#         try:
#             response = asyncio.run(
#                 run_agent(prompt, st.session_state.session_id)
#             )
#             st.session_state.temp_csv_updated = True
#         except Exception as e:
#             st.error(f"Agent failed: {e}")
#             st.stop()

#     # Show assistant message (green)
#     with st.chat_message("assistant"):
#         render_assistant(response)
#         # ✅ show visualize button on right panel
#         temp_path = "temp.csv"

#         if (st.session_state.get("temp_csv_updated") and os.path.exists(temp_path)):
#             if st.button("📊 Visualize last dataframe"):
#                 df = pd.read_csv(temp_path)
#                 st.dataframe(df)

#     st.session_state.chat_history.append({
#         "role": "assistant",
#         "content": response
#     })
#     # Download conversation
# # ---------------------------

# if st.session_state.chat_history:

#     if st.button("⬇ Download Full Conversation"):

#         file_path, file_name = save_full_conversation(
#             st.session_state.chat_history,
#             USER_ID,
#             st.session_state.session_id
#         )

#         with open(file_path, "rb") as f:

#             st.download_button(
#                 label="Click to Download File",
#                 data=f,
#                 file_name=file_name,
#                 mime="text/plain"
#             )


import streamlit as st
import uuid
import asyncio
from dotenv import load_dotenv
import pandas as pd
import os

load_dotenv()

from agent_with_tools.runner import run_agent, load_chat_history
from agent_with_tools.helpers import (
    get_trimmed_dataframe,
    save_full_conversation,
    replace_dataset,
)
from agent_with_tools.runner import get_all_users


st.set_page_config(page_title="Object Map", layout="wide")
st.title("Object Dependency & Consumer Map")


# -----------------------------
# PAGE STATE
# -----------------------------

if "page" not in st.session_state:
    st.session_state.page = "chat"

USER_ID = "default_user"

if "session_id" not in st.session_state:
    st.session_state.session_id = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


def render_assistant(text):
    st.markdown(
        f"""
        <div style="
            background-color:#e6f4ea;
            padding:12px;
            border-radius:10px;
            border-left:5px solid #2e7d32;
            color:#1b5e20;
            font-weight:500;
        ">
        {text}
        </div>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------
# TOP RIGHT BUTTON
# -----------------------------

col1, col2 = st.columns([8, 2])

with col2:

    if st.session_state.page == "chat":

        if st.button("🔗 Link Analysis"):
            st.session_state.page = "link"
            st.rerun()
            st.stop()

    else:

        if st.button("⬅ Back to Chat"):
            st.session_state.page = "chat"
            st.rerun()
            st.stop()


# =============================
# SIDEBAR
# =============================

with st.sidebar:

    st.header("Session Control")

    options = get_all_users()

    session_input = st.selectbox(
        "Select Session ID",
        options,
        index=None,
        placeholder="Search",
    )

    if st.button("Start / Resume Session"):

        if session_input:
            st.session_state.session_id = session_input
        else:
            st.session_state.session_id = str(uuid.uuid4())

        history = load_chat_history(
            st.session_state.session_id
        )

        st.session_state.chat_history = history

        st.success(
            f"Session: {st.session_state.session_id}"
        )

    # ------------------------
    # DATASET
    # ------------------------

    st.markdown("---")
    st.header("Dataset Management")

    subject_file = st.file_uploader(
        "Upload Subject",
        type=["xlsx"],
    )

    object_file = st.file_uploader(
        "Upload Object",
        type=["xlsx"],
    )

    confirm_replace = st.checkbox(
        "Confirm replace"
    )

    if st.button("Upload Dataset"):

        if not subject_file or not object_file:
            st.warning("Upload both files")
            st.stop()

        if not confirm_replace:
            st.warning("Confirm replace")
            st.stop()

        replace_dataset(
            subject_file,
            object_file,
        )

        st.success("Dataset updated")

        st.session_state.chat_history = []


# =============================
# LINK PAGE FIRST (IMPORTANT)
# =============================

if st.session_state.page == "link":

    st.header("Link Analysis")

    try:
        trimmed_df = get_trimmed_dataframe()
    except Exception:
        st.warning("Processed data not found")
        st.stop()

    value = st.text_input(
        "Enter User / Role / Asset"
    )

    if value:

        df = trimmed_df

        result = df[
            df["user"].str.contains(
                value,
                case=False,
                na=False,
            )
            | df["role"]
            .astype(str)
            .str.contains(
                value,
                case=False,
                na=False,
            )
            | df["Asset_Name"].str.contains(
                value,
                case=False,
                na=False,
            )
        ]

        if result.empty:
            st.warning("No records found")
        else:
            st.success(f"{len(result)} records")
            st.dataframe(
                result,
                use_container_width=True,
            )

    st.stop()


# =============================
# CHAT PAGE
# =============================

for msg in st.session_state.chat_history:

    with st.chat_message(msg["role"]):

        if msg["role"] == "assistant":
            render_assistant(msg["content"])
        else:
            st.markdown(msg["content"])


prompt = st.chat_input(
    "Type your message..."
)

if prompt:

    if not st.session_state.session_id:

        st.warning(
            "Start session first"
        )

        st.stop()

    with st.chat_message("user"):
        st.markdown(prompt)

    st.session_state.chat_history.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    with st.spinner("Thinking..."):

        try:

            response = asyncio.run(
                run_agent(
                    prompt,
                    st.session_state.session_id,
                )
            )

            st.session_state.temp_csv_updated = True

        except Exception as e:

            st.error(
                f"Agent failed: {e}"
            )

            st.stop()

    with st.chat_message("assistant"):

        render_assistant(response)

        temp_path = "temp.csv"

        if (
            st.session_state.get(
                "temp_csv_updated"
            )
            and os.path.exists(
                temp_path
            )
        ):

            if st.button(
                "📊 Visualize last dataframe"
            ):

                df = pd.read_csv(
                    temp_path
                )

                st.dataframe(df)

    st.session_state.chat_history.append(
        {
            "role": "assistant",
            "content": response,
        }
    )


# =============================
# DOWNLOAD CHAT
# =============================

if st.session_state.chat_history:

    if st.button("⬇ Download Conversation"):
        file_path, file_name = (
            save_full_conversation(
                st.session_state.chat_history,
                USER_ID,
                st.session_state.session_id,
            )
        )

        with open(file_path,"rb",) as f:
            st.download_button(label="Download",data=f,file_name=file_name,mime="text/plain",)