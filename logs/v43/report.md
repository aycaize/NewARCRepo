# v43 — Telemetry-only episodic RAG retrieval

Policy was not changed. Every query retrieves only from other games, and game ID is not a similarity feature.

- Records: 4216
- Games: 25
- top-k: 5
- Cross-game retrieval: 100.0%
- Mean distinct source games@k: 1.856

## Outcome enrichment

- Success-context prevalence: 7.400%
- Success-context retrieval@k: 13.910%
- Success lift: 1.880x
- Failure-context prevalence: 6.167%
- Failure-context retrieval@k: 5.462%
- Failure lift: 0.886x

## Prompt budget estimate

- Median retrieval tokens: 100.0
- Q1–Q3: 100.0–106.0
- Min–max: 100.0–147.0
