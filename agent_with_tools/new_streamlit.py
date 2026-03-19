# import streamlit as st
# import uuid
# import asyncio
# from dotenv import load_dotenv
# import pandas as pd
# import os
# import networkx as nx
# from pyvis.network import Network
# import tempfile

# load_dotenv()

# from agent_with_tools.runner import run_agent, load_chat_history
# from agent_with_tools.helpers import (
#     get_trimmed_dataframe,
#     save_full_conversation,
#     replace_dataset,
# )
# from agent_with_tools.runner import get_all_users


# # =============================
# # GRAPH HELPERS
# # =============================

# def build_graph_from_df(df, perspective="user"):
#     G = nx.Graph()

#     for _, row in df.iterrows():
#         user  = str(row["user"])
#         role  = str(row["role"])
#         asset = str(row["Asset_Name"])

#         has_role = role and role != "nan" and role != "NA"

#         if perspective == "asset":
#             if has_role:
#                 G.add_edge(asset, role)
#                 G.add_edge(role, user)
#             else:
#                 G.add_edge(asset, user)
#         else:
#             if has_role:
#                 G.add_edge(user, role)
#                 G.add_edge(role, asset)
#             else:
#                 G.add_edge(user, asset)

#     return G



# def show_graph(G, center=None, kind=None):
#     net = Network(
#         height="700px",
#         width="100%",
#         bgcolor="#ffffff",
#         font_color="black",
#     )
#     net.barnes_hut()

#     COLOR_MAP = {
#         "user":      "blue",
#         "asset":     "orange",
#         "role":      "purple",
#         "ambiguous": "red",
#     }

#     for n in G.nodes():
#         if n == center:
#             color = COLOR_MAP.get(kind, "red")
#             net.add_node(
#                 n,
#                 label=n,
#                 title=n,
#                 color=color,
#                 size=30,
#                 font={"size": 16, "color": "black", "bold": True},
#             )
#         else:
#             net.add_node(
#                 n,
#                 label=n,
#                 title=n,
#                 size=15,
#                 font={"size": 14, "color": "black"},
#             )

#     for u, v in G.edges():
#         net.add_edge(u, v)

#     # Force vis.js options to keep labels always visible
#     net.set_options("""
#     {
#         "nodes": {
#             "font": {
#                 "size": 14,
#                 "color": "black"
#             },
#             "scaling": {
#                 "label": {
#                     "enabled": true,
#                     "min": 14,
#                     "max": 16
#                 }
#             }
#         },
#         "edges": {
#             "smooth": {
#                 "type": "continuous"
#             }
#         },
#         "physics": {
#             "barnesHut": {
#                 "gravitationalConstant": -8000,
#                 "springLength": 200
#             }
#         }
#     }
#     """)

#     tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".html")
#     net.save_graph(tmp.name)
#     return tmp.name

# def render_graph(G, center, kind, height=700):
#     html_file = show_graph(G, center=center, kind=kind)
#     with open(html_file, "r", encoding="utf-8") as f:
#         html = f.read()
#     st.components.v1.html(html, height=height, scrolling=True)


# # =============================
# # FILTER HELPER
# # =============================

# def filter_df_for_value(df, value):
#     value = value.upper().strip()

#     user_match  = df["user"].str.upper() == value
#     asset_match = df["Asset_Name"].str.upper() == value

#     is_user  = user_match.any()
#     is_asset = asset_match.any()

#     if is_user and not is_asset:
#         return df[user_match], "user"

#     if is_asset and not is_user:
#         asset_df = df[asset_match]
#         # Exclude users whose RAW value starts with the asset name
#         # e.g. IS_CRM_STG_SIU_USER raw starts with IS_CRM → exclude
#         asset_df = asset_df[
#             ~asset_df["user_raw"].str.upper().str.startswith(value)
#         ]
#         if asset_df.empty:
#             return None, None
#         return asset_df, "asset"

#     if is_user and is_asset:
#         user_df  = df[user_match]
#         asset_df = df[asset_match]
#         # Same exclusion for asset perspective
#         asset_df = asset_df[
#             ~asset_df["user_raw"].str.upper().str.startswith(value)
#         ]
#         combined = pd.concat([user_df, asset_df]).drop_duplicates()
#         return combined, "ambiguous"

#     role_df = df[df["role"].astype(str).str.upper() == value]
#     if not role_df.empty:
#         return role_df, "role"

#     return None, None

# # =============================
# # PAGE CONFIG
# # =============================

# st.set_page_config(page_title="Object Map", layout="wide")
# st.title("Object Dependency & Consumer Map")

# if "page" not in st.session_state:
#     st.session_state.page = "chat"

# USER_ID = "default_user"

# if "session_id" not in st.session_state:
#     st.session_state.session_id = ""

# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []


# def render_assistant(text):
#     st.markdown(
#         f"""
#         <div style="
#             background-color:#e6f4ea;
#             padding:12px;
#             border-radius:10px;
#             border-left:5px solid #2e7d32;
#             color:#1b5e20;
#             font-weight:500;
#         ">
#         {text}
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )


# # =============================
# # TOP RIGHT BUTTON
# # =============================

# col1, col2 = st.columns([8, 2])

# with col2:
#     if st.session_state.page == "chat":
#         if st.button("🔗 Link Analysis", key="link_analysis_btn"):
#             st.session_state.page = "link"
#             st.rerun()
#             st.stop()
#     else:
#         if st.button("⬅ Back to Chat", key="back_to_chat_btn"):
#             st.session_state.page = "chat"
#             st.rerun()
#             st.stop()


# # =============================
# # SIDEBAR
# # =============================

# with st.sidebar:
#     st.header("Session Control")

#     options = get_all_users()

#     session_input = st.selectbox(
#         "Select Session ID",
#         options,
#         index=None,
#         placeholder="Search",
#     )

#     if st.button("Start / Resume Session", key="start_session_btn"):
#         if session_input:
#             st.session_state.session_id = session_input
#         else:
#             st.session_state.session_id = str(uuid.uuid4())

#         history = load_chat_history(st.session_state.session_id)
#         st.session_state.chat_history = history
#         st.success(f"Session: {st.session_state.session_id}")

#     st.markdown("---")
#     st.header("Dataset Management")

#     subject_file = st.file_uploader("Upload Subject", type=["xlsx"])
#     object_file  = st.file_uploader("Upload Object",  type=["xlsx"])
#     confirm_replace = st.checkbox("Confirm replace")

#     if st.button("Upload Dataset", key="upload_dataset_btn"):
#         if not subject_file or not object_file:
#             st.warning("Upload both files")
#             st.stop()
#         if not confirm_replace:
#             st.warning("Confirm replace")
#             st.stop()

#         replace_dataset(subject_file, object_file)
#         st.success("Dataset updated")
#         st.session_state.chat_history = []


# # =============================
# # LINK PAGE
# # =============================

# if st.session_state.page == "link":
#     st.header("Link Analysis")

#     try:
#         df = get_trimmed_dataframe()
#         if df is None:
#             raise ValueError("No data")
#     except Exception:
#         st.warning("Processed data not found")
#         st.stop()

#     value = st.text_input("Enter User / Role / Asset")

#     if value:  # ← correct indentation, not nested
#         result_df, kind = filter_df_for_value(df, value)

#         if result_df is None:
#             st.warning("No records found")
#             st.stop()

#         display_cols = ["user", "role", "Asset_Name"]
#         value_upper  = value.upper().strip()

#         # -------------------------
#         # USER
#         # -------------------------
#         if kind == "user":
#             st.subheader(f"Assets accessible by {value}")
#             st.dataframe(result_df[display_cols], use_container_width=True)
#             G = build_graph_from_df(result_df, perspective="user")
#             render_graph(G, center=value, kind="user")

#         # -------------------------
#         # ROLE
#         # -------------------------
#         elif kind == "role":
#             st.subheader(f"Users with role {value}")
#             st.dataframe(result_df[display_cols], use_container_width=True)
#             G = build_graph_from_df(result_df, perspective="user")
#             render_graph(G, center=value, kind="role")

#         # -------------------------
#         # ASSET
#         # -------------------------
#         elif kind == "asset":
#             st.subheader(f"Users with access to {value}")
#             st.dataframe(result_df[display_cols], use_container_width=True)
#             G = build_graph_from_df(result_df, perspective="asset")
#             render_graph(G, center=value, kind="asset")

#         # -------------------------
#         # AMBIGUOUS
#         # -------------------------
#         elif kind == "ambiguous":
#             st.info(f"'{value}' exists as both a User and an Asset — showing both perspectives.")

#             user_rows  = result_df[result_df["user"].str.upper() == value_upper]
#             asset_rows = result_df[result_df["Asset_Name"].str.upper() == value_upper]

#             st.subheader(f"As USER — assets accessible by {value}")
#             st.dataframe(user_rows[display_cols], use_container_width=True)
#             G_user = build_graph_from_df(user_rows, perspective="user")
#             render_graph(G_user, center=value, kind="user", height=500)

#             st.markdown("---")

#             st.subheader(f"As ASSET — users with access to {value}")
#             st.dataframe(asset_rows[display_cols], use_container_width=True)
#             G_asset = build_graph_from_df(asset_rows, perspective="asset")
#             render_graph(G_asset, center=value, kind="asset", height=500)

#     st.stop()


# # =============================
# # CHAT PAGE
# # =============================

# for msg in st.session_state.chat_history:
#     with st.chat_message(msg["role"]):
#         if msg["role"] == "assistant":
#             render_assistant(msg["content"])
#         else:
#             st.markdown(msg["content"])

# prompt = st.chat_input("Type your message...")

# if prompt:
#     if not st.session_state.session_id:
#         st.warning("Start session first")
#         st.stop()

#     with st.chat_message("user"):
#         st.markdown(prompt)

#     st.session_state.chat_history.append({"role": "user", "content": prompt})

#     with st.spinner("Thinking..."):
#         try:
#             response = asyncio.run(
#                 run_agent(prompt, st.session_state.session_id)
#             )
#             st.session_state.temp_csv_updated = True
#         except Exception as e:
#             st.error(f"Agent failed: {e}")
#             st.stop()

#     with st.chat_message("assistant"):
#         render_assistant(response)

#         temp_path = "temp.csv"
#         if (
#             st.session_state.get("temp_csv_updated")
#             and os.path.exists(temp_path)
#         ):
#             if st.button("📊 Visualize last dataframe", key="visualize_btn"):
#                 df = pd.read_csv(temp_path)
#                 st.dataframe(df)

#     st.session_state.chat_history.append({"role": "assistant", "content": response})


# # =============================
# # DOWNLOAD CHAT
# # =============================

# if st.session_state.chat_history:
#     if st.button("⬇ Download Conversation", key="download_btn"):
#         file_path, file_name = save_full_conversation(
#             st.session_state.chat_history,
#             USER_ID,
#             st.session_state.session_id,
#         )
#         with open(file_path, "rb") as f:
#             st.download_button(
#                 label="Download",
#                 data=f,
#                 file_name=file_name,
#                 mime="text/plain",
#                 key="download_conv_btn",
#             )


import streamlit as st
import uuid
import asyncio
from dotenv import load_dotenv
import pandas as pd
import os
import networkx as nx
from pyvis.network import Network
import tempfile

load_dotenv()

from agent_with_tools.runner import run_agent, load_chat_history
from agent_with_tools.helpers import (
    get_trimmed_dataframe,
    save_full_conversation,
    replace_dataset,
)
from agent_with_tools.runner import get_all_users


# =============================
# GRAPH HELPERS
# =============================

def build_graph_from_df(df, perspective="user"):
    G = nx.Graph()

    for _, row in df.iterrows():
        user  = str(row["user"])
        role  = str(row["role"])
        asset = str(row["Asset_Name"])

        has_role = role and role != "nan" and role != "NA"
        edge_label = role if has_role else ""

        if perspective == "asset":
            # Asset is hub — users are spokes, role shown on edge
            G.add_edge(asset, user, title=edge_label, label=edge_label)
        else:
            # User is hub — assets are spokes, role shown on edge
            G.add_edge(user, asset, title=edge_label, label=edge_label)

    return G


def show_graph(G, center=None, kind=None):
    net = Network(
        height="700px",
        width="100%",
        bgcolor="#ffffff",
        font_color="black",
    )
    net.barnes_hut()

    COLOR_MAP = {
        "user":      "blue",
        "asset":     "orange",
        "role":      "purple",
        "ambiguous": "red",
    }

    for n in G.nodes():
        if n == center:
            color = COLOR_MAP.get(kind, "red")
            net.add_node(
                n,
                label=n,
                title=n,
                color=color,
                size=30,
                font={"size": 16, "color": "black", "bold": True},
            )
        else:
            net.add_node(
                n,
                label=n,
                title=n,
                size=15,
                font={"size": 14, "color": "black"},
            )

    for u, v, data in G.edges(data=True):
        edge_label = data.get("label", "")
        edge_title = data.get("title", "")
        net.add_edge(u, v, label=edge_label, title=edge_title)

    net.set_options("""
    {
        "nodes": {
            "font": {
                "size": 14,
                "color": "black"
            },
            "scaling": {
                "label": {
                    "enabled": true,
                    "min": 14,
                    "max": 16
                }
            }
        },
        "edges": {
            "font": {
                "size": 11,
                "color": "gray",
                "align": "middle"
            },
            "smooth": {
                "type": "continuous"
            }
        },
        "physics": {
            "barnesHut": {
                "gravitationalConstant": -8000,
                "springLength": 200
            }
        }
    }
    """)

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".html")
    net.save_graph(tmp.name)
    return tmp.name


def render_graph(G, center, kind, height=700):
    html_file = show_graph(G, center=center, kind=kind)
    with open(html_file, "r", encoding="utf-8") as f:
        html = f.read()
    st.components.v1.html(html, height=height, scrolling=True)


# =============================
# FILTER HELPER
# =============================

def filter_df_for_value(df, value):
    value = value.upper().strip()

    user_match  = df["user"].str.upper() == value
    asset_match = df["Asset_Name"].str.upper() == value

    is_user  = user_match.any()
    is_asset = asset_match.any()

    if is_user and not is_asset:
        return df[user_match], "user"

    if is_asset and not is_user:
        asset_df = df[asset_match]
        # Exclude users whose RAW value starts with the asset name
        asset_df = asset_df[
            ~asset_df["user_raw"].str.upper().str.startswith(value)
        ]
        if asset_df.empty:
            return None, None
        return asset_df, "asset"

    if is_user and is_asset:
        user_df  = df[user_match]
        asset_df = df[asset_match]
        # # ← FIXED: remove same rows from BOTH user_df and asset_df
        # user_df  = user_df[user_df["user"].str.upper() != user_df["Asset_Name"].str.upper()]
        # asset_df = asset_df[asset_df["user"].str.upper() != asset_df["Asset_Name"].str.upper()]
         #droping rows where IS_CRM is accessing itself as an asset
        user_df = user_df[
            ~user_df["asset_raw"].str.upper().str.startswith(value)
        ]
        #droping rows where IS_CRM is accessing itself as a user
        asset_df = asset_df[
            ~asset_df["user_raw"].str.upper().str.startswith(value)
        ]
        combined = pd.concat([user_df, asset_df]).drop_duplicates()
        return combined, "ambiguous"

    role_df = df[df["role"].astype(str).str.upper() == value]
    if not role_df.empty:
        return role_df, "role"

    return None, None


# =============================
# PAGE CONFIG
# =============================

st.set_page_config(page_title="Object Map", layout="wide")
st.title("Object Dependency & Consumer Map")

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


# =============================
# TOP RIGHT BUTTON
# =============================

col1, col2 = st.columns([8, 2])

with col2:
    if st.session_state.page == "chat":
        if st.button("🔗 Link Analysis", key="link_analysis_btn"):
            st.session_state.page = "link"
            st.rerun()
            st.stop()
    else:
        if st.button("⬅ Back to Chat", key="back_to_chat_btn"):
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

    if st.button("Start / Resume Session", key="start_session_btn"):
        if session_input:
            st.session_state.session_id = session_input
        else:
            st.session_state.session_id = str(uuid.uuid4())

        history = load_chat_history(st.session_state.session_id)
        st.session_state.chat_history = history
        st.success(f"Session: {st.session_state.session_id}")

    st.markdown("---")
    st.header("Dataset Management")

    subject_file = st.file_uploader("Upload Subject", type=["xlsx"])
    object_file  = st.file_uploader("Upload Object",  type=["xlsx"])
    confirm_replace = st.checkbox("Confirm replace")

    if st.button("Upload Dataset", key="upload_dataset_btn"):
        if not subject_file or not object_file:
            st.warning("Upload both files")
            st.stop()
        if not confirm_replace:
            st.warning("Confirm replace")
            st.stop()

        replace_dataset(subject_file, object_file)
        st.success("Dataset updated")
        st.session_state.chat_history = []


if st.session_state.page == "link":
    st.header("Link Analysis")

    try:
        df = get_trimmed_dataframe()
        if df is None:
            raise ValueError("No data")
    except Exception:
        st.warning("Processed data not found")
        st.stop()

    value = st.text_input("Enter User / Role / Asset")

    if value:
        with st.spinner("Loading..."):
            result_df, kind = filter_df_for_value(df, value)

        if result_df is None:
            st.warning("No records found")
            st.stop()

        display_cols = ["user", "role", "Asset_Name"]
        value_upper  = value.upper().strip()


        if kind == "user":
            st.subheader(f"Assets accessible by {value}")
            st.dataframe(result_df[display_cols], use_container_width=True)
            G = build_graph_from_df(result_df, perspective="user")
            render_graph(G, center=value, kind="user")


        elif kind == "role":
            st.subheader(f"Users with role {value}")
            st.dataframe(result_df[display_cols], use_container_width=True)
            G = build_graph_from_df(result_df, perspective="user")
            render_graph(G, center=value, kind="role")


        elif kind == "asset":
            st.subheader(f"Users with access to {value}")
            st.dataframe(result_df[display_cols], use_container_width=True)
            G = build_graph_from_df(result_df, perspective="asset")
            render_graph(G, center=value, kind="asset")

        elif kind == "ambiguous":
            st.info(f"'{value}' exists as both a User and an Asset — showing both perspectives.")

            user_rows  = result_df[result_df["user"].str.upper() == value_upper]
            asset_rows = result_df[result_df["Asset_Name"].str.upper() == value_upper]

            st.subheader(f"As USER — assets accessible by {value}")
            st.dataframe(user_rows[display_cols], use_container_width=True)
            G_user = build_graph_from_df(user_rows, perspective="user")
            render_graph(G_user, center=value, kind="user", height=500)

            st.markdown("---")

            st.subheader(f"As ASSET — users with access to {value}")
            st.dataframe(asset_rows[display_cols], use_container_width=True)
            G_asset = build_graph_from_df(asset_rows, perspective="asset")
            render_graph(G_asset, center=value, kind="asset", height=500)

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

prompt = st.chat_input("Type your message...")

if prompt:
    if not st.session_state.session_id:
        st.warning("Start session first")
        st.stop()

    with st.chat_message("user"):
        st.markdown(prompt)

    st.session_state.chat_history.append({"role": "user", "content": prompt})

    with st.spinner("Thinking..."):
        try:
            response = asyncio.run(
                run_agent(prompt, st.session_state.session_id)
            )
            st.session_state.temp_csv_updated = True
        except Exception as e:
            st.error(f"Agent failed: {e}")
            st.stop()

    with st.chat_message("assistant"):
        render_assistant(response)

        temp_path = "temp.csv"
        if (
            st.session_state.get("temp_csv_updated")
            and os.path.exists(temp_path)
        ):
            if st.button("📊 Visualize last dataframe", key="visualize_btn"):
                df = pd.read_csv(temp_path)
                st.dataframe(df)

    st.session_state.chat_history.append({"role": "assistant", "content": response})


# =============================
# DOWNLOAD CHAT
# =============================

if st.session_state.chat_history:
    if st.button("⬇ Download Conversation", key="download_btn"):
        file_path, file_name = save_full_conversation(
            st.session_state.chat_history,
            USER_ID,
            st.session_state.session_id,
        )
        with open(file_path, "rb") as f:
            st.download_button(
                label="Download",
                data=f,
                file_name=file_name,
                mime="text/plain",
                key="download_conv_btn",
            )