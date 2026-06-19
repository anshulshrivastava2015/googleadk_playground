"""
agent.py — the entry point ADK looks for.

ADK requires exactly one module-level variable named `root_agent`. That is the
only hard requirement. Everything else (tools, prompts, workflow) is optional
structure that we add for clarity.

This file gives you TWO things to play with:

  1. `playground_buddy` — a single LLM agent with custom tools.
  2. A switch (USE_WORKFLOW) to instead expose the graph-based Workflow Runtime
     defined in workflow.py as the root agent.

Flip USE_WORKFLOW between False/True (or set the env var) and re-run
`adk web` / `adk run` to compare a free-form agent against a deterministic graph.
"""

import os

from google.adk import Agent

from . import prompt
from . import tools

# Pick any current Gemini model string. "gemini-2.5-flash" is fast + cheap and
# great for a playground. "gemini-flash-latest" also works.
MODEL = os.getenv("ADK_MODEL", "gemini-2.5-flash")


# ---------------------------------------------------------------------------
# (1) The single-agent version — start here.
# ---------------------------------------------------------------------------
playground_buddy = Agent(
    name="playground_buddy",
    model=MODEL,
    description="A friendly tutor agent that can do math, weather, time and text tools.",
    instruction=prompt.ROOT_INSTRUCTION,
    tools=tools.ALL_TOOLS,
)


# ---------------------------------------------------------------------------
# (2) Choose what ADK exposes as `root_agent`.
# ---------------------------------------------------------------------------
# Set ADK_USE_WORKFLOW=1 in your environment to run the graph instead.
USE_WORKFLOW = os.getenv("ADK_USE_WORKFLOW", "0") == "1"

if USE_WORKFLOW:
    from .workflow import build_workflow

    root_agent = build_workflow(MODEL)
else:
    root_agent = playground_buddy
