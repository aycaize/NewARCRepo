# v43 — Telemetry-only episodic RAG retrieval

Policy was not changed. Every query retrieves only from other games, and game ID is not a similarity feature.

- Records: 4216
- Games: 25
- top-k: 3
- Cross-game retrieval: 100.0%
- Mean distinct source games@k: 1.374

## Outcome enrichment

- Success-context prevalence: 7.400%
- Success-context retrieval@k: 14.530%
- Success lift: 1.963x
- Failure-context prevalence: 6.167%
- Failure-context retrieval@k: 5.128%
- Failure lift: 0.832x

## Prompt budget estimate

- Median retrieval tokens: 60.0
- Q1–Q3: 60.0–60.0
- Min–max: 60.0–90.0
