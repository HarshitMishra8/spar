"""Use person A's app/llm.py when it exists; otherwise a local stub with the same signature."""
try:
    from app.llm import call_json  # type: ignore
    USING_STUB = False
except Exception:  # not merged yet
    USING_STUB = True

    def call_json(prompt_name: str, variables: dict) -> dict:
        if prompt_name == "quiz":
            return {
                "question": "stub",
                "options": ["a", "b", "c", "d"],
                "answer_index": 0,
                "explanation": "This bug makes the program give a wrong answer on inputs that hit the "
                               f"case described as: {variables.get('bug_description', 'the bug')}.",
            }
        raise NotImplementedError(f"stub has no prompt {prompt_name}")