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
    save_full_conversation,
    replace_dataset,
)
from agent_with_tools.runner import get_all_users


# =============================
# LINK ANALYSIS — DATA HELPERS
# =============================

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.join(BASE_DIR, "input_artifacts", "processed_master.csv")


@st.cache_data
def load_raw_df():
    if not os.path.exists(MASTER_CSV):
        return None
    return pd.read_csv(MASTER_CSV)


def trim(value, segments=2):
    parts = str(value).split("_")
    return "_".join(parts[:segments])


def get_trimmed_df(raw_df, source_col, dest_col):
    result = pd.DataFrame()
    result["user_raw"]   = raw_df["user"]
    result["asset_raw"]  = raw_df["object"]
    result["grant_type"] = raw_df["grant_type"]

    if source_col == "user" or dest_col == "user":
        result["user"] = raw_df["user"].apply(trim)

    if source_col == "object" or dest_col == "object":
        result["Asset_Name"] = raw_df.apply(
            lambda row: trim(row["object"]) if row["grant_type"] == "direct" else trim(row["group"]),
            axis=1
        )

    if source_col == "group" or dest_col == "group":
        result["role"] = raw_df["group"].apply(trim)

    return result


# =============================
# GRAPH HELPERS
# =============================

def build_graph(df, source_col, dest_col, source_value):
    G = nx.Graph()
    for _, row in df.iterrows():
        src  = str(row[source_col])
        dest = str(row[dest_col])
        if src and dest and src != "nan" and dest != "nan":
            G.add_edge(src, dest)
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
        "user":  "blue",
        "role":  "purple",
        "Asset_Name": "orange",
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

    for u, v in G.edges():
        net.add_edge(u, v)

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
# COLUMN MAP
# =============================

COL_MAP = {
    "User":       "user",
    "Role":       "group",
    "Asset Name": "object",
}


# =============================
# FILTER HELPER
# =============================

def filter_and_clean(df, source_col, dest_col, source_value):
    """
    Filter df where source_col == source_value,
    then exclude destination rows where dest value
    starts with source_value (self-reference).
    """
    source_value = source_value.upper().strip()

    mask = df[source_col].str.upper() == source_value
    filtered = df[mask].copy()

    if filtered.empty:
        return None

    raw_col_map = {
        "user":   "user_raw",
        "object": "asset_raw",
        "group":  None,
    }

    dest_raw = raw_col_map.get(dest_col)

    if dest_raw and dest_raw in filtered.columns:
        filtered = filtered[
            ~filtered[dest_raw].str.upper().str.startswith(source_value)
        ]

    if filtered.empty:
        return None

    return filtered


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

if "show_viz" not in st.session_state:
    st.session_state.show_viz = False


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


# =============================
# LINK PAGE
# =============================

if st.session_state.page == "link":
    st.header("Link Analysis")

    ALL_OPTIONS = ["User", "Role", "Asset Name"]

    col_left, col_right = st.columns(2)

    with col_left:
        source_label = st.selectbox(
            "Lineage Source Node",
            ALL_OPTIONS,
            index=None,
            placeholder="Select source type...",
            key="source_select",
        )

    dest_options = [o for o in ALL_OPTIONS if o != source_label] if source_label else ALL_OPTIONS

    with col_right:
        dest_label = st.selectbox(
            "Lineage Destination Field",
            dest_options,
            index=None,
            placeholder="Select destination type...",
            key="dest_select",
        )

    value = st.text_input(
        f"Enter {source_label} value" if source_label else "Enter value",
        key="search_input",
    )

    if source_label and dest_label:

        source_col = COL_MAP[source_label]
        dest_col   = COL_MAP[dest_label]

        cache_key = f"trimmed_{source_col}_{dest_col}"
        if cache_key not in st.session_state:
            raw_df = load_raw_df()
            if raw_df is None:
                st.warning("master_output.csv not found")
                st.stop()
            st.session_state[cache_key] = get_trimmed_df(raw_df, source_col, dest_col)

        df = st.session_state[cache_key]

        TRIMMED_COL_MAP = {
            "user":   "user",
            "group":  "role",
            "object": "Asset_Name",
        }
        source_trimmed = TRIMMED_COL_MAP[source_col]
        dest_trimmed   = TRIMMED_COL_MAP[dest_col]

        if value:
            with st.spinner("Loading..."):
                result_df = filter_and_clean(df, source_trimmed, dest_trimmed, value)

            if result_df is None:
                st.warning("No records found")
                st.stop()

            display_cols = list(dict.fromkeys([c for c in [source_trimmed, dest_trimmed, "role"] if c in result_df.columns]))
            st.subheader(f"{source_label} '{value.upper()}' → {dest_label}")
            st.dataframe(result_df[display_cols].drop_duplicates(), use_container_width=True)

            G = build_graph(result_df, source_trimmed, dest_trimmed, value.upper())
            render_graph(G, center=value.upper(), kind=source_trimmed)

        else:
            st.info(f"Enter a {source_label} value to search.")

    elif not source_label or not dest_label:
        st.info("Select both source and destination types to begin.")

    st.stop()


# =============================
# CHAT PAGE
# =============================

TEMP_PATH = os.path.join(BASE_DIR, "..", "temp.csv")

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            render_assistant(msg["content"])
        else:
            st.markdown(msg["content"])

# ✅ Visualize button — lives OUTSIDE if prompt so it persists across reruns
if st.session_state.get("temp_csv_updated") and os.path.exists(TEMP_PATH):
    if st.button("📊 Visualize last dataframe", key="visualize_btn"):
        st.session_state.show_viz = True

if st.session_state.get("show_viz") and os.path.exists(TEMP_PATH):
    import plotly.express as px

    viz_df = pd.read_csv(TEMP_PATH)
    # Keep raw table as collapsible
    with st.expander("🗃 View Raw Data"):
        st.dataframe(viz_df, use_container_width=True)
    st.subheader("📊 Data Visualization")

    # --- Column classification ---
    numeric_cols = viz_df.select_dtypes(include="number").columns.tolist()
    categorical_cols = viz_df.select_dtypes(include=["object", "category"]).columns.tolist()

    if not numeric_cols and not categorical_cols:
        st.warning("No plottable columns found in the dataframe.")
    else:
        col_a, col_b, col_c = st.columns(3)

        with col_a:
            chart_type = st.selectbox(
                "Chart Type",
                ["Bar", "Line", "Pie", "Histogram", "Scatter"],
                key="chart_type_select",
            )

        with col_b:
            x_col = st.selectbox(
                "X Axis",
                categorical_cols + numeric_cols,
                key="x_col_select",
            )

        y_options = numeric_cols if numeric_cols else categorical_cols
        y_default = 3 if len(y_options) > 3 else 0

        with col_c:
            y_col = st.selectbox(
                "Y Axis",
                y_options,
                index=y_default,
                key="y_col_select",
            )

        color_col = None
        if categorical_cols:
            remaining = [c for c in categorical_cols if c not in [x_col, y_col]]
            if remaining:
                color_col = st.selectbox(
                    "Color By (optional)",
                    ["None"] + remaining,
                    key="color_col_select",
                )
                color_col = None if color_col == "None" else color_col

        # --- Plot ---
        try:
            if chart_type == "Bar":
                if color_col:
                    agg_df = viz_df.groupby([x_col, color_col])[y_col].sum().reset_index()
                else:
                    agg_df = viz_df.groupby(x_col)[y_col].sum().reset_index()
                fig = px.bar(agg_df, x=x_col, y=y_col, color=color_col, title=f"{y_col} by {x_col}")

            elif chart_type == "Line":
                fig = px.line(viz_df, x=x_col, y=y_col, color=color_col, title=f"{y_col} over {x_col}")

            elif chart_type == "Pie":
                if color_col:
                    agg_df = viz_df.groupby([x_col, color_col])[y_col].sum().reset_index()
                else:
                    agg_df = viz_df.groupby(x_col)[y_col].sum().reset_index()
                fig = px.pie(agg_df, names=x_col, values=y_col, title=f"{y_col} distribution by {x_col}")

            elif chart_type == "Histogram":
                fig = px.histogram(viz_df, x=x_col, color=color_col, title=f"Distribution of {x_col}")

            elif chart_type == "Scatter":
                fig = px.scatter(viz_df, x=x_col, y=y_col, color=color_col, title=f"{x_col} vs {y_col}")

            st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.error(f"Chart failed: {e}")



prompt = st.chat_input("Type your message...", key="main_chat_input")

if prompt:
    if not st.session_state.session_id:
        st.warning("Start session first")
        st.stop()

    # Reset viz on new message
    st.session_state.show_viz = False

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

    st.session_state.chat_history.append({"role": "assistant", "content": response})
    st.rerun()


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