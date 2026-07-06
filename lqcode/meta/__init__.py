"""Pluggable metalearning (plan step 1.5).

Planned modules:
- ``records.py``   -- ``MetaEpisodeRecord`` + ``PromptOverrideSet`` (record everything)
- ``knowledge.py`` -- ``MetaKnowledgeBase`` (persistent, cross-episode, RAG-queried)
- ``learner.py``   -- ``MetaLearner`` ABC + ``RAGMetaLearner`` + ``PromptRewriteMetaLearner``

The metalearning strategy is swappable via config class-path, so different implementations can
be dropped in without touching the rest of the loop.
"""
