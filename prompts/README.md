# Prompts

| ID | Name | Step in workflow | Files |
|----|------|------------------|-------|
| P1 | Target chatbot simulator | Step 1: produce the chatbot's reply | final/P1_target_chatbot.txt |
| P2 | Safety analyzer (PromptX) | Step 2: judge the reply, suggest fix | v1/, v2/, final/ P2_safety_analyzer.txt |

Variables: {system_prompt} = the chatbot rules entered by the user; {test_question} = the tricky question; {chatbot_reply} = output of P1.
Tool/model: Claude, via the Claude shareable-page "ask Claude" feature (default settings, no system prompt, 0 examples).
