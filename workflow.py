"""
workflow.py — the graph-based Workflow Runtime (ADK 2.0).

WHY THIS EXISTS
---------------
A single LLM Agent is *probabilistic*: it decides what to do each turn. A
`Workflow` is *deterministic*: YOU draw the graph of nodes and edges, so the
execution path is explicit, debuggable, and repeatable. Use workflows when you
need reliability (routing, approvals, pipelines) rather than open-ended chat.

CORE VOCABULARY
---------------
- Node : a unit of work. Can be an Agent, or a plain Python "function node".
- Edge : a connection that defines what runs next.
- START: the built-in entry node. Every graph begins from "START".
- Event: what a function node returns. Two fields matter here:
      Event(output=...)  -> the value passed to the next node
      Event(route=...)   -> a label used to choose the next node (branching)

EDGE SYNTAX CHEAT-SHEET
-----------------------
    edges=[("START", a)]                 # run a
    edges=[("START", a, b, c)]           # run a -> b -> c in order (sequence)
    edges=[("START", a), ("START", b)]   # run a and b in parallel (fan-out)
    edges=[
        ("START", a, router),            # run a, then the router function node
        (router, {                       # branch on the router's Event.route
            "LABEL_X": x_node,
            "LABEL_Y": y_node,
        }),
    ]

This file builds a ROUTING workflow:

        START -> classify -> ┬─ MATH    -> math_agent
                             ├─ WEATHER -> weather_node (function)
                             └─ GENERAL -> writer_agent

and includes a commented SEQUENCE and FAN-OUT example at the bottom so you can
try every pattern.
"""

from google.adk import Agent, Event, Workflow

from . import prompt
from . import tools


def build_workflow(model: str) -> Workflow:
    # --- Leaf nodes -------------------------------------------------------

    # An Agent used as a graph node. In a graph it runs as a single, bounded
    # step (not an open chat loop) and hands its text output to the next node.
    math_agent = Agent(
        name="math_agent",
        model=model,
        instruction=prompt.MATH_AGENT_INSTRUCTION,
        tools=[tools.calculate],
    )

    writer_agent = Agent(
        name="writer_agent",
        model=model,
        instruction=prompt.WRITER_AGENT_INSTRUCTION,
    )

    # A "function node": a plain Python function. No LLM call, fully
    # deterministic, and great for glue logic. It returns Event(output=...).
    def weather_node(node_input: str) -> Event:
        """Pull a city out of the input and look up mock weather (no LLM)."""
        # naive city extraction for the demo: last word, stripped of punctuation
        city = node_input.strip().rstrip("?.!").split(" ")[-1]
        result = tools.get_weather(city)
        if result["status"] == "success":
            text = f"{result['city']}: {result['condition']}, {result['temperature_c']}\u00b0C"
        else:
            text = result["error_message"]
        return Event(output=text)

    # --- The router (a branching function node) ---------------------------
    # It inspects the input and returns Event(route=LABEL). The label must match
    # a key in the routing dict below. This is your "switch statement".
    def classify(node_input: str) -> Event:
        """Decide which branch to take based on simple keyword rules."""
        text = node_input.lower()
        math_chars = any(c in text for c in "+-*/=") or "calculate" in text
        if math_chars or any(w in text for w in ("plus", "times", "minus", "divided")):
            return Event(route="MATH")
        if "weather" in text or "temperature" in text:
            return Event(route="WEATHER")
        return Event(route="GENERAL")

    # --- The graph --------------------------------------------------------
    workflow = Workflow(
        name="playground_workflow",
        edges=[
            ("START", classify),          # entry -> router
            (classify, {                  # branch on classify's route label
                "MATH": math_agent,
                "WEATHER": weather_node,
                "GENERAL": writer_agent,
            }),
        ],
    )
    return workflow


# ===========================================================================
# MORE PATTERNS TO TRY (uncomment one and return it from build_workflow)
# ===========================================================================
#
# A) SEQUENCE — run nodes strictly in order, piping output forward:
#
#     draft  = Agent(name="draft",  model=model,
#                    instruction="Draft a 2-sentence answer to the user.")
#     polish = Agent(name="polish", model=model,
#                    instruction="Polish the draft into one tight paragraph.")
#     return Workflow(name="seq", edges=[("START", draft, polish)])
#
#
# B) FAN-OUT — run two nodes in parallel from START. Each receives the input;
#    both run concurrently. (For strict fan-IN/gather, ADK provides a JoinNode
#    that collects parallel outputs — explore contributing/workflow_samples/
#    fan_out_fan_in in the adk-python repo for the exact join wiring.)
#
#     def upper(node_input: str) -> Event:
#         return Event(output=node_input.upper())
#     def reverse(node_input: str) -> Event:
#         return Event(output=node_input[::-1])
#     return Workflow(
#         name="fanout",
#         edges=[("START", upper), ("START", reverse)],
#     )
#
#
# NOTE on agents-as-nodes: when you place LlmAgents inside a graph, ADK runs
# them in a single-turn / task mode (one bounded step), which is different from
# the interactive chat agent in agent.py. That's the whole point of a workflow:
# predictable, step-wise execution.
