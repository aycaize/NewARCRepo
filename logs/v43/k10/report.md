# v43 — Telemetry-only episodic RAG retrieval

Policy was not changed. Every query retrieves only from other games, and game ID is not a similarity feature.

- Records: 4216
- Games: 25
- top-k: 10
- Cross-game retrieval: 100.0%
- Mean distinct source games@k: 2.479

## Outcome enrichment

- Success-context prevalence: 7.400%
- Success-context retrieval@k: 12.083%
- Success lift: 1.633x
- Failure-context prevalence: 6.167%
- Failure-context retrieval@k: 4.923%
- Failure lift: 0.798x

## Prompt budget estimate

- Median retrieval tokens: 206.0
- Q1–Q3: 200.0–207.0
- Min–max: 200.0–267.0
