# LQCode

Self-contained implementation of a **fully-LLM-authored, self-improving quantitative trading
loop**. See the design plan in [`../docs/lqcode_self_improving_quant_plan.md`](../docs/lqcode_self_improving_quant_plan.md).

## Ground rules

- **Self-contained.** Nothing under `lqcode/` may `import rdagent...`. This package must run on
  its own.
- **RD-Agent is reference only.** When we need a piece of RD-Agent's logic, we **copy** the
  minimal part into `lqcode/`, trim it, and add an attribution header
  (`# adapted from rdagent/<path>`). RD-Agent is MIT-licensed, so copying with attribution is fine.
- **Old RD-Agent code is never modified.**

## Layout

```
app/         entrypoint, config, and the outer MetaLoop (step 1.6)
core/        trimmed copies of the RD-Agent abstractions we rely on
pipeline/    1.1 pipeline/interface design + 1.2 implementation + assembly
execution/   1.3 train/test/eval + blind holdout validation
audit/       1.4 audit / reflection (two-level feedback)
meta/        1.5 pluggable metalearning (knowledge base, records, learners)
prompts/     prompt templates (design / implement / feedback / meta)
resources/   copied Qlib templates / configs (added during implementation)
```

## Status

Scaffold only. Implementation proceeds by phase (see the plan, §6) once the open decisions in
the plan (§7) are confirmed.
