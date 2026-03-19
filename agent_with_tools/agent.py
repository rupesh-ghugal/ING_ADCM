from typing import Optional
import os, io
import pandas as pd
from google.genai import types
from google.adk.agents.llm_agent import Agent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import FunctionTool
from google.adk.code_executors.unsafe_local_code_executor import UnsafeLocalCodeExecutor

from agent_with_tools.prompt import INSTRUCTION
from agent_with_tools.tools.load_artifact import load_artifact
from agent_with_tools.callbacks.preprocess_callback import ensure_artifacts
DATA_DIR = "./agent_with_tools/raw_data"

root_agent = Agent(
    model=LiteLlm(model="azure/o_series/bfsi-genai-demo-gpt-4o"),
    name="CodeACT_Data_Analysis_Agent",
    description="Initial agent that Answers access questions using preloaded data.",
    instruction=INSTRUCTION,
    tools=[
        FunctionTool(load_artifact)
    ],  
    code_executor=UnsafeLocalCodeExecutor(),
    before_agent_callback=ensure_artifacts,  
)