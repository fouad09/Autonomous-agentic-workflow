"""Builds architecture_diagram.png and module_summary.pdf (needs matplotlib and fpdf2; not needed to run the agent)."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fpdf import FPDF
from matplotlib.patches import FancyBboxPatch

BASE = Path(__file__).resolve().parent


def box(ax, x, y, w, h, text, fc, ec="#333333", fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal")


def arrow(ax, p1, p2, text=None, style="-|>", color="#333333", ls="-", off=(0, 0.12)):
    ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle=style, color=color, lw=1.3, ls=ls))
    if text:
        ax.text((p1[0] + p2[0]) / 2 + off[0], (p1[1] + p2[1]) / 2 + off[1], text, fontsize=7, ha="center", color=color)


def diagram(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(13, 7.6))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.6)
    ax.axis("off")
    ax.text(6.5, 7.4, "Agentic Accounts-Payable Invoice Triage - Architecture", ha="center", fontsize=13, fontweight="bold")

    # main pipeline
    box(ax, 0.2, 4.7, 2.0, 1.5, "Raw invoice\ntext\n(untrusted input)", "#fde9d9")
    box(ax, 3.0, 4.7, 2.6, 1.5, "INTAKE AGENT\npydantic-ai\noutput: Invoice\n+ validator (retry)", "#dae8fc", bold=True)
    box(ax, 6.5, 4.7, 2.7, 1.5, "REVIEW AGENT\npydantic-ai\nreasoning loop:\nplan > tools > decide", "#dae8fc", bold=True)
    box(ax, 10.1, 4.7, 2.8, 1.5, "POLICY GUARD\n(deterministic Python)\nfinal = stricter of\nguard vs LLM", "#d5e8d4", bold=True)
    arrow(ax, (2.2, 5.45), (3.0, 5.45), "text", off=(0, 0.15))
    arrow(ax, (5.6, 5.45), (6.5, 5.45), "Invoice", off=(0, 0.15))
    arrow(ax, (9.2, 5.45), (10.1, 5.45), "advice", off=(0, 0.15))

    # injection scan (side channel straight to the guard)
    box(ax, 0.2, 6.5, 2.6, 0.6, "Injection scan (regex)", "#fff2cc", fs=8)
    arrow(ax, (1.2, 6.2), (1.2, 6.5))
    ax.plot([2.8, 11.5], [6.8, 6.8], color="#b85450", ls="--", lw=1.3)
    arrow(ax, (11.5, 6.8), (11.5, 6.2), color="#b85450")
    ax.text(7.0, 6.9, "injection hits go straight to the guard (not via the LLM)", fontsize=7.5, ha="center", color="#b85450")

    # tools
    for i, n in enumerate(["lookup_vendor", "check_duplicate", "convert_to_usd", "check_budget"]):
        box(ax, 4.2 + i * 1.5, 3.0, 1.4, 0.7, n, "#e1d5e7", fs=7.5)
        arrow(ax, (7.85, 4.7), (4.9 + i * 1.5, 3.7), style="<|-|>", color="#6c3483")
    ax.text(7.55, 3.82, "tool calls", fontsize=7.5, color="#6c3483", ha="left")

    # outcomes and limits
    box(ax, 10.4, 3.0, 2.5, 1.2, "APPROVE | ESCALATE | REJECT\nfallback on failure:\nESCALATE to human", "#f8cecc", fs=8)
    arrow(ax, (11.5, 4.7), (11.5, 4.2), "decision", off=(0.45, 0))
    box(ax, 0.2, 3.0, 3.7, 1.2, "Limits: UsageLimits (requests,\ntool calls); validators; offline mode\nblocks real model requests", "#f8cecc", fs=8)

    # memory
    box(ax, 0.2, 0.5, 12.7, 1.9, "", "#f5f5f5", ec="#999999")
    ax.text(6.55, 2.12, "MEMORY / STATE  (Deps dataclass shared by tools, validators and guard)", ha="center", fontsize=9.5, fontweight="bold")
    box(ax, 0.5, 0.75, 3.6, 1.1, "Long-term ledger\nevery invoice seen + decision\n(duplicate detection)", "#fff2cc", fs=8)
    box(ax, 4.4, 0.75, 3.6, 1.1, "Department spend\napproved USD per department\n(remaining budget)", "#fff2cc", fs=8)
    box(ax, 8.3, 0.75, 2.4, 1.1, "Short-term window\nlast 3 decisions\n(in instructions)", "#fff2cc", fs=8)
    box(ax, 11.0, 0.75, 1.7, 1.1, "Audit log\n(JSONL)", "#fff2cc", fs=8)
    arrow(ax, (6.5, 3.0), (6.5, 2.4), style="<|-|>", color="#6c3483", text="read / write", off=(0.6, 0))
    arrow(ax, (11.65, 3.0), (11.65, 2.4), text="commit", off=(0.4, 0))
    ax.text(6.5, 0.15, "Solid: data flow.  Dashed red: injection evidence.  Purple: agent <-> tool / state access.",
            ha="center", fontsize=7.5, color="#555555")
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)


NAVY = (31, 56, 100)
GREY = (90, 90, 90)
DECISION_FILL = {"APPROVE": (214, 238, 214), "ESCALATE": (255, 240, 200), "REJECT": (248, 215, 215)}
AUTHOR = "Fouad Kouidmir"
REPORT_TITLE = "Agentic AI System Design Report"


class Report(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_y(8)
        self.set_font("ArialU", "I", 8)
        self.set_text_color(*GREY)
        self.cell(0, 5, f"{REPORT_TITLE}  |  {AUTHOR}", align="R")
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, 14, self.w - self.r_margin, 14)
        self.set_text_color(0, 0, 0)
        self.set_y(18)

    def footer(self):
        self.set_y(-12)
        self.set_font("ArialU", "I", 8)
        self.set_text_color(*GREY)
        self.cell(0, 8, f"{AUTHOR}  -  Page {self.page_no()} of {{nb}}", align="C")
        self.set_text_color(0, 0, 0)

    def title_block(self, title, subtitle, author, date_text):
        self.set_fill_color(*NAVY)
        self.rect(0, 0, self.w, 46, "F")
        self.set_xy(self.l_margin, 11)
        self.set_text_color(255, 255, 255)
        self.set_font("ArialU", "B", 21)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.set_font("ArialU", "", 11.5)
        self.cell(0, 7, subtitle, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)
        self.set_font("ArialU", "B", 11)
        self.cell(0, 6, f"Author: {author}", new_x="LMARGIN", new_y="NEXT")
        self.set_font("ArialU", "", 10)
        self.cell(0, 5, date_text, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.set_y(52)

    def stat_cards(self, stats):
        gap = 4
        w = (self.w - self.l_margin - self.r_margin - gap * (len(stats) - 1)) / len(stats)
        y = self.get_y()
        for i, (value, label) in enumerate(stats):
            x = self.l_margin + i * (w + gap)
            self.set_fill_color(236, 242, 250)
            self.set_draw_color(*NAVY)
            self.rect(x, y, w, 20, "DF")
            self.set_xy(x, y + 2)
            self.set_font("ArialU", "B", 15)
            self.set_text_color(*NAVY)
            self.cell(w, 8, value, align="C")
            self.set_xy(x + 1, y + 11)
            self.set_font("ArialU", "", 8)
            self.set_text_color(*GREY)
            self.multi_cell(w - 2, 4, label, align="C")
        self.set_text_color(0, 0, 0)
        self.set_y(y + 25)

    def h1(self, t, need=25):
        self.ln(3)
        if self.get_y() > self.page_break_trigger - need:
            self.add_page()
        self.set_font("ArialU", "B", 14)
        self.set_text_color(*NAVY)
        self.cell(0, 8, t, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*NAVY)
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.set_line_width(0.2)
        self.set_text_color(0, 0, 0)
        self.ln(2.5)

    def p(self, t, size=10):
        self.set_font("ArialU", "", size)
        # a short leading "Label." sentence is rendered bold to make paragraphs scannable
        head, sep, rest = t.partition(". ")
        if sep and len(head.split()) <= 4:
            t = f"**{head}.** {rest}"
        self.multi_cell(0, 5.5, t, new_x="LMARGIN", new_y="NEXT", align="J", markdown=True)
        self.ln(1.5)

    def bullets(self, items):
        for i in items:
            self.set_font("ArialU", "B", 10)
            self.set_text_color(*NAVY)
            self.set_x(self.l_margin + 3)
            self.cell(4, 5.5, "\u2022")
            self.set_text_color(0, 0, 0)
            self.set_font("ArialU", "", 10)
            head, sep, rest = i.partition(". ")
            if sep and len(head.split()) <= 5:
                i = f"**{head}.** {rest}"
            self.multi_cell(0, 5.5, i, new_x="LMARGIN", new_y="NEXT", align="J", markdown=True)
            self.set_x(self.l_margin)
        self.ln(1.5)

    def callout(self, title, text, fill=(255, 243, 205), edge=(200, 150, 0)):
        width = self.w - self.l_margin - self.r_margin
        self.set_font("ArialU", "", 9.5)
        lines = len(self.multi_cell(width - 8, 5, text, dry_run=True, output="LINES"))
        h = 8 + 5 * lines
        if self.get_y() + h > self.page_break_trigger:
            self.add_page()
        y = self.get_y()
        self.set_fill_color(*fill)
        self.rect(self.l_margin, y, width, h, "F")
        self.set_fill_color(*edge)
        self.rect(self.l_margin, y, 1.8, h, "F")
        self.set_xy(self.l_margin + 5, y + 1.5)
        self.set_font("ArialU", "B", 9.5)
        self.cell(0, 5, title, new_x="LMARGIN", new_y="NEXT")
        self.set_x(self.l_margin + 5)
        self.set_font("ArialU", "", 9.5)
        self.multi_cell(width - 8, 5, text, align="L")
        self.set_y(y + h + 3)

    def caption(self, t):
        self.set_font("ArialU", "I", 8.5)
        self.set_text_color(*GREY)
        self.cell(0, 5, t, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def _table_header(self, header, widths, size):
        self.set_font("ArialU", "B", size)
        self.set_fill_color(*NAVY)
        self.set_text_color(255, 255, 255)
        self.set_draw_color(*NAVY)
        for h, w in zip(header, widths):
            self.cell(w, 6.5, h, border=1, fill=True)
        self.ln()
        self.set_text_color(0, 0, 0)
        self.set_draw_color(185, 185, 185)

    def table(self, header, rows, widths, size=8, color_cols=()):
        self._table_header(header, widths, size)
        pad = 1.2
        for n, r in enumerate(rows):
            self.set_font("ArialU", "", size)
            h = 4.6 * max(len(self.multi_cell(w - 2 * pad, 4.6, c, dry_run=True, output="LINES")) for c, w in zip(r, widths)) + 2 * pad
            if self.get_y() + h > self.page_break_trigger:
                self.add_page()
                self._table_header(header, widths, size)
            y, x = self.get_y(), self.l_margin
            for col, (c, w) in enumerate(zip(r, widths)):
                fill = DECISION_FILL.get(c) if col in color_cols else None
                if fill is None and n % 2 == 1:
                    fill = (245, 247, 251)
                if fill:
                    self.set_fill_color(*fill)
                self.rect(x, y, w, h, "DF" if fill else "D")
                self.set_font("ArialU", "B" if col in color_cols else "", size)
                self.set_xy(x + pad, y + pad)
                self.multi_cell(w - 2 * pad, 4.6, c, align="L")
                x += w
            self.set_xy(self.l_margin, y + h)
        self.ln(3)


def build_pdf(png: Path, out: Path) -> None:
    audit = [json.loads(l) for l in (BASE / "outputs" / "audit_log.jsonl").read_text().splitlines()]
    scen = {s["id"]: s for s in json.loads((BASE / "data" / "scenarios.json").read_text())}
    nb = json.loads((BASE / "agentic_system.ipynb").read_text())
    summary = "".join(nb["cells"][-1]["source"]).split("\n", 1)[1].strip()  # last cell is the Task 5 summary

    pdf = Report(format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(True, 15)
    pdf.set_margins(15, 15, 15)
    fdir = "/System/Library/Fonts/Supplemental/"
    for style, fname in [("", "Arial.ttf"), ("B", "Arial Bold.ttf"), ("I", "Arial Italic.ttf"), ("BI", "Arial Bold Italic.ttf")]:
        pdf.add_font("ArialU", style, fdir + fname)  # Unicode TTF so en dashes render
    pdf.add_page()
    pdf.title_block(REPORT_TITLE, "Project 6: Autonomous Accounts-Payable Invoice Triage (pydantic-ai)", AUTHOR,
                    "Design of Autonomous or Semi-Autonomous Agents, Workflows, and Safeguards  |  29 November 2026")

    controls = [a for a in audit if not a["scenario"].startswith("S10")]
    matched = sum(a["final"] == scen[a["scenario"]]["expected"].split()[0] for a in controls)
    pdf.stat_cards([
        (str(len(audit)), "synthetic invoices processed live"),
        (f"{matched} of {len(controls)}", "control scenarios with the intended outcome"),
        (str(sum(a["overrode_llm"] for a in audit)), "guard overrides of the LLM in this run"),
        ("3", "split invoices approved (known limitation)"),
    ])

    # ------------------------------------------------------------------ 1
    pdf.h1("1. Overview")
    pdf.p("Goal. The system triages vendor invoices in a financial (accounts-payable) workflow. For each invoice it reads the raw text, "
          "gathers evidence with tools, and decides APPROVE, ESCALATE (send to a human) or REJECT. In plain terms: it behaves like a "
          "junior accounts clerk that checks the vendor, looks for duplicates, converts currencies and checks the budget, but it is "
          "never allowed to approve something company policy forbids.")
    pdf.p("Single- or multi-agent. The design is a multi-agent workflow. Reading messy text (extraction) and judging risk (decision) "
          "fail in different ways and need different instructions, so they are two separate pydantic-ai agents connected by a typed, "
          "validated hand-off; this follows the general idea of agents that perceive, reason and act on an environment "
          "(Wooldridge & Jennings, 1995). A third component, the Policy Guard, is deliberately not an LLM, because approval authority over "
          "money should not rest on model output alone.")
    pdf.bullets([
        "Intake Agent decides which values in the document map to which Invoice fields.",
        "Review Agent decides which tools to call, how to interpret the evidence, and the recommended outcome.",
        "Policy Guard decides the final outcome and whether to override the Review Agent (it can only be stricter).",
        "Tools: lookup_vendor, check_duplicate, convert_to_usd, check_budget.",
        "Boundaries: the system only classifies; it never pays, posts to a ledger or contacts vendors. Limits (config/policy.json): "
        "USD 5,000 auto-approve, USD 50,000 executive tier, 90-day invoice age, currencies USD/EUR/GBP/AED, three departments.",
        "Implementation: agentic_system.ipynb (executed live against OpenAI gpt-4o-mini). Originality: this is a new workflow built for this project, with synthetic invoices and a synthetic vendor/budget registry "
        "(data/scenarios.json, config/policy.json). No real financial data or credentials are used.",
    ])

    # ------------------------------------------------------------------ 2
    pdf.h1("2. System Architecture and Design", need=120)
    pdf.image(str(png), x=(pdf.w - 165) / 2, w=165)
    pdf.caption("Figure 1. Architecture: intake agent, review agent with tools and memory, and the deterministic policy guard.")
    pdf.table(["Component", "Implementation"], [
        ["Persona", "Prompt templates prompts/intake_agent.md (careful data-entry clerk) and prompts/review_agent.md (cautious AP analyst)."],
        ["Reasoning loop", "pydantic-ai agent loop in the reason-then-act style (Yao et al., 2023): the model plans tool calls, reads the "
                           "results, and only then returns a typed Recommendation."],
        ["Memory / state", "Deps dataclass: ledger of every invoice seen, approved spend per department, a last-3-decisions window injected "
                           "through dynamic instructions, a per-run tool log and a JSONL audit log."],
        ["Tools", "Four typed Python functions over a vendor registry, the ledger, an FX table and department budgets."],
        ["Hand-offs", "Raw text -> Invoice (validated) -> Recommendation (validated) -> guard verdict -> state commit."],
    ], [32, 148], size=8.5)
    pdf.p("**Design choices and tradeoffs.**")
    pdf.bullets([
        "Deterministic guard over pure LLM trust: the LLM cannot approve what policy forbids, at the cost of rigid rules and more "
        "escalations (see S4, where EUR 4,800 is escalated because it is USD 5,184).",
        "Two agents instead of one: cleaner prompts and a validated typed hand-off, at the price of one extra model call per invoice.",
        "Shared fact functions used by both tools and guard: the guard never trusts numbers reported by the model; the logic exists once, so it cannot drift.",
        "In-memory state: simple and inspectable for a course project, but not durable or concurrency-safe.",
    ])

    # ------------------------------------------------------------------ 3
    pdf.h1("3. Decision Logic and Behavior")
    pdf.p("For every invoice the orchestrator runs the same pipeline: (1) regex scan of the raw text for instruction-like phrases; "
          "(2) Intake Agent extracts the Invoice; (3) the Review Agent gathers evidence and recommends; (4) the Policy Guard recomputes "
          "the facts and decides; (5) the outcome is committed to memory. The guard applies these rules:")
    pdf.bullets([
        "REJECT if the vendor is blocked, or the invoice is a duplicate (same invoice id, or same vendor + amount + currency).",
        "ESCALATE if the vendor is unregistered, the USD amount exceeds the limit, the department budget would be exceeded, the invoice "
        "is future-dated or older than 90 days, the text contains injection-style phrases, or an agent failed.",
        "Final decision = the stricter of guard and LLM (REJECT > ESCALATE > APPROVE). Approval therefore requires both to agree.",
    ])
    pdf.p("Why this logic. Financial approvals are high-stakes and auditable, so the agent is advisory and policy is enforced in code. "
          "The Review Agent still adds value because it chooses and sequences tools: in the live traces it requests all four checks "
          "(vendor, duplicate, FX, budget) in parallel in one model request, and in S4 it passed the unconverted EUR amount to check_budget, "
          "which is harmless because the guard recomputes the USD figure itself. Output validators "
          "(ModelRetry in pydantic-ai; Pydantic, n.d.) make it correct itself instead of failing silently. Because the guard can only "
          "tighten the outcome, unexpected model behaviour can cause an unnecessary escalation but not an unauthorised approval. "
          "Memory changes behaviour: S2 is rejected only because S1 was stored in the ledger, and S6 is escalated only because S5 consumed "
          "USD 4,500 of the USD 8,000 Marketing budget.")

    # ------------------------------------------------------------------ 4
    pdf.h1("4. Safety, Reliability, and Transparency")
    pdf.table(["Safeguard", "Purpose", "Observed in this project"], [
        ["Typed outputs + validators", "Reject malformed or inconsistent output and force a retry.",
         "Live run: the model misread the S8 total (1,200 vs line items 2,400) and the validator forced a retry. Safeguard demo 1: a misread "
         "total (850 vs line items 750) was rejected and corrected on retry. Demo 2: a decision made with zero tool calls was rejected. "
         "Limit: in S9 the model satisfied the validator with invented data (total 0 changed to 1)."],
        ["Policy Guard (stricter-of rule)", "Keep final authority deterministic and independent of the model.",
         "Live run: 0 overrides, because gpt-4o-mini resisted the S7 injection; S9 final = REJECT (stricter than the guard's ESCALATE). "
         "An earlier offline run with a scripted obedient model showed the guard overriding an APPROVE."],
        ["Injection scan + untrusted-data tags", "Reduce prompt-injection risk (Greshake et al., 2023).",
         "S7: four injection phrases detected in the notes field and surfaced as a reason."],
        ["UsageLimits", "Cap cost and runaway loops (requests, tool calls).",
         "Safeguard demo 3: run aborted when the tool-call limit of 2 was exceeded."],
        ["Escalate-on-failure fallback", "Never auto-approve when an agent breaks.",
         "Not triggered live: on unreadable input (S9) the model fabricated an invoice instead of failing, so the case was rejected, "
         "not escalated. The fallback was exercised in the earlier offline run."],
        ["Audit log + printed trace", "Transparency and accountability: every decision, rule fired and LLM-vs-guard outcome is recorded.",
         "outputs/audit_log.jsonl (12 records) and outputs/execution_output.txt."],
        ["Offline mode blocks model calls; keys from env", "Prevent accidental spend and credential leakage.",
         "ALLOW_MODEL_REQUESTS=False offline; the key is read from a git-ignored .env file and appears in no tracked file."],
    ], [38, 60, 82], size=8)
    pdf.p("These measures follow the idea of managing AI risk through governance, human oversight and traceability "
          "(National Institute of Standards and Technology [NIST], 2023).")

    # ------------------------------------------------------------------ 5
    pdf.h1("5. Observed Behavior and Limitations")
    rows = []
    for a in audit:
        s = scen[a["scenario"]]
        rows.append([a["scenario"], s["title"].replace("LIMITATION: ", ""), a["llm_decision"] or "n/a", a["guard_decision"], a["final"],
                     s["expected"].split()[0], "; ".join(a["reasons"]) or "no rule fired"])
    pdf.table(["ID", "Scenario", "LLM", "Guard", "Final", "Ideal", "Rules fired"], rows, [11, 48, 19, 19, 19, 19, 45], size=7.5,
              color_cols=(2, 3, 4, 5))
    pdf.caption("Table 1. Live run results per invoice (ideal = the outcome a careful human reviewer would choose).")
    pdf.callout("Key finding: unreadable input (S9)",
                "The live Intake Agent fabricated an invoice from garbage input and changed a rejected zero total to 1 to pass validation. "
                "The invoice was rejected, never approved, but it was not escalated to a human as intended, so the escalate-on-failure fallback did not fire.")
    pdf.p("Results. The notebook was run live with OpenAI gpt-4o-mini behind both agents (a single run; live outputs can vary). Of 12 invoices, "
          "eight of the nine control scenarios (S1-S8) produced the intended outcome. S4 shows why the FX tool matters (EUR 4,800 looks under "
          "the limit but is USD 5,184). In S7 the real model resisted the injection and escalated on its own, so the guard made no override. "
          "S9 (unreadable input) is a mismatch: the live Intake Agent fabricated an invoice and changed a rejected zero total to 1 to pass "
          "validation, so the invoice was rejected (unknown vendor and department) instead of escalated to a human. It failed safe, but the "
          "extraction-failure fallback did not fire.")
    pdf.p("Scope note. Both agents ran on a real LLM, so the results reflect real model judgement for this single run on 12 synthetic "
          "invoices; they are not a statistical evaluation. The safeguard demos in the notebook still use scripted pydantic-ai "
          "FunctionModel stand-ins, because a well-behaved model does not misbehave on demand. The earlier offline run, which used a scripted "
          "'obedient to injection' model, is the only evidence of the guard overriding the model, and it is a simulation chosen to exercise the guard.")
    pdf.p("Failure case (S10a-c). Three invoices from Northwind Office Supplies dated the same day, USD 4,900 + 4,850 + 4,950 = USD 14,700, "
          "were each approved because every control is per-invoice. The system cannot see that the total evades the USD 5,000 limit "
          "('structuring'). Other limitations: exact-match vendor lookup, a static FX table, in-memory state lost on exit, a vendor+amount "
          "duplicate rule that can flag legitimate recurring invoices, and regex injection detection that is easy to evade.")

    # ------------------------------------------------------------------ 6
    pdf.h1("6. Ethical and Responsible Use Considerations")
    pdf.bullets([
        "Autonomy and accountability. S1 and S5 were approved with no human involved. If such an approval is wrong, responsibility must "
        "rest with a named person, not the agent. The S10 failure shows a wrong approval is possible even with all controls active. "
        "Mitigations built in: a low auto-approve limit, the audit log with reasons, and escalation as the default under uncertainty. "
        "A deployment would also need a named owner and periodic sampling of auto-approved invoices.",
        "Misuse and adversarial behaviour. Invoices are written by third parties, who can try to manipulate the system. S7 shows an "
        "instruction hidden in the notes; S10 shows how a vendor could deliberately split an invoice to stay under the limit. Indirect "
        "prompt injection is a documented risk for LLM-integrated applications (Greshake et al., 2023), which is why the guard, not the "
        "model, holds approval authority.",
        "Bias and fairness. The registry and the exact-name match favour established vendors: a new or small supplier such as the "
        "unregistered vendor in S3 is always escalated, which delays its payment and can hurt a small business's cash flow. The duplicate "
        "rule may wrongly reject legitimate recurring same-amount invoices, and only four currencies are supported. These effects should "
        "be monitored, for example by tracking escalation delay by vendor type.",
        "Fraud signals the system misses. S3's notes say 'Bank details changed', a classic payment-fraud signal. It was escalated only "
        "because the vendor was unregistered, not because the agent recognised the signal, so the escalation reason shown to a "
        "human could understate the real risk.",
        "Automation bias and privacy. Reviewers may rubber-stamp the agent's rationale, so escalations should present raw evidence, not only the "
        "agent's conclusion. In live mode invoice text would be sent to an external model provider, so real invoices need a data-protection review; "
        "this project uses only synthetic data.",
    ])

    # ------------------------------------------------------------------ 7
    pdf.h1("7. Future Improvements")
    pdf.bullets([
        "Add a cumulative exposure check (per vendor, per day or week) in the guard to close the S10 gap.",
        "Detect payment-fraud signals (changed bank details, urgency language) as explicit escalation reasons, and fuzzy-match vendor names with human confirmation.",
        "Let the Intake Agent return an explicit 'unreadable' result and reject placeholder values, so unreadable input (S9) is escalated instead of fabricated.",
        "Repeat the live run across several models and runs, and measure agreement with human reviewers on a labelled invoice set, including adversarial cases.",
        "Persist state in a database with concurrency control, use live FX rates and a real vendor master, and add an approval UI that shows the raw evidence.",
        "Track fairness metrics (escalation rate and delay by vendor type) and sample auto-approved invoices for human audit.",
    ])
    pdf.p("Summary. " + summary.replace("`", ""))

    # ------------------------------------------------------------------ 8
    pdf.h1("References")
    refs = [
        "Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for: Compromising "
        "real-world LLM-integrated applications with indirect prompt injection. In __Proceedings of the 16th ACM Workshop on Artificial "
        "Intelligence and Security__ (pp. 79\u201390). Association for Computing Machinery. https://doi.org/10.1145/3605764.3623985",
        "National Institute of Standards and Technology. (2023). __Artificial intelligence risk management framework (AI RMF 1.0)__ "
        "(NIST AI 100-1). U.S. Department of Commerce. https://doi.org/10.6028/NIST.AI.100-1",
        "Pydantic. (n.d.). __Pydantic AI documentation__. Retrieved November 29, 2026, from https://ai.pydantic.dev/",
        "Wooldridge, M., & Jennings, N. R. (1995). Intelligent agents: Theory and practice. __The Knowledge Engineering Review, 10__(2), "
        "115\u2013152. https://doi.org/10.1017/S0269888900008122",
        "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing reasoning and acting in "
        "language models. __International Conference on Learning Representations__. https://arxiv.org/abs/2210.03629",
    ]
    pdf.set_font("ArialU", "", 10)
    for r in refs:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 5, r, markdown=True, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1.5)
    pdf.output(str(out))


if __name__ == "__main__":
    png = BASE / "architecture_diagram.png"
    diagram(png)
    build_pdf(png, BASE / "module_summary.pdf")
    print("wrote", png.name, "and module_summary.pdf")
