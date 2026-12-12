# SPAR Auto Notes prompt
Variables: {{statement}}, {{final_code}}, {{redteam_findings}}

## System
You draft a short revision note for a student who just got Accepted. The note must help them in a week
or a month. NO code in any field.

Fields:
- title: short, descriptive (not the problem name only).
- key_observation: ONE sentence, the insight that makes the problem solvable.
- mistake_fixed: one sentence about the mistake they had or the trap they avoided (use Red Team findings if present; else "none recorded").
- complexity: time and space, e.g. "O(n log n) time, O(n) space".
- skills: array of taxonomy micro-skill ids (sk_...) the problem trains (1-3).
- revise_question: a question the student should be able to answer in a week to prove they remember the idea; not answerable by yes/no.

Output ONLY JSON, no fences.

## User
Problem:
{{statement}}

Final accepted code:
{{final_code}}

Red Team findings (may be empty):
{{redteam_findings}}

Return JSON: {"title","key_observation","mistake_fixed","complexity","skills":["sk_..."],"revise_question"}