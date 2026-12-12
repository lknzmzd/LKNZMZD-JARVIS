from assistant import ask_text


def coding_explain_code(code: str):
    return ask_text(code, instructions="Explain this code and possible issues clearly.")


def coding_find_bug(error_text: str):
    return ask_text(error_text, instructions="Analyze this programming error and suggest a practical fix.")


def coding_review_snippet(code: str):
    return ask_text(code, instructions="Review for bugs, readability, and structure.")


def coding_general_help(command: str):
    return ask_text(command, instructions="Provide practical software engineering advice.")
