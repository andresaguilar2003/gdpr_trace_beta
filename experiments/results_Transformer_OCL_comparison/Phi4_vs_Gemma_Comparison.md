# Phi-4-mini vs. Gemma-4B OCL Audit Comparison

Both executions used the same preliminary catalogue, per-rule JSON prompt, official activity-to-evidence mapping, deterministic admission gates, targeted static review, and metric definitions.

| Model | Engine | Decisions | Completion | Final rules | CR | Merge groups | Suggested | Static validation | Catalogue coverage | Candidate coverage | Latency (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phi-4-mini | `phi4` | 40 | 97.56% | 43 | -0.0488 | 1 | 3 | 100.0% | 91.18% | 100.0% | 150.385 |
| Gemma-4B | `gemma` | 41 | 100.0% | 44 | -0.0732 | 1 | 4 | 100.0% | 91.18% | 100.0% | 364.137 |

## Interpretation

This is a Transformer-to-Transformer comparison because both model engines completed under the same protocol. Decision completion reports valid structured responses for the 41 requested source rules. The deterministic gates remain the authority for accepting a modification, fusion, or coverage candidate. Compression measures catalogue reduction; it must be read with coverage, because a negative value can reflect deliberate addition of missing official controls.

![Phi-4-mini vs. Gemma-4B comparison](phi4_gemma_transformer_comparison.png)
