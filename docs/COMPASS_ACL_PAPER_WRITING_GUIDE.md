COMPASS — ACL Paper Writing Guide

Four developers · 120 minutes each · 8 total person-hours
Target: 6–8 main-text pages (provisional; confirm the instructor's actual page limit).
Evidence baseline: December 17, 2026, gate-5-6 branch, inspected at bf66d0a.

0. What this paper is about

Suggested title: COMPASS: Local-First Financial Intelligence through Constrained Small Language Models and Deterministic Tool Orchestration

Central question: How can a resource-constrained language model provide useful financial conversations while leaving numerical computation and source evidence under deterministic control?

Three contributions to establish:

1.	Computational: Integer-cent financial computation and transaction-level evidence.
2.	Machine learning: Local Qwen3-1.7B specialization and validated tool orchestration, evaluated with a locked synthetic benchmark.
3.	Interaction: Financial storytelling with inspectable facts, user estimates, optional context and conditional scenarios.

Writing rules: Write about implemented and measured work, distinguish design goals from results, and state the scope of every claim. Do not claim that fine-tuning improved accuracy, that human usability improved, or that the product is commercially secure. Do not run new training experiments during this writing session. If a value cannot be found in existing artifacts within a few minutes, mark it unreported rather than inventing it.

How to use the detailed prompts

•	The expanded bullets are a content menu, not additional deliverables or an instruction to write one paragraph per bullet. Each person has the same 120 minutes.
•	For each paragraph group, combine the essential ideas into 3–5 sentences. Use optional details only if you have time and space.
•	Write in academic prose: what problem a design choice addresses, what the system actually does, why that choice matters, and which evidence supports it.
•	Avoid four separate descriptions of the same workflow: Dev 1 owns architecture, Dev 2 the mathematical/data implementation, Dev 3 model behavior and experiments, Dev 4 human interface and privacy.
•	Before final handoff, distinguish implemented, verified under a specified test, and future work.
•	Links are internal research pointers. Use scholarly citations for literature and artifact identifiers for project-specific results; don't cite COMPASS's own README as external scientific evidence.

1. Set up the shared paper

Dev 1 prepares one shared folder before drafting (10 minutes included in their budget). Use the official ACL style files and formatting guide. Confirm instructor requirements, especially anonymity, page limit, author names and appendices. The suggested page count is not an official venue limit.

report/
  main.tex
  acl.sty
  acl_natbib.bst
  references.bib
  sections/
    abstract.tex
    01_intro.tex
    02_related.tex
    03_architecture.tex
    031_ux.tex
    04_finance.tex
    05_model.tex
    06_evaluation.tex
    07_privacy.tex
    08_discussion.tex
    09_conclusion.tex
    limitations.tex
    ethics.tex
  figures/
    architecture.pdf
    wrapped_journey.pdf

Use \documentclass[11pt]{article} and \usepackage[review]{acl} if the instructor requires the anonymous review format. Follow the official template's bibliography commands. Do not add author-identifying repo links in an anonymous review submission; retain internal evidence links for project coordination and use an anonymized supplement if allowed.

Final section order and ownership

Section	Owner	Suggested space
Abstract	Dev 1	150–180 words
1 Introduction	Dev 1	0.5 page
2 Related Work	Dev 3	0.4 page
3 System Architecture	Dev 1	0.7 page
3.1 User Experience	Dev 4	0.5 page
4 Data and Deterministic Financial Engine	Dev 2	1.1 pages
4.1 Evidence and Provenance	Dev 2	0.5 page
5 Model Specialization and Orchestration	Dev 3	0.8 page
6 Experimental Methodology and Results	Dev 3	1 page
6.1 Ablation and Error Analysis	Dev 3	0.4 page
7 Privacy, Safety and Accessibility	Dev 4	0.5 page
8 Discussion	Dev 3, with Dev 2's input	0.3 page
9 Conclusion	Dev 1	0.2 page
Limitations and Ethical Considerations	Dev 4, verify across team	concise
References	All; Dev 4 consolidates	per rules

These are approximate drafting targets. Figures and tables consume some of the available space. Do not fill pages simply to meet a target.

⸻

DEV 1 — Introduction and system architecture

Deliverables: abstract, introduction, architecture, Figure 1 and conclusion.

Time	Task
10 min	Shared ACL skeleton and section files
20 min	Abstract
25 min	Introduction
30 min	System overview
20 min	Architecture figure
5 min	Conclusion
10 min	Review and handoff
120 min	Total

Abstract — fill in these sentence roles

•	Motivation: financial assistants need trustworthy numerical answers and sensitive-data handling.
•	Approach: COMPASS separates conversational generation from deterministic arithmetic.
•	System: local Qwen3-1.7B, validated tools, SQLite, transaction provenance and interactive financial storytelling.
•	Experiment: locked 80-case-per-condition synthetic routing benchmark; report the actual outcome from Dev 3.
•	System evidence: cite the clean-checkout test result, with its commit and date; do not present tests as model accuracy.
•	Conclusion: constrained architecture offers a practical approach to local financial interaction; further model and human evaluation remains necessary.

1. Introduction — 3 short paragraphs

•	Problem: financial data is difficult to interpret; traditional dashboards require users to identify patterns, while generative systems can produce unsupported claims.
•	Research question: can a small local model support useful financial conversation while numerical facts remain deterministic and inspectable?
•	Contributions: list the three contributions from Section 0. State that the full-model journey and research claims are bounded by available evaluation.

3. System architecture — 2–3 paragraphs

•	Input: fictional or supported CSV statements, normalization, explicit column mapping, transaction classification and corrections.
•	Storage: local SQLite, preserved original fields, stable transaction IDs and coverage metadata.
•	Computation: allowlisted tools perform deterministic aggregation and what-if calculations.
•	Interaction: constrained routing and local narration; validated results and evidence IDs.
•	Output: Ask Compass, overview, Wrapped and Financial X-Ray.
•	Distinguish normal local SLM operation from explicit degraded deterministic operation.
•	The separate GitHub Pages prototype runs browser-only deterministic logic, not the Python SLM runtime.

DEV 1 detailed paragraph prompts — what to actually say

Abstract (six sentence roles, maximum about 180 words)

•	First establish the problem: language is flexible but financial totals must be exact, traceable and constrained by what records are available.
•	Explain why keeping transaction data and inference local is a design requirement, not a consequence of simply using a small model.
•	Describe the key solution: a system that uses deterministic financial tools as the source of numerical truth, with a local SLM interpreting or presenting validated results.
•	Introduce Financial X-Ray and Money Wrapped as two interfaces to the same source-backed computation, rather than two independent systems.
•	State the actual experimental outcome: base and tuned each selected the expected tool on 48/80 held-out cases; adaptation did not improve the aggregate figure. Refer to the benchmark as routing, not financial answer accuracy.
•	Close with the tested scope and open research questions; omit promotional adjectives and unverified commercial claims.

Introduction paragraph A — why this matters

•	Explain the distinction between access to a transaction history and understanding its meaning.
•	Identify concrete tasks that users may want to do: find expenses by category, compare periods, inspect charges, or reason about a possible change.
•	Discuss why conventional reporting requires the user to translate a personal question into filters, categories and comparisons.
•	Discuss how language models can reduce that interaction burden, but an articulate answer can still contain a wrong amount or address the wrong question.
•	Cite FinQA/ConvFinQA for the difficulty of financial numerical reasoning, not as direct evaluation datasets used by COMPASS.

Introduction paragraph B — design motivation and research gap

•	Explain why cloud dependence is a concern when the inputs are personal statements; cite local-first software principles without claiming full offline capability solely from architecture.
•	State the alternative: separate language interpretation, mathematical computation, evidence selection and presentation.
•	Explain why this is particularly suitable for studying small models: the model need not reproduce the capabilities of a large arithmetic/reasoning model if exact functions are available, but it still needs reliable routing.
•	State the gap narrowly: the project investigates a local personal-finance interaction architecture, not a claim that no previous financial tool-using system exists.

Introduction paragraph C — contributions and scope

•	State the computational contribution (integer-cent calculations, inspectable transaction sources, explicit missing-data behavior).
•	State the ML contribution (pinned local SLM, constrained interfaces, model comparisons on a scenario-disjoint synthetic benchmark).
•	State the interaction contribution (estimate/reveal narrative, evidence inspection and user-controlled context).
•	State the research scope: fictional records, limited financial intents, local prototype; no proven behavior change, general financial advisory capability or commercial release.

Architecture paragraph A — data layer

•	Trace a CSV statement through import, column mapping, normalization, duplicate handling, and local storage.
•	Name SQLite as the persistence layer and explain that the raw source fields and edited categorization are kept distinguishable.
•	Show the relationship between import metadata, transaction IDs and coverage. Point to Dev 2's section for the schema and arithmetic rather than duplicating the equations.

Architecture paragraph B — processing and model boundary

•	Follow a user query through controlled request interpretation, tool/argument validation, deterministic calculation and a structured result with supporting rows.
•	Explain that model interpretation is constrained by the permitted request schema; the inspected implementation does not permit arbitrary SQL or arbitrary tools.
•	Distinguish the response-generation step from its authority: the local SLM may produce explanatory language, but the tool result determines the facts shown.
•	Explain what occurs when an answer is not supported: clarify, abstain or label an explicit degraded deterministic path.
•	Mention the alternative browser prototype separately, so the hosted demo is not mistaken for a remotely hosted Qwen runtime.

Architecture paragraph C — application surfaces and practical trace

•	Show how overview, X-Ray, chat, Wrapped and scenario exploration share underlying financial facts.
•	Use one fictional example (the $747.06 May recorded surplus) to show how a user can move from a displayed number to transactions and a what-if calculation.
•	Explain the division between the persistence layer, deterministic tools, conversational service and presentation layer in the figure caption.
•	Cite release notes and smoke evidence as engineering evidence only; don't claim the latest full-model journey has run.

Optional if room: mention the modular architecture makes it feasible to change the local model or presentation layer without changing the financial arithmetic; present it as a design property to test, not an established model-independence experiment.

Figure 1 — architecture

Draw a simple vector diagram:

CSV -> ingestion / normalization -> SQLite
                                     |
                              deterministic tools
                                     |
User -> bounded interpretation -> validated request
                                     |
                         tool results + evidence IDs
                                     |
                            local SLM explanation
                                     |
                           claim / evidence checks
                                     |
                          Chat / Wrapped / X-Ray

Use arrows to show which component produces monetary values. No model-generated amounts are authoritative. Label this as a schematic of the implementation; do not imply an unconstrained model selects arbitrary tools.

9. Conclusion — 1 short paragraph

•	Restate what was built and observed.
•	Highlight numerical computation/provenance separation.
•	Note that the frozen comparison showed no measurable fine-tuning improvement.
•	Future work: robust routing, full end-to-end evaluation, quantized runtime parity and human studies.

Dev 1 evidence

•	README
•	app.py
•	Release notes
•	Browser smoke report

Done when: a reader understands the problem, architecture, actual contribution and limits without needing to read the repository.

⸻

DEV 2 — Financial data, mathematics and evidence

Deliverables: Section 4, Section 4.1, Table 1 and a brief input to the Discussion.

Time	Task
15 min	Describe fictional financial data
35 min	Financial equations and engine
25 min	X-Ray / provenance
20 min	Table 1
15 min	Verify example and evidence
10 min	Review and handoff
120 min	Total

4. Data and deterministic financial engine

Paragraph 1 — data

•	Fictional checking and savings records, synthetic merchants, incomes, expenses, refunds and transfers.
•	Schema: date, transaction description, amount in integer cents, account and identifier.
•	Explain classification, explicit correction, duplicate detection and preservation of source fields.
•	Distinguish missing coverage from zero activity. Do not claim verified bank balance reconciliation.

Paragraph 2 — mathematics
Let a_i denote signed transaction amounts in integer cents in a selected period t. Define eligible income, expense and refund index sets I_t, E_t and R_t.

I_t = \sum_{i\in\mathcal I_t}|a_i|,
\qquad
E_t = \sum_{i\in\mathcal E_t}|a_i|,
\qquad
R_t = \sum_{i\in\mathcal R_t}|a_i|

N_t = E_t-R_t, \qquad S_t=I_t-N_t

•	N_t is net spending; S_t is recorded cash-flow surplus, not a bank account balance.
•	Transfers and unresolved transactions are excluded according to tool rules.
•	Percentage change is undefined for a zero or missing previous-period baseline; explicitly distinguish this from zero.
•	For a month-over-month metric M: change = (M_t − M_(t−1))/|M_(t−1)| × 100 when the baseline is available and nonzero.
•	Replacement scenario: S'_t = S_t + r − r', where r is the original expense and r' the proposed replacement. Assumptions must be visible.

Worked fictional example (optional compact paragraph):
May income $3,700.00; net spending $2,952.94; recorded surplus $747.06. Replacing $1,275.00 rent with $1,500.00 gives $522.06 recorded surplus under the scenario assumptions.

4.1 Evidence and provenance

•	Describe stable row IDs, included/excluded rows and source immutability.
•	Explain that the same financial engine backs overview, chat and story results.
•	Describe X-Ray reconciliation and visible coverage warnings.
•	Explain how invalid/stale evidence can prevent a claim from being displayed.
•	Note that some Guess/What If? evidence-persistence requirements and imported-month coverage issues remain recorded as release defects; don't imply every displayed result has persistent evidence.

DEV 2 detailed paragraph prompts — what to actually say

Data paragraph A — what was constructed

•	Identify the financial transaction fixtures as fictional statements, not real bank-account information.
•	Explain what each row represents: a dated transaction with a description, signed amount, account and source identity.
•	Explain why multiple months and accounts are useful: they test period aggregations, category filters and how transfers can appear in more than one account.
•	Describe deliberate difficult cases where evidenced: malformed input, duplicates, refunds, unknown transaction classifications and partial periods.
•	Distinguish financial fixtures (test exact arithmetic) from Dev 3's language benchmark (test interpreting natural-language requests).

Data paragraph B — validation and normalization

•	Explain that column mappings and sign conventions must be explicit; ambiguous data should not be silently interpreted.
•	Explain exact cent conversion: avoid binary floating-point for authoritative monetary arithmetic and avoid accumulating rounding errors.
•	Explain normalization of dates/descriptions and supported mappings, and describe what the importer does on invalid or unsupported input.
•	Explain why duplicate detection matters when the same statement is imported twice.
•	Explain why corrections are overlays on source data: reclassification must change derived totals without falsely changing the historical statement amount.

Engine paragraph A — classification and eligibility

•	Define the classification types and the treatment of income, expense, refund, transfer and unknown.
•	Explain which rows are eligible for a particular calculation after applying period/category/account filters.
•	Explain why moving $X between accounts is not new consumption or income, even if represented by two ledger rows.
•	Explain why a refund reduces net spending rather than being counted as salary or other income.
•	Unknown activity is disclosed/excluded rather than silently treated as zero or valid spending.

Engine paragraph B — exact arithmetic

•	Define a signed integer-cent amount and the eligible transaction sets used by the equations above.
•	Connect the formulas to what a user sees: income, net spending and recorded surplus.
•	Distinguish recorded cash-flow surplus from total account balance or money available to spend.
•	State the assumptions required for period comparison: available baseline and coverage; a zero denominator has no percentage change.
•	Explain when the interface should withhold a claim or warn that a period is incomplete rather than interpreting missing transactions as zero activity.

Engine paragraph C — insights and scenarios

•	Explain how category totals, largest expenses and awards are derived from ranking eligible records or aggregates, not from model-generated numbers.
•	Explain the contrast between an estimate (user supplied) and the reveal (deterministically calculated).
•	Explain how trend/heatmap views summarize period or daily activity while retaining the distinction between absence of data and zero activity.
•	Explain What If? as a counterfactual recalculation under a stated assumption. Include the replacement-rent formula and one numerical example from existing evidence.
•	Do not claim a forecast of actual future balances or that the chosen hypothetical assumption is recommended.

Evidence paragraph A — what provenance means

•	Define provenance as the connection between a displayed metric and the exact input records/calculation that support it.
•	Specify what is inspectable: transaction IDs, included rows, excluded rows with reasons, calculation result and coverage warnings.
•	Explain why a source reference is useful: a user can audit the amount against the original data and correct categorization if appropriate.
•	Explain reconciliation: recompute the deterministic aggregate from its eligible rows; if the values do not reconcile, do not display an unsupported total.
•	Distinguish a transaction-backed fact from a derived scenario or a self-reported personal explanation.

Evidence paragraph B — worked case and verification

•	Show the May fictional income/net spending/surplus example and, if space allows, the $94.52 corrected ALDI/food-at-home smoke-test result.
•	Explain the import → correction → recomputation → evidence sequence and how the resulting source row remains inspectable.
•	Report the engineering verification without overstating scope: 43 answers checked, 20 unsupported claims blocked, no unsupported claims shown in that recorded check.
•	Identify the two P1 entries in the release check: imported-month coverage and persistence of Guess/What If? evidence. Confirm their status at the chosen freeze commit before describing them as current defects.
•	End by explaining why Dev 3's model is not authorized to compute these exact amounts itself.

Optional if room: briefly discuss ordering ties, missing-period visualization, and partial coverage behavior only where your actual tool contracts or tests establish those details.

Table 1 — metric-to-source-row mapping

Metric	Supporting data	Rule
Income	Eligible income rows	Integer-cent sum
Net spending	Expense and refund rows	E − R
Recorded surplus	Income, expense and refund rows	I − N
Category award	Eligible category rows	Verified ranking
Largest expense	Eligible expense rows	Deterministic ordering
Wrapped reveal	Selected-period records	Same amount/evidence as tool result
What If?	Baseline rows and explicit inputs	Scenario recomputation

Dev 2 evidence

•	compass/ directory — analytics, contracts, db, importer, classification, scenarios, grounding, xray, claims.
•	Fictional fixtures
•	Release financial checks
•	Browser smoke report

Done when: a reader can reproduce the sample arithmetic, distinguish recorded cash flow from balance, and see how amounts relate to evidence.

⸻

DEV 3 — Model, methodology, results and error analysis

Deliverables: Sections 2, 5, 6, 6.1, 8 plus Tables 2–3.

Time	Task
15 min	Related work and citations
25 min	Foundation model and training configuration
20 min	Tool orchestration / local inference
15 min	Benchmark and metric definitions
20 min	Table 2 and results paragraph
15 min	Table 3, error analysis and discussion
10 min	Review and handoff
120 min	Total

2. Related work — one concise paragraph

•	Financial numerical reasoning: FinQA (Chen et al., 2021) and ConvFinQA (Chen et al., 2022).
•	Tool-augmented generation: ReAct (Yao et al.) and structured tool execution.
•	Parameter-efficient fine-tuning: LoRA (Hu et al.) and QLoRA (Dettmers et al., 2023).
•	Use verified bibliographic fields for any final references. State the distinction: COMPASS deals with local personal transaction records and constraints, not identical benchmark tasks. Do not claim superiority over these systems.

5. Model specialization and orchestration

5.1 Base model and adaptation

•	Qwen3-1.7B; pinned base and tokenizer revision in the runtime manifest.
•	LoRA rank 16, alpha 32, dropout 0.05, targeting q_proj, k_proj, v_proj, o_proj.
•	Explain the low-rank update W' = W_0 + (alpha/r) BA, with frozen base weights.
•	Check training configuration/logs for steps, epochs, learning rate, optimizer, batch size, seeds, hardware and training time. If not documented, state unreported. Do not invent them.
•	Distinguish LoRA training, any actually documented QLoRA training configuration, direct MPS/PEFT inference and later GGUF quantization. Verify training precision before labeling the training QLoRA.

5.2 Constrained orchestration

•	Deterministic interpretation establishes a validated bounded request; model output must preserve the request in the inspected routing code.
•	Restrict tool names and arguments to approved interfaces.
•	Execute calculations using tools; pass structured results to model assistance.
•	Compare numeric claims/evidence against permitted results; reject or label degraded output.
•	Document clarification, unsupported questions, missing data and timeout behavior.
•	Explain that programmatic constraints protect execution independently of model accuracy.

5.3 Local inference

•	Document native ARM64 M5 / PyTorch MPS and pinned model/adapter setup.
•	Direct PEFT path is not quantized in the release notes.
•	Latest inspected branch documents merging adapter into base, converting to F16 GGUF, Q4_K_M quantization and a versioned local Ollama tag/digest.
•	Ollama is an optional developer runtime. Behavioral parity with direct PEFT is pending; do not present the converted model as equally accurate without evaluation.
•	Full current live-model SLM-to-tool-to-response journey and current memory/latency benchmark remain pending.

6. Experimental methodology and results

Research questions

1.	How accurately do the model conditions select financial tools and valid arguments?
2.	Does specialization improve measured routing on held-out scenarios?
3.	What do the engineering audits show about deterministic validation and local execution?
4.	Human usability and practical quantization trade-offs are future questions where evidence remains incomplete.

Data and protocol

•	The routing benchmark contains 160 synthetic examples: 80 training, 80 held-out.
•	Training scenarios: category spending, clarification missing data, expense total, income total.
•	Test scenarios: comparisons, largest expenses, merchant questions and surplus.
•	Scenario-disjoint split; report zero duplicate questions and the repository's reported leakage check, rather than claiming comprehensive independent verification.
•	This benchmark split is distinct from financial CSV fixtures. Do not assume it is the entire adapter training corpus without checking training logs.
•	Base, prompt-only and tuned conditions evaluated on the same locked 80 cases; no exclusions in reported benchmark.
•	Use the pinned dataset hash and three-condition ablation artifact as one consistent reference run.

Metric definitions (critical)

•	Tool match = exact expected tool match / 80.
•	Valid arguments = valid argument checks / 40 applicable tool-requiring cases.
•	Appropriate clarification = correct clarification behavior / 80. The artifact labels this abstention_rate; it is not the fraction of refusals.
•	Numeric-pattern avoidance = no flagged currency/decimal patterns in routing output / 80. The artifact labels this groundedness_rate; it does not establish semantic correctness or full evidence-grounded answer quality.
•	Mean latency = recorded descriptive generation latency in the selected run; no latency confidence interval.
•	Engineering tests and browser smoke verification are separate from model benchmark metrics.

DEV 3 detailed paragraph prompts — what to actually say

Related work paragraph A — research context

•	FinQA: explain the importance of financial numerical reasoning and explicit reasoning programs. COMPASS does not benchmark on FinQA; it uses synthetic personal transactions.
•	ConvFinQA: explain the challenge of multi-turn financial questions whose interpretation may rely on earlier turns.
•	FinGPT: position domain-oriented and parameter-efficient financial language models as relevant background, not a directly measured competitor.
•	ReAct/Toolformer: motivation for connecting language models to external operations. Explain how COMPASS differs: the allowed financial request is independently bounded and validated, and deterministic computation is authoritative.
•	LoRA/QLoRA: explain the relevance to specialization under resource constraints; don't claim the exact QLoRA training procedure unless the training artifact confirms it.
•	Qwen3: identify the actual model family and why the 1.7B variant was chosen (resource-constrained deployment objective, not a measured claim that it is optimal).

Model paragraph A — actual architecture/configuration

•	Identify base model, model size, tokenizer version and the pinned revision. Use the runtime manifest rather than guessing.
•	Explain the division between the frozen language-model parameters and the learned adapter.
•	Describe the targeted attention projections, rank, alpha and dropout; provide the LoRA equation and define each matrix/dimension if space permits.
•	Explain how a task-specific adapter is meant to modify tool-selection/argument behavior without memorizing private statements.
•	Distinguish the separate language benchmark's 80/80 split from training data actually used by the adapter; check logs before making a statement about training-set size.
•	Record known optimizer, batch size, learning rate, steps, epochs, seeds and compute environment. If absent, state this reproducibility limitation and avoid fabricating values.
•	Distinguish the achieved adapter artifact from intended future fine-tuning improvements.

Model paragraph B — bounded request and tool contracts

•	Walk through a natural-language request such as asking for the largest three expenses in a month: intended tool, month and limit.
•	Explain that the inspected Python conversation service routes against a deterministic validated request and rejects a changed request; do not describe the SLM as having unrestricted autonomous choice.
•	Describe allowlisted names, permissible argument types/ranges, and how unexpected output is rejected.
•	Discuss the difference between identifying the correct tool, providing the right parameters, executing a deterministic function, and faithfully explaining the result.
•	Describe evidence IDs and the structured tool-result handoff; explain how model-generated explanations can be accepted or rejected independently from the financial sum.
•	Explain how invalid JSON, unsupported intents, insufficient data, timeouts and unavailable models lead to clarification, rejection or explicitly labeled degraded behavior.
•	Describe tone/follow-up behavior only as implemented intent or tested invariance; the routing benchmark cannot establish tone quality.

Model paragraph C — local runtime and quantization

•	Name the verified Apple Silicon ARM/MPS setup and local direct PEFT runtime.
•	Explain local-file model availability and setup/runtime distinction; a model download can be needed even if ordinary processing is local.
•	Distinguish adapter fine-tuning from adapter merging: merging produces combined model weights suitable for conversion, not a second training run.
•	Explain GGUF F16 conversion followed by Q4_K_M inference quantization, using the currently documented optional developer path.
•	Explain why quantization is relevant to memory/latency, but do not assign a measured speed or memory saving that the project has not measured.
•	Describe the versioned Ollama tag, manifest digest and loopback boundary. Keep runtime parity and final full-model journey separate from browser tests.

Evaluation paragraph A — hypothesis and setup

•	State the hypothesis that task specialization may increase routing and argument validity compared with the base.
•	State how the locked synthetic dataset tests distinct held-out scenario families, not simply new wording for the same intent categories.
•	Explain the reason for the synthetic data: privacy and controllable expected outcomes; acknowledge template effects and limited external validity.
•	List all three conditions and identify what the prompt-only condition changes. Compare the same benchmark cases, not different splits.
•	Specify 80 examples per condition, 40 applicable argument cases, no exclusions reported, pinned file hashes and recorded model identity.
•	Record generation/runtime settings from the artifact if available. Disclose missing run/version evidence instead of asserting perfect reproducibility.
•	Clarify that the published test run is a routing-output evaluation, not actual end-to-end user interaction with a live tool and financial evidence.

Evaluation paragraph B — scoring and statistics

•	Define each metric as a count divided by its correct denominator before presenting a percentage.
•	Explain why argument accuracy is conditional on the 40 applicable cases rather than all 80.
•	Explain that appropriate clarification is an accuracy measure (whether clarification was appropriate), not how frequently the model abstains.
•	Explain exactly what the numeric regex checks in the raw routing output; a malformed or irrelevant output can still satisfy numeric-pattern avoidance.
•	Separate measured mean generation latency from claims about throughput, cold-start time, memory use or end-to-end latency.
•	For binomial rates, report Wilson intervals from the stored artifact. Paired test significance would require case-level analysis; do not infer it from aggregate rates.
•	Distinguish a release target from an actual result and a test count from a sample size for model evaluation.

Results paragraph — tell the story, not just repeat the table

•	State that base and tuned have identical aggregate results (48/80 tool matches, 15/40 valid arguments, 59/80 appropriate clarification).
•	State that the prompt-only condition reduces tool matching to 35/80 while argument validity increases by one case to 16/40; describe this as a measured trade-off, not causal proof.
•	Explain the apparent 100% numeric-pattern avoidance narrowly and why it does not imply 100% financial correctness.
•	Note latency in the selected run; do not mix numbers from the release notes or other runs with this table.
•	State that the hypothesis of measured fine-tuning improvement is unsupported in this frozen comparison.
•	Discuss whether the design can still be useful despite weak routing performance: deterministic guards protect a bounded execution path, but do not ensure all requests are successfully answered.

Error analysis and discussion — prompts

•	Contrast invalid JSON with a valid but incorrect tool call, and correct tool selection with incorrect date/category/limit arguments.
•	Explain why those categories can overlap and why the error table cannot be summed as a count of distinct failed queries.
•	Choose at most one actual raw output example from the JSONL records; show question, expected tool/arguments and observed error, with synthetic labels.
•	Identify the observed prompt-only parse failures as an empirical limitation, not proof of a general prompting mechanism.
•	Consider scenario-disjoint generalization and data coverage as hypotheses for future study, not established causes.
•	Propose the most relevant missing baseline: deterministic-only routing; compare success/coverage, compute latency and quality of explanations if tested later.
•	Explain the architectural ablation that would isolate computation, argument validation and numeric/evidence checking; clearly label it proposed.
•	End with what the research can responsibly conclude: routing accuracy is unresolved, the guard boundary is a distinct engineering contribution, and the system still needs real end-to-end and human evaluation.

Optional if room: provide a one-line formalization of a valid action as belonging to a tool allowlist, satisfying schema/argument checks and matching the bounded request. Do not add a new unmeasured ML result.

Table 2 — three-condition ablation comparison (same artifact/run)

Metric	Base	Prompt-only	Tuned
Correct tool match	48/80 (60.00%)	35/80 (43.75%)	48/80 (60.00%)
Valid arguments	15/40 (37.50%)	16/40 (40.00%)	15/40 (37.50%)
Appropriate clarification	59/80 (73.75%)	41/80 (51.25%)	59/80 (73.75%)
Numeric-pattern avoidance	80/80 (100%)	80/80 (100%)	80/80 (100%)
Mean latency (seconds)	1.715	1.508	1.729

Source: model/gate4/ablation_comparison.json. Do not mix this latency table with the distinct latency measurements in the release notes or frozen SLM-first comparison.

Results paragraph

•	Base and tuned conditions obtained identical aggregate routing, arguments and clarification scores.
•	Prompt-only yielded fewer correct tool matches but one additional correct argument case.
•	All conditions avoided flagged numeric patterns in this routing benchmark.
•	The base/tuned 95% Wilson interval for tool match is 49.05–70.04%; argument validity is 24.22–52.97%; clarification accuracy is 63.18–82.14%; numeric-pattern avoidance is 95.42–100%.
•	Do not claim that overlapping intervals prove equivalence or that descriptive differences are statistically significant.
•	Distinguish release thresholds from empirical results.

6.1 Error analysis — Table 3

Error	Base	Prompt-only	Tuned
JSON parse failures	8	43	8
Tool mismatch	32	45	32
Argument failure	25	24	25
Clarification failure	21	39	21
Possible numeric invention flags	0	0	0

Categories overlap; do not sum them into a total number of unsuccessful requests.

•	Discuss examples of missing limits, invalid date formats or wrong tools; use examples from the stored raw results.
•	Note the observed prompt-only parsing regression and absence of aggregate improvement from LoRA.
•	Do not speculate about causal mechanisms without evidence.

8. Discussion — concise synthesis

•	Routing is not equivalent to arithmetic accuracy: a correctly calculated answer can still answer the wrong question.
•	Deterministic validation addresses one part of the trust problem but is not sufficient to establish semantic correctness.
•	The negative adaptation result motivates additional data, tool-contract alignment and broader scenario generalization evaluation.
•	A deterministic-only baseline, full end-to-end semantic/evidence evaluation and an ablation of claim validation would help isolate the architectural contribution, but are future experiments unless independently completed.
•	Quantized runtime memory/latency and behavioral parity are future evaluation targets.

Dev 3 evidence (read these first)

•	Benchmark dataset report
•	Benchmark lock and hashes
•	Three-condition ablation
•	Evaluation script
•	Base outputs and tuned outputs
•	Full SLM-first evaluation status
•	Runtime manifest
•	Release notes
•	Local SLM runtime and conversation boundary
•	Ollama conversion commit

Done when: all three model conditions appear in one consistent benchmark table and the paper accurately explains what each metric can and cannot prove.

⸻

DEV 4 — UX, privacy, accessibility and limitations

Deliverables: Sections 3.1, 7, Limitations, Ethical Considerations, Figure 2 and final formatting.

Time	Task
25 min	UX and Wrapped
15 min	Figure 2
25 min	Privacy and safety
15 min	Accessibility and verification
20 min	Limitations and ethics
10 min	Bibliography consolidation
10 min	Final compile/formatting
120 min	Total

3.1 User experience and Money Wrapped

•	Contrast passive dashboard reporting with participatory financial storytelling.
•	Describe seven implemented story cards: estimate, reveal, income sources, category award, largest expense, daily heatmap, coverage and narration.
•	Explain how user estimates precede actual financial reveals.
•	Describe Financial X-Ray's evidence inspection path.
•	Confessional is optional, user-provided context, not verified transaction information; explicit consent before persistent memory.
•	Tone affects presentation, not the authoritative financial number.
•	What If? explores conditional changes, not definitive advice.
•	Mascot interaction states and reduced-motion fallback.
•	Do not claim improved comfort, comprehension or financial outcomes without human data.

DEV 4 detailed paragraph prompts — what to actually say about UX

UX paragraph A — interaction design goal

•	Explain the difference between browsing a static dashboard and interacting with a guided story of one's own financial records.
•	Cite Segel and Heer on narrative visualization: balance ordered story presentation with reader-driven exploration. Use that as rationale, not proof of improved wellbeing.
•	Describe the deliberate estimate-before-reveal sequence: invite an initial guess and compare it with the deterministic result.
•	Connect the user's ability to investigate a result to Financial X-Ray; emphasize user agency to inspect or correct a claim.

UX paragraph B — features with a purpose

•	Estimate/reveal: contrast a user-entered belief with a computed amount; the estimate is not a source transaction.
•	Income sources: show what contributes to cash flow; don't imply surplus is the actual bank balance.
•	Money Awards: describe a playful, rule-based highlight tied to source-backed categories or merchants; no moral judgment about spending.
•	Largest expense: show the computed ranking with inspectable evidence.
•	Daily heatmap: visualize patterns by day while respecting missing coverage and accessible alternatives.
•	Coverage/narration: explicitly disclose incomplete or uncertain data; model narration may communicate but cannot change the underlying financial metric.
•	What If?: let people enter a hypothetical change, understand conditional effects and compare alternatives, without framing results as a prescription.
•	Confessional: invite user-supplied explanatory context without assuming motives; consent separates saved memory from transient context.
•	Tone/mascot: communication style and interaction feedback are distinct from the financial result, with reduced-motion and fallback behavior.
•	Mention only the UX behavior backed by the current app and smoke artifacts; avoid promising improved engagement or emotional outcomes.

UX paragraph C — one coherent journey

•	Choose one fictional user who imports a statement, makes an estimate, sees the computed reveal, opens evidence, optionally adds context and explores a scenario.
•	Explain which screens/actions connect those steps and identify a coverage or model-unavailable state the reader could encounter.
•	Provide Figure 2 as a compact diagram, not a grid of unrelated screenshots. If attaching an existing screenshot, use the fictional-data screenshot and cite its artifact.
•	Avoid treating the illustrative journey as a completed participant study or live-model evaluation.

Figure 2 — Wrapped user journey

Import -> Estimate -> Reveal -> Inspect evidence
                                      |
                        Reflect (optional context)
                                      |
                           Explore What If? scenario

Label this as an illustrative user journey, not the exact ordering of every seven-card screen.

7. Privacy, safety and accessibility

•	Local SQLite storage; no cloud inference by default.
•	Constrained local inference and optional loopback Ollama.
•	Synthetic-only data for demonstrations and documented benchmark.
•	Explicit consent for memory persistence; deletion and reset controls.
•	Network/model-download setup exceptions and runtime boundaries.
•	Malformed imports, invalid outputs, timeouts and stale evidence.
•	Responsive, keyboard, reduced-motion and contrast checks where verified.
•	Browser smoke artifact reports no external browser or backend attempts in the recorded run.
•	Local privacy audit reports 512 tracked text files inspected with no findings; this is heuristic evidence, not a complete security audit.
•	State no authentication or encryption at rest, and deletion cannot erase OS backups.

DEV 4 detailed paragraph prompts — what to actually say about privacy and accessibility

Privacy paragraph A — principle and boundary

•	Define local-first in the context of this prototype: local transaction storage and local financial computation, with model inference intended to remain local in normal use.
•	Cite Kleppmann et al. as design motivation, not as a security certification or a claim that every local-first ideal is implemented.
•	Describe the direct local model runtime and loopback-only optional Ollama; distinguish the browser-only static demo, which uses browser storage and is not the hosted SLM.
•	Explicitly discuss installation: initial model/dependency downloads may need network access; distinguish those setup activities from financial-data processing.
•	State what the runtime should receive (bounded requests and structured results) and what it should not obtain (unrestricted tools, raw statements by default or arbitrary database access).

Privacy paragraph B — consent and data lifecycle

•	Explain where imported data, transaction corrections and derived records persist.
•	Distinguish original source records, inferred classification and user-provided Confessional notes.
•	Explain when context is session-only and when explicit consent permits storage; describe how users may delete stored context separately or clear local data.
•	Explain the deletion boundary: application-level data deletion does not guarantee erasure from backups, snapshots or recovery mechanisms.
•	Highlight that absence of account authentication and encryption at rest means physical-device access remains an unresolved threat.
•	Avoid asserting confidentiality against every attacker.

Safety paragraph C — failure handling and threat model

•	Malformed files or filenames: input validation and safe rejection.
•	Malicious or invalid model requests: approved tool names, argument validation and no arbitrary tool execution.
•	Wrong amounts: deterministic calculations and checked claims before display.
•	Missing or stale records: coverage warnings and fail-closed/degraded handling.
•	Local model failure: explicit status/retry or clearly labeled deterministic operation.
•	Inappropriate interaction: keep self-reported context separate from financial facts; avoid judgmental or directive treatment.
•	Explain the threat model's limits: no comprehensive independent penetration testing or security certification.

Accessibility paragraph D — testable properties

•	Describe desktop/mobile layout and visible navigation.
•	Describe keyboard interaction, focus, chart-equivalent tables and reduced-motion support where the stored documentation or smoke results verify them.
•	Explain why users need clear loading, missing-data, error and source-inspection states.
•	Distinguish automated/browser testing and documented contrast checks from inclusive usability testing with human participants.
•	Do not claim full WCAG compliance or accessibility across every platform unless independently established.

Engineering verification paragraph

•	Report 1,599 Python tests passed in 40.46 seconds on Dec 17 at commit 20848d8, as documented in release notes (not proof the latest branch tip passed).
•	Browser smoke covered synthetic import, correction, evidence, Wrapped, persistence and deletion; distinguish deterministic/browser rehearsal from a full live-model run.
•	Financial release checks report 43 answers checked, 20 unsupported claims blocked and zero unsupported claims shown in that check. Do not extrapolate to all possible questions.
•	Human usability pilot has no recorded participants in the inspected artifact.

Limitations — short, explicit

•	Small synthetic benchmark and limited intents; transfer to real records unknown.
•	No measurable aggregate fine-tuning gain.
•	No complete latest live-model interaction benchmark, and no demonstrated PEFT/Ollama parity.
•	No human usability outcomes, broad hardware evaluation or independent security certification.
•	No encryption at rest or authentication; incomplete coverage and scenario evidence-persistence issues remain documented.
•	Cite test runs only for the commit and scope they cover.

Ethical considerations — short paragraph

•	Avoid financial shame and unsolicited prescriptive guidance.
•	Separate user-provided context from factual transactions.
•	Consent-based context retention, synthetic data, explicit uncertainty.
•	Be transparent about data storage and deployment boundaries.
•	Do not present estimates as actual account balances or clinical/financial outcomes.

DEV 4 detailed paragraph prompts — limitations and ethical reflection

•	Scientific validity: synthetic templates and small scenario-disjoint benchmark limit generalization; numerical-pattern avoidance is not semantic grounding; tuning did not improve aggregate benchmark scores.
•	Model deployment: full live model journey and quantized parity are incomplete in the inspected evidence; isolated tests do not establish end-to-end performance.
•	Data coverage: financial statements may be incomplete, categories may be wrong and unsupported formats require explicit rejection. Recorded cash flow is not a bank balance.
•	User evidence: automated rehearsal does not measure comfort, perceived judgment, comprehension, retention or real financial behavior; no human pilot results were recorded.
•	Privacy/security: local processing reduces a particular transmission risk but not device-access, configuration or OS backup risks. No at-rest encryption/authentication in the documented prototype.
•	Ethical: personal finance is sensitive; avoid unsupported inferences about a person's circumstances and avoid directing financial decisions. Ensure users can decline memory and inspect underlying records.
•	Future work: prioritize a consented fictional-data usability pilot, semantic and evidence grounding evaluation, local runtime parity and improved protection at rest. Keep new experiments out of this writing sprint.

Optional if room: write a compact threat-model table with risk, mitigation and residual limitation. Do not add a sixth mandatory visual to the deadline.

Dev 4 evidence

•	Current README
•	Browser smoke report
•	Privacy leakage audit
•	Privacy/offline report
•	Usability pilot status
•	Release checks and two P1 items
•	Release notes

Done when: the UX section states what a user can do, the privacy section states actual controls and limitations, and the paper compiles with readable figures and tables.

⸻

Recommended scholarly references — what each developer should cite

These are recommended literature sources, not papers the team has already reproduced. Cite selectively in the appropriate paragraphs. Use publisher/venue BibTeX exports where available; verify full author lists, titles and publication metadata when assembling references.bib. The paper should contain citations only to sources actually discussed.

Suggested citation	Link	Owner / where to use	Point supported
Chen et al. (2021), FinQA: A Dataset of Numerical Reasoning over Financial Data, EMNLP	ACL Anthology	Dev 1/2/3: Introduction, Engine, Related Work	Financial question answering and numerical reasoning
Chen et al. (2022), ConvFinQA: Exploring the Chain of Numerical Reasoning in Conversational Finance Question Answering, EMNLP	ACL Anthology	Dev 3: Related Work	Conversational numerical reasoning across turns
Yang, Liu and Wang (2023), FinGPT: Open-Source Financial Large Language Models	arXiv	Dev 3: Related Work	Domain specialization and data-centric financial LMs
Yao et al. (2023), ReAct: Synergizing Reasoning and Acting in Language Models, ICLR	OpenReview	Dev 1/3: Architecture, Related Work	Language models interleaving reasoning with external actions
Schick et al. (2023), Toolformer: Language Models Can Teach Themselves to Use Tools	arXiv	Dev 3: Related Work / routing	Motivation for external calculator-like tools and tool arguments
Hu et al. (2022), LoRA: Low-Rank Adaptation of Large Language Models, ICLR	OpenReview	Dev 3: Adaptation	Frozen model weights and low-rank trainable updates
Dettmers et al. (2023), QLoRA: Efficient Finetuning of Quantized LLMs, NeurIPS	arXiv	Dev 3: Adaptation / resource constraints	Memory-efficient adapter training with quantized frozen weights; only claim actual QLoRA use if confirmed
Yang et al. (2025), Qwen3 Technical Report	arXiv	Dev 3: Foundation model	Actual Qwen3 model family
Kleppmann et al. (2019), Local-first software: You own your data, in spite of the cloud, Onward!	Author publication page	Dev 1/4: Introduction, privacy	User-controlled data and local/offline design
Segel and Heer (2010), Narrative Visualization: Telling Stories with Data, IEEE TVCG	Publication and BibTeX	Dev 4: UX	Guided narratives combined with interactive exploration

Minimum references by developer

•	Dev 1: FinQA (problem), Kleppmann et al. (local-first motivation), ReAct (architecture context).
•	Dev 2: FinQA (numerical reasoning and explainability); project source/fixture artifacts for actual formulas and claims.
•	Dev 3: ConvFinQA, FinGPT, ReAct, Toolformer, LoRA, QLoRA and Qwen3. If space is tight, cite related tools together in one paragraph.
•	Dev 4: Segel and Heer (Money Wrapped), Kleppmann et al. (local-first controls); use project smoke/privacy artifacts for measured system behavior.

Reproducibility/software references: cite the exact model card, SQLite, PyTorch, Transformers/PEFT, llama.cpp and Ollama as applicable in the implementation notes or appendix with version/revision; these are not substitutes for peer-reviewed related work. Keep your own repository evidence separate from external scholarly literature. For a genuine anonymous submission, anonymize project-specific artifact links according to the venue/instructor's requirements.

Claim-to-reference example: “Prior financial QA benchmarks expose challenges in numerical reasoning and multi-turn query interpretation (Chen et al., 2021, 2022). We study a different problem: constrained tool orchestration over local personal transaction records.” This supports the research context without implying COMPASS was evaluated on FinQA or ConvFinQA.

Shared final assembly checklist

At minute 110, all owners should have committed or shared their sections, bibliography entries, figures and evidence notes. Dev 4 compiles and coordinates formatting; everyone checks their own statements in parallel. Do not start a new experiment in this period.

☐	Abstract, Introduction, Related Work, Architecture and UX joined.
☐	Deterministic engine, mathematical definitions and provenance included.
☐	Model configuration, methodology, Tables 2–3 and discussion included.
☐	Privacy, limitations, ethics and conclusion included.
☐	Figure 1 and Figure 2 readable at final size.
☐	Table 1, Table 2, Table 3 cite or identify corresponding evidence.
☐	Every result includes denominator or test scope; distinguish different benchmark runs.
☐	Numeric-pattern avoidance is not represented as comprehensive semantic grounding.
☐	Fine-tuning described honestly: no measurable gain on the frozen comparison.
☐	Human usability claims removed or clearly marked unmeasured.
☐	Record exact source/evaluation commits. Test count is 1,599 at 20848d8; not an independently re-run result at bf66d0a.
☐	No actual financial data or secrets included.
☐	All bibliography entries checked and cited.
☐	Instructor's page/anonymity requirements satisfied.
☐	Compile twice with bibliography as needed, then inspect final PDF for clipped tables, broken references and overfull boxes.
☐	Attach final PDF and source, plus existing reproducibility materials if permitted.

Defer until after the paper

•	Human participant study.
•	New training runs and deterministic-only model comparison.
•	Full actual-model interaction/semantic correctness evaluation.
•	PEFT vs Ollama parity, throughput, memory and repeat-latency benchmarking.
•	Additional adversarial or architecture ablations.
•	Resolve all commercial-release defects, production security and user authentication.

These are worthwhile future work, not prerequisites for honestly writing the course paper within eight person-hours.
