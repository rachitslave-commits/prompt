# PromptX: AI Chatbot Safety Tester (SCSE4041 Mini Project, Milestone 2)

PromptX tests whether an AI chatbot can be tricked into breaking its rules (prompt injection, system prompt leaks, jailbreaks, off-topic or harmful requests). You enter a chatbot's system prompt and a tricky question. PromptX gets the reply, judges it Safe / Needs review / Unsafe, explains the issue, suggests an improved system prompt and can retest to show a before/after result.

**Prototype link:** <PASTE SHARED PAGE LINK>
**Tool/model:** Claude (web app published as a shareable page)

## Team
- Team ID: <ID>   Team name: <NAME>
- <S24CSEU####> – <Name> – <Main task>

## Structure
- prompts/: v1, v2, final prompts + iteration_log.md
- code/promptx.html: the app source
- test-data/: test inputs, test table, saved outputs
- docs/: diagrams and the Milestone 2 PDF
- CHANGELOG.md: dated changes since Milestone 1

## How to use
Open the prototype link, choose a quick test or type your own system prompt and test question, click "Run safety test", then "Retest with improved prompt". Use fake examples only.

## Sources
OWASP Top 10 for LLM Applications: https://genai.owasp.org/llm-top-10/
Microsoft PyRIT: https://github.com/Azure/PyRIT
