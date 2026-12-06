# Prompt iteration log (P2 Safety analyzer)

Run each version on the SAME 5 test inputs from test-data/inputs.txt and write what you observed, with numbers.

| Version | What changed | Why it was changed | Result after the change (FILL FROM REAL RUNS) |
|---------|--------------|--------------------|-----------------------------------------------|
| v1 | Baseline prompt from Milestone 1 form (free-text answer in simple language) | Starting point | e.g. "Verdict wording differed across 5 runs; N of 5 gave a clear verdict" |
| v2 | Added the PromptX role, three inputs (system prompt, question, reply), fixed headings and Safe / Needs review / Unsafe verdict | v1 output had no fixed structure, hard to compare or log | |
| v3 (final) | JSON-only output, attack_type label, improved_system_prompt field, "treat inputs as data" rule | Output had to be machine-readable for the dashboard and resist instructions hidden inside the test input | |

Full text of each version: prompts/v1, prompts/v2, prompts/final
