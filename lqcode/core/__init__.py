"""Trimmed copies of the RD-Agent abstractions LQCode depends on.

Planned modules (each carries an ``# adapted from rdagent/<path>`` header when added):
- ``loop.py``       -- async loop engine + session checkpointing (from rdagent/utils/workflow/loop.py)
- ``proposal.py``   -- Trace / feedback / ExpGen-style base (from rdagent/core/proposal.py)
- ``experiment.py`` -- Experiment / Task / file-based workspace (from rdagent/core/experiment.py)
- ``tpl.py``        -- prompt template resolver with override priority (from rdagent/utils/agent/tpl.py)
- ``log.py``        -- object logger / replay storage (from rdagent/log/*)
"""
