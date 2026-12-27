"""One private search across live operator records. No model or shared index."""
import re
import sqlite3
from unicodedata import normalize

LIMIT = 5


def _fold(text):
    return normalize("NFKC", text).casefold().replace("i\u0307", "i")


def _terms(text):
    return set(re.findall(r"[^\W_]+", _fold(text)))


def _records(session, source, query):
    if source == "tasks":
        from personal_tasks import store
        for task in store.snapshot(session)["tasks"]:
            yield dict(title=task["title"], status=task["status"], due=task["due"],
                       priority=task["priority"], id=task["id"])
    elif source == "plans":
        from personal_plans import plans
        for plan in plans.snapshot(session):
            yield dict(title=plan["goal"], status=plan["status"], id=plan["id"],
                       steps=[dict(title=s["title"], state=s["state"]) for s in plan["steps"]])
    elif source == "memory":
        from personal_intelligence import personal_facts
        for fact in personal_facts(session, include_review=True):
            yield dict(title=fact["text"], id=fact["id"], updated=fact["updated"],
                       review=fact["review"]["state"])
    elif source == "documents":
        from document_library import library
        found = set()
        for row in library.search(session, query):
            found.add(row["document_id"])
            yield dict(title=row["name"], id=row["document_id"], location=row["location"],
                       chunk=row["chunk"], excerpt=row["excerpt"])
        for doc in library.list(session):
            if doc["id"] not in found:
                yield dict(title=doc["name"], id=doc["id"])


def search_workspace(session, query):
    """Return bounded groups, keeping missing sources distinct from no matches."""
    from personal_tasks import TaskStore
    TaskStore.owner(session)
    if (not isinstance(query, str) or not 1 <= len(query) <= 160 or
            not query.isprintable() or not _terms(query)):
        raise ValueError("Enter a keyword or phrase of up to 160 characters.")
    phrase = _fold(query.strip())
    terms = _terms(query)
    groups, unavailable = {}, []
    sources = ["tasks", "plans", "memory"]
    # Preserve the existing owner/admin-only document boundary.
    if session.get("role") in ("owner", "admin"):
        sources.append("documents")
    for source in sources:
        ranked = []
        try:
            for record in _records(session, source, query):
                title = record["title"]
                steps = record.pop("steps", [])
                if steps:
                    step = max(steps, key=lambda s: len(terms & _terms(s["title"])))
                    if terms & _terms(step["title"]):
                        record["step"] = step
                detail = record.get("step", {}).get("title", record.get("excerpt", ""))
                text = title + "\n" + detail
                matches = terms & _terms(text)
                if not matches:
                    continue
                rank = (len(matches), phrase in _fold(text), len(terms & _terms(title)),
                        record.get("status") in ("pending", "active"))
                ranked.append((rank, record))
        except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
            unavailable.append(source)
            continue
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        groups[source] = [row for _, row in ranked[:LIMIT]]
    return dict(groups=groups, unavailable=unavailable, limit=LIMIT)
