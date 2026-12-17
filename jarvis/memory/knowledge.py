import json
import os
from difflib import SequenceMatcher

DATA_DIR = "data"
KNOWLEDGE_FILE = os.path.join(DATA_DIR, "knowledge.json")


def _load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_knowledge():
    return _load_json(KNOWLEDGE_FILE, {"qa_pairs": []})


def save_knowledge(data):
    _save_json(KNOWLEDGE_FILE, data)


def normalize_text(text: str) -> str:
    return " ".join(text.lower().strip().split())


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()


def find_best_answer(question: str, threshold: float = 0.82):
    data = load_knowledge()
    qa_pairs = data.get("qa_pairs", [])

    best_match = None
    best_score = 0.0

    for item in qa_pairs:
        saved_question = item.get("question", "")
        score = similarity(question, saved_question)

        if score > best_score:
            best_score = score
            best_match = item

    if best_match and best_score >= threshold:
        return {
            "answer": best_match.get("answer"),
            "score": best_score,
            "source": "local_knowledge"
        }

    return None


def save_qa_pair(question: str, answer: str):
    if not question or not answer:
        return

    data = load_knowledge()
    qa_pairs = data.setdefault("qa_pairs", [])

    normalized_question = normalize_text(question)

    for item in qa_pairs:
        if normalize_text(item.get("question", "")) == normalized_question:
            item["answer"] = answer
            save_knowledge(data)
            return

    qa_pairs.append({
        "question": question,
        "answer": answer
    })
    save_knowledge(data)


def list_knowledge():
    data = load_knowledge()
    return data.get("qa_pairs", [])


def clear_knowledge():
    save_knowledge({"qa_pairs": []})