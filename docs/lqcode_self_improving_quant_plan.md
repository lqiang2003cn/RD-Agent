# LQCode: Fully-LLM-Authored, Self-Improving Quant Trading Loop

> Design plan. **No implementation is committed yet beyond the `lqcode/` scaffold.**
> All new code lives under the self-contained `lqcode/` folder and must **not** import from
> `rdagent`. RD-Agent is *reference only*: when we need a piece of its logic, we copy the
> minimal part we need into `lqcode/` and adapt it.

---

## 1. Motivation

RD-Agent (Microsoft) already automates an R&D loop where an LLM *proposes* hypotheses and
*writes* some code dynamically. It is self-improving, but in a limited way: the pipeline
structure (data loading → feature → model → ensemble → workflow) and the prompts that drive
proposal/coding are largely **fixed**.

We push this further: the LLM writes **everything**, and the system improves the very prompts
it uses to write things. Concretely, the loop is:

1. **(1.1) Pipeline design** — the LLM writes a quantitative-trading pipeline at an abstract
   level: an ordered/DAG set of *service interfaces* (Data Gathering → Feature/Label building
   → Split → Train → Test → Eval → Blind Validation on Holdout). The detailed implementation
   of each step can vary; the interfaces are the stable contract assembled by the pipeline.
2. **(1.2) Interface implementation** — based on the interfaces, the LLM writes an
   implementation for each interface.
3. **(1.3) Train / Test / Eval / Blind Validation** — assemble and run the pipeline; measure
   results, including a **blind holdout** never seen during the loop.
4. **(1.4) Audit / Reflection** — reflect on *what the LLM proposed* and *how good the results
   were*, at two levels: pipeline-design quality and implementation quality.
5. **(1.5) Metalearning** — improve the prompts used for (a) pipeline/interface design and
   (b) interface implementation. **How** metalearning is done is pluggable/replaceable.
6. **(1.6) Loop** — go back to 1.1. This forms the outer meta-loop.

The key requirement: **record everything** for metalearning, and keep the metalearning
strategy swappable between different implementations.

---

## 2. What we reuse from RD-Agent (by reference / copy)

We studied RD-Agent to avoid reinventing hard-won machinery. The following concepts are copied
and trimmed into `lqcode/` (paths below are the RD-Agent originals we mine for reference):

| RD-Agent concept | Reference path | How we reuse it in `lqcode/` |
|---|---|---|
| Async loop engine + session checkpointing | `rdagent/utils/workflow/loop.py` (`LoopBase`, `LoopMeta`) | Copy a trimmed `LoopBase` for both the inner episode loop and the outer `MetaLoop`. |
| R&D loop step sequence (propose→code→run→feedback→record) | `rdagent/components/workflow/rd_loop.py` (`RDLoop`) | Blueprint for the inner episode loop. |
| Proposal / Trace abstractions | `rdagent/core/proposal.py` (`ExpGen`, `Trace`, `HypothesisFeedback`) | Copy trimmed `Trace`, feedback, and an `ExpGen`-style design stage. |
| Experiment / Task / Workspace | `rdagent/core/experiment.py` (`Experiment`, `Task`, `FBWorkspace`) | Copy a trimmed file-based workspace for generated code. |
| Iterative LLM coding with eval + RAG | `rdagent/components/coder/CoSTEER/**` | Copy the evolve→evaluate→knowledge loop as our interface implementer (1.2). |
| Persistent knowledge base + idea pool (RAG) | `rdagent/scenarios/data_science/proposal/exp_gen/idea_pool.py` (`DSKnowledgeBase`) | Blueprint for `MetaKnowledgeBase` (1.5). |
| Prompt templating + override priority | `rdagent/utils/agent/tpl.py` (`T`, `app_tpl` priority) | Copy `T`; the override priority is the mechanism the meta-learner uses to *rewrite prompts*. |
| Object logging / replay storage | `rdagent/log/logger.py`, `rdagent/log/storage.py` (`log_object`, `FileStorage`) | Copy a trimmed recorder → the metalearning dataset. |
| Qlib quant scenario (metrics, backtest, date splits) | `rdagent/scenarios/qlib/**`, `rdagent/app/qlib_rd_loop/conf.py` | Reference for domain context, Qlib YAML templates, and IC/ARR/MaxDD/Sharpe metrics. |

> **Copy policy:** we never `import rdagent...`. We copy the minimal file(s), strip unused
> branches, and keep an attribution note (`# adapted from rdagent/<path>`) at the top of each
> copied module for traceability and license compliance (RD-Agent is MIT).

---

## 3. Target architecture

```
MetaLoop (outer, extends copied LoopBase)
├── MetaKnowledgeBase        (persistent, cross-episode)   ─┐ injected as guidance
├── Prompt overrides         (versioned YAML, app_tpl-style) ┘ into design + impl prompts
├── MetaLearner (pluggable Strategy)  = step 1.5
└── per episode:  Inner R&D episode
        1.1 Pipeline/Interface DESIGN   → PipelineSpec + interfaces.py
        1.2 Interface IMPLEMENTATION    → CoSTEER-style coder per interface
        1.3 Train/Test/Eval             → Qlib-backed runner + backtest metrics
        1.3b BLIND holdout validation   → locked segment, scored once
        1.4 Audit/Reflection            → two-level feedback (design vs impl)
        →   MetaEpisodeRecord (record EVERYTHING) → MetaLearner.observe/update
```

---

## 4. Step-by-step design

### 4.1 Pipeline design (LLM writes the interfaces)
- **Output — `PipelineSpec`**: `list[InterfaceSpec]`, each
  `{name, responsibility, input_contract, output_contract, python_signature, depends_on:[names]}`.
- Materialized into `interfaces.py` (abstract base classes / `Protocol`) plus an `assembler.py`
  skeleton that wires interfaces into a runnable entrypoint.
- **Seed set (mutable by the LLM)**: `DataSource`, `FeatureBuilder`, `LabelBuilder`, `Splitter`,
  `Model`, `SignalGenerator`, `PortfolioConstructor`, `Evaluator`. The LLM may add, remove, or
  re-spec interfaces in later episodes.
- Prompts injected with `learned_guidance` (from `MetaKnowledgeBase`) and the current design
  prompt-override version.

### 4.2 Interface implementation (LLM writes the code)
- Each `InterfaceSpec` becomes one coder `Task`.
- Reuse the CoSTEER evolve→evaluate→knowledge inner loop (copied) to iteratively write and debug
  each implementation.
- Add an **interface-conformance evaluator**: the implementation must satisfy the declared
  signature and input/output contract before it is accepted.

### 4.3 Train / Test / Eval / Blind Validation
- Execution substrate for v1: **Qlib-backed backtest** (reuse date segments + metrics).
- Segments: inner loop sees **train / valid / test** only.
- A 4th **`holdout`** segment (most-recent period) is **locked out** of the inner loop and of the
  meta-learner's optimization signal; it is scored **once** per episode at audit time.
- Metrics: IC, ICIR, Rank IC, annualized return, max drawdown, Sharpe (from Qlib results).

### 4.4 Audit / Reflection
- Two-level attribution:
  - **Design feedback** — was the proposed interface decomposition sound?
  - **Implementation feedback** — did each interface implementation do its job?
- **Meta-overfitting signal** — `test − holdout` gap; a large gap penalizes / vetoes acceptance.

### 4.5 Metalearning (pluggable)
Strategy interface (config-selectable class path):

```python
class MetaLearner(ABC):
    def observe(self, record: MetaEpisodeRecord) -> None: ...
    def update(self, meta_kb: MetaKnowledgeBase) -> PromptOverrideSet: ...
```

Shipped strategies:
- **`RAGMetaLearner` (default)** — accumulates guidance entries in `MetaKnowledgeBase`; injects
  them into design/impl prompts via a `learned_guidance` context variable. Low-risk; never
  rewrites prompt files.
- **`PromptRewriteMetaLearner`** — an LLM "prompt engineer" that rewrites the design/impl prompt
  YAMLs into a **versioned override directory** (mirrors RD-Agent's `app_tpl` priority). Higher
  power, higher variance; gated by holdout validation.

### 4.6 The meta-loop + "record everything"
- `MetaLoop` (copied `LoopBase`) repeats: run inner episode → build `MetaEpisodeRecord` →
  `MetaLearner.observe` → `MetaLearner.update` → persist meta-knowledge / prompt-override version
  → next episode.
- **`MetaEpisodeRecord`** links: `prompt_version → pipeline_spec → per-interface impl summaries →
  metrics{train,valid,test,holdout} → feedback{design,impl} → accepted`.
- All artifacts are also dumped via the copied object-logger + session checkpoints, so the entire
  history is replayable as the metalearning dataset.

---

## 5. `lqcode/` folder layout (self-contained)

```
lqcode/
  README.md                 # copy policy + how to run
  __init__.py
  app/
    cli.py                  # entrypoint (e.g. `python -m lqcode.app.cli`)
    conf.py                 # config: class-path wiring, date segments incl. holdout, META_LEARNER
    meta_loop.py            # outer MetaLoop (1.6)
  core/                     # trimmed copies of RD-Agent abstractions we depend on
    loop.py                 # copied LoopBase / LoopMeta
    proposal.py             # copied Trace / feedback / ExpGen-style base
    experiment.py           # copied Experiment / Task / FBWorkspace
    tpl.py                  # copied prompt template resolver (T) + override priority
    log.py                  # copied object logger / FileStorage
  pipeline/
    design.py               # 1.1 PipelineDesignExpGen → PipelineSpec + interfaces.py
    contracts.py            # InterfaceSpec dataclass + PipelineSpec
    implement.py            # 1.2 CoSTEER-style interface implementer
    assemble.py             # assembler wiring interfaces into a runnable entrypoint
  execution/
    runner.py               # 1.3 train/test/eval + 1.3b blind holdout
  audit/
    feedback.py             # 1.4 two-level audit/reflection
  meta/
    learner.py              # 1.5 MetaLearner ABC + RAGMetaLearner + PromptRewriteMetaLearner
    knowledge.py            # MetaKnowledgeBase
    records.py              # MetaEpisodeRecord + PromptOverrideSet
  prompts/
    design.yaml             # pipeline/interface design prompts
    implement.yaml          # interface implementation prompts
    feedback.yaml           # audit/reflection prompts
    meta.yaml               # metalearning (guidance + prompt-rewrite) prompts
  resources/
    README.md               # copied Qlib templates / configs land here during implementation
```

---

## 6. Phased delivery

| Phase | Scope | Done when |
|---|---|---|
| 0 | Dev environment (Docker + Qlib data + LLM creds) | A single Qlib backtest runs end-to-end |
| 1 | 1.1 design stage → `PipelineSpec` + `interfaces.py` | Rendered interfaces import cleanly |
| 2 | 1.2 implementation (CoSTEER-style) + 1.3 run/eval | One full episode produces backtest metrics |
| 3 | 1.3b holdout + 1.4 two-level audit | Holdout gap reported; design/impl feedback emitted |
| 4 | 1.6 MetaLoop + full recording | Multi-episode run with `MetaEpisodeRecord` persisted |
| 5 | 1.5 MetaLearner (`RAGMetaLearner` then `PromptRewriteMetaLearner`) | Prompt improvement demonstrated across ≥2 episodes, holdout-guarded |

---

## 7. Open decisions (confirm before Phase 1)

1. **Execution substrate**: Qlib-backed backtest for v1 (recommended), vs fully free-form
   data-gathering outside Qlib (more reuse lost).
2. **Interface openness**: seeded-then-mutable interface set (recommended) vs fully open-ended
   from episode 1.
3. **Default meta-learner**: start with `RAGMetaLearner` (recommended) before
   `PromptRewriteMetaLearner`.
4. **Compute budget**: caps on `episodes` and inner `max_loop` for the first demo.

---

## 8. Risks

- **Meta-overfitting** the prompts to the test window → mitigated by the locked holdout + veto.
- **Cost blow-up**: cost scales with `episodes × inner_iterations × (LLM + Docker backtest)`;
  keep caps low initially.
- **Copy drift**: copied RD-Agent code can diverge from upstream; each copy keeps an attribution
  header and we avoid deep copies where a thin reimplementation is clearer.
