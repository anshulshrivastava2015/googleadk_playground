# Google ADK Playground 🛝

A tiny, fully-commented Google **Agent Development Kit (ADK 2.0)** project you can
run locally to learn by poking at it. It contains:

```
adk_playground/
└── playground_agent/
    ├── __init__.py        # makes ADK discover the package (one line)
    ├── agent.py           # defines root_agent  (the ONE thing ADK needs)
    ├── prompt.py          # all instructions + loads skills.md
    ├── tools.py           # custom tools = plain Python functions
    ├── workflow.py        # graph-based Workflow Runtime (routing/sequence/fan-out)
    ├── deploy.py          # one-command deploy to Cloud Run / Agent Engine
    ├── skills.md          # editable domain knowledge injected into the prompt
    ├── requirements.txt
    └── .env.example
```

> The only hard rule in ADK: somewhere in `agent.py` there must be a variable
> named **`root_agent`**. Everything else is structure we added for learning.

---

## 1. Setup (5 minutes)

You need **Python 3.10+** and a free **Gemini API key** from Google AI Studio
(no credit card needed). 

```bash
# from inside adk_playground/
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r playground_agent/requirements.txt

# add your key
cp playground_agent/.env.example playground_agent/.env
# then edit playground_agent/.env and paste your AI Studio key
```

---

## 2. Run it — two ways

ADK commands are pointed at the **parent** folder that contains the package.
So run them from the `adk_playground/` directory.

### a) Web playground (recommended)
```bash
adk web playground_agent
```
Open <http://localhost:8000>, pick **playground_agent** in the top-left dropdown,
and chat. The web UI also shows you a **trace** of every tool call and the
agent's reasoning — this is the single best way to learn what's happening.

Try these messages:
- `what's 12 * (3 + 4)?`           → watch it call `calculate`
- `weather in Tokyo?`              → watch it call `get_weather`
- `what time is it in Bhopal?`     → watch it call `get_current_time`
- `count the words in: hello there friend`

### b) Terminal (fastest loop)
```bash
adk run playground_agent
```
Type messages, `exit` to quit.

---

## 3. The 4 files, and what to change in each

This is the "become skilled" part. Make one change, re-run, observe.

### `tools.py` — give the agent new abilities
A tool is **just a function with a good docstring**. The model reads the
docstring + type hints to decide when to call it.

**Exercise:** add a tip calculator and expose it.
```python
def tip_calculator(bill: float, percent: float = 15.0) -> dict:
    """Calculate a tip and the total for a restaurant bill.

    Args:
        bill: The pre-tip bill amount.
        percent: Tip percentage. Defaults to 15.0.

    Returns:
        A dict with "status": "success", "tip", and "total".
    """
    tip = round(bill * percent / 100, 2)
    return {"status": "success", "tip": tip, "total": round(bill + tip, 2)}
```
Then add `tip_calculator` to the `ALL_TOOLS` list at the bottom. Re-run and ask
"tip on a $80 bill at 18%". The model discovers the tool with **zero** prompt
changes — that's the magic of docstring-driven tools.

### `prompt.py` — change behavior with words, not code
`ROOT_INSTRUCTION` is the system prompt. **Exercise:** add a line like
"Always answer in the style of a pirate." Re-run. Notice you changed the agent's
personality without touching `agent.py`.

### `skills.md` — editable knowledge, no Python
This Markdown file is read by `prompt.load_skills()` and pasted into the prompt
at startup. **Exercise:** add a `## Skill: Emoji` section telling the agent to
end answers with a relevant emoji. Re-run — behavior changes, code untouched.
This is how you keep large domain knowledge out of your `.py` files.

### `agent.py` — the wiring
Holds `root_agent`. **Exercise:** change `MODEL` to `gemini-flash-latest`, or
flip to the workflow (next section).

---

## 4. The graph-based Workflow Runtime (`workflow.py`)

A single agent *decides* what to do (probabilistic). A **Workflow** is a graph
**you** draw, so the path is deterministic and debuggable. Turn it on:

```bash
# mac/linux
ADK_USE_WORKFLOW=1 adk web playground_agent
# windows powershell
$env:ADK_USE_WORKFLOW=1; adk web playground_agent
```

The included graph routes each request:

```
START ── classify ──┬─ MATH    → math_agent   (LLM + calculate tool)
                    ├─ WEATHER → weather_node (pure Python, no LLM)
                    └─ GENERAL → writer_agent (LLM)
```

Mental model of the edge syntax:
```python
edges=[
    ("START", classify),        # entry → router function
    (classify, {                # branch on the Event(route=...) it returns
        "MATH":    math_agent,
        "WEATHER": weather_node,
        "GENERAL": writer_agent,
    }),
]
```
- A **function node** returns `Event(output=...)` to pass a value forward, or
  `Event(route="LABEL")` to choose a branch.
- `("START", a, b, c)` instead means **sequence**: a → b → c.
- Two `("START", x)` rows mean **fan-out** (x's run in parallel).

`workflow.py` has commented-out **sequence** and **fan-out** examples — swap the
returned workflow in `build_workflow()` to try each pattern, then watch the
trace in `adk web` to see the exact nodes that fired.

**When to use which:** reach for a single agent for open-ended help; reach for a
workflow when you need reliability — routing, approvals, multi-step pipelines,
or anything you must be able to reproduce and audit.

---

## 5. Deploy (optional)

When you're happy locally:
```bash
# authenticate once
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
export GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
export GOOGLE_CLOUD_LOCATION=us-central1

# serverless container, scales to zero
python -m playground_agent.deploy cloud_run

# or fully-managed Agent Runtime / Agent Engine
python -m playground_agent.deploy agent_engine
```
`deploy.py` just wraps the official `adk deploy ...` CLI so all config sits in
one file. Cloud Run is cheapest to start (you pay only when requests arrive).

---

## 6. A suggested learning path

1. Run `adk web`, ask the 4 sample questions, read each **trace**.
2. Add the `tip_calculator` tool → see tool discovery work.
3. Edit `skills.md` → see knowledge change behavior with no code.
4. Break a tool on purpose (return `{"status":"error",...}`) → see how the
   agent recovers.
5. Flip `ADK_USE_WORKFLOW=1` → compare deterministic routing vs the free agent.
6. Swap in the **sequence** then **fan-out** workflow → watch different graphs.
7. Deploy to Cloud Run.

By step 7 you'll understand agents, tools, prompts, skills, graph workflows, and
deployment — the whole ADK surface.

---

### Troubleshooting
- **"No module named google.adk"** → activate the venv and `pip install -r ...`.
- **Auth / 401 / API key errors** → check `playground_agent/.env` has a valid key
  and `GOOGLE_GENAI_USE_VERTEXAI=0` for the AI Studio path.
- **`adk` not found** → it's installed with `google-adk`; make sure the venv is
  active.
- **Agent not in the dropdown** → run `adk web` from the folder *containing*
  `playground_agent/`, not from inside it.
- **API moves fast** (roughly bi-weekly releases). If an import changes, check
  the official docs at <https://google.github.io/adk-docs/> and the samples in
  the `adk-python` repo under `contributing/workflow_samples/`.
```
