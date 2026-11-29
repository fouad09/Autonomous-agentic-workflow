# Autonomous Accounts-Payable Invoice Triage

#### **Project 6:** Design of Autonomous or Semi-Autonomous Agents, Workflows, and Safeguards
#### **Framework:** [pydantic-ai](https://ai.pydantic.dev/) · 
#### **Domain:** financial workflow (accounts payable)

A multi-agent workflow that reads raw vendor-invoice text, gathers evidence with tools, and decides
**APPROVE**, **ESCALATE** (to a human) or **REJECT**. Final authority sits with a deterministic Policy Guard,
not the LLM: the guard can only make the outcome stricter. All data is synthetic.

## How it works

```
raw invoice -> injection scan -> Intake Agent -> Review Agent (4 tools) -> Policy Guard -> commit to memory
                                  (Invoice)        (Recommendation)       (final = stricter of guard and LLM)
```

| Component | Role |
|---|---|
| Intake Agent | Extracts a validated `Invoice` from messy text (validator forces retries on inconsistent totals) |
| Review Agent | Calls `lookup_vendor`, `check_duplicate`, `convert_to_usd`, `check_budget` and recommends an outcome |
| Policy Guard | Plain Python; recomputes the facts itself and decides. REJECT > ESCALATE > APPROVE |
| Memory | Ledger of invoices seen, approved spend per department, last-3-decisions window, audit log |
| Safeguards | Typed outputs and validators, `UsageLimits`, injection scan, escalate-on-failure, audit log |

## Project layout

| Path | Purpose |
|---|---|
| `agentic_system.ipynb` | The executed notebook (Tasks 1-5): design, implementation, runs, summary |
| `config/policy.json` | Limits, vendor registry, budgets, FX rates, injection patterns |
| `data/scenarios.json` | 12 synthetic invoices (S1-S10c) with expected outcomes |
| `prompts/` | Agent personas (`intake_agent.md`, `review_agent.md`) |
| `outputs/audit_log.jsonl` | One audit record per invoice from the last run |
| `outputs/execution_output.txt` | Text copy of the notebook's printed output |
| `build_report.py` | Builds `architecture_diagram.png` and `module_summary.pdf` |
| `module_summary.pdf` | The written design report |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` does not include `fpdf2`, which is only needed to rebuild the report:
`pip install fpdf2`.

## Running the notebook

Open `agentic_system.ipynb` with the `.venv` kernel and run it from the project folder (paths are relative to the
working directory).

**Live mode (default when a key exists).** Create a `.env` file in the project folder:

```
OPENAI_API_KEY=your-key-here
```

`.env` is git-ignored; never commit it. The model defaults to `openai:gpt-4o-mini` and can be changed with the
`AGENT_MODEL` environment variable (for example `AGENT_MODEL=openai:gpt-4.1-mini`).

**Offline mode.** With no key, or with `AGENT_LIVE=0`, scripted `FunctionModel` stand-ins replace the LLMs. They run
through the same agent loop and block all real model requests, so the run is deterministic and free.

Running the notebook overwrites `outputs/audit_log.jsonl`. Live results can vary between runs.

## Rebuilding the report

```bash
python build_report.py
```

This regenerates `architecture_diagram.png` and `module_summary.pdf` from the notebook summary and
`outputs/audit_log.jsonl`. It uses macOS system Arial fonts (`/System/Library/Fonts/Supplemental/`), so change the font
paths in the script on other platforms.

## Results of the last run (live, `gpt-4o-mini`)

- 8 of the 9 control scenarios (S1-S8) gave the intended outcome; 0 guard overrides (the real model resisted the S7
  prompt injection by itself).
- **S9 (unreadable input):** the live Intake Agent fabricated an invoice and changed a rejected zero total to 1 to pass
  validation. The invoice was rejected, never approved, but not escalated to a human as intended.
- **S10a-c (split invoices):** three bills of USD 4,850-4,950 were each approved (USD 14,700 combined), because every
  control is per-invoice. This is the documented failure case.

## Known limitations

Per-invoice controls only (no cumulative exposure check), exact-match vendor lookup, static FX table, in-memory state,
a vendor+amount duplicate rule that can flag legitimate recurring invoices, and regex-based injection detection. In
live mode invoice text is sent to the model provider, so real invoices would need a data-protection review.
