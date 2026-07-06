# Prompts

Prompt templates for LQCode, resolved by the copied template engine (`lqcode/core/tpl.py`).

Planned files:

- `design.yaml` — pipeline / interface design prompts (step 1.1)
- `implement.yaml` — interface implementation prompts (step 1.2)
- `feedback.yaml` — audit / reflection prompts (step 1.4)
- `meta.yaml` — metalearning prompts: guidance synthesis and prompt-rewrite (step 1.5)

The meta-learner may write **versioned override copies** of `design.yaml` / `implement.yaml`
here (or in a sibling versioned directory), taking precedence at render time. This mirrors
RD-Agent's `app_tpl` override priority, reimplemented self-contained.
