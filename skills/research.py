from assistant import ask_text


def research_summarize_topic(topic: str):
    return ask_text(topic, instructions="Give a concise useful summary. Do not claim to have browsed.")


def research_breakdown_question(question: str):
    return ask_text(question, instructions="Break down the question and explain what matters.")


def research_compare_items(command: str):
    return ask_text(command, instructions="Compare the items or ideas practically.")


def research_general_help(command: str):
    return ask_text(command, instructions="Provide structured analysis; do not claim live research.")
