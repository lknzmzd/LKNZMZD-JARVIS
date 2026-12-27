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
                       priority=task["priority"], id=task["id"], revision=task["revision"],
                       recurrence=task["recurrence"])
    elif source == "plans":
        from personal_plans import plans
        for plan in plans.snapshot(session):
            current = next((s for s in plan["steps"] if s["state"] in ("review_required", "ready")), None)
            yield dict(title=plan["goal"], status=plan["status"], id=plan["id"],
                       completed=plan["completed"], total=plan["total"],
                       next_step=dict(title=current["title"], state=current["state"]) if current else None,
                       steps=[dict(title=s["title"], state=s["state"]) for s in plan["steps"]])
    elif source == "memory":
        from personal_intelligence import personal_facts
        for fact in personal_facts(session, include_review=True):
            yield dict(title=fact["text"], id=fact["id"], updated=fact["updated"],
                       review=fact["review"]["state"])
    elif source == "notebook":
        from jarvis.memory import bench_log
        for note in bench_log.notes(session):
            board = {"c3": "ESP32-C3 SuperMini", "cam": "ESP32-CAM"}.get(note["board"], "")
            excerpt = " · ".join(filter(None, (board, note["servo"], note["reference"], note["observation"])))
            yield dict(title=note["label"], id=note["id"], created=note["created"], excerpt=excerpt)
    elif source == "workshop":
        from jarvis.memory import project_parts
        data = project_parts.snapshot(session)
        for part in data["parts"]:
            yield dict(title=part["name"], id=part["id"], kind="part", stock=part["stock"],
                       missing=part["missing"], required=part["required"],
                       excerpt=" · ".join(filter(None, (part["location"], part["reference"]))))
        for build in data["builds"]:
            shortages = [dict(name=r["name"], missing=r["missing"]) for r in build["lines"] if r["missing"]]
            yield dict(title=build["name"], id=build["id"], kind="build", copies=build["copies"],
                       missing=build["missing"], shortages=shortages[:3], short_types=len(shortages),
                       excerpt=" · ".join(r["name"] for r in build["lines"]))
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
    groups, unavailable, truncated = {}, [], []
    sources = ["tasks", "plans", "memory"]
    # Preserve the existing owner/admin-only document boundary.
    if session.get("role") in ("owner", "admin"):
        sources.extend(("documents", "notebook", "workshop"))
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
                if source in ("notebook", "workshop") and len(detail) > 400:
                    # Keep long logs out of results but preserve context around a match.
                    start = next((m.start() for m in re.finditer(r"[^\W_]+", detail)
                                  if _fold(m.group()) in terms), 0)
                    start = max(start - 90, 0)
                    record["excerpt"] = (("…" if start else "") + detail[start:start+400]
                                         + ("…" if len(detail) > start+400 else ""))
                ranked.append((rank, record))
        except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
            unavailable.append(source)
            continue
        ranked.sort(key=lambda pair: pair[0], reverse=True)
        if len(ranked) > LIMIT:
            truncated.append(source)
        groups[source] = [row for _, row in ranked[:LIMIT]]
    return dict(groups=groups, unavailable=unavailable, limit=LIMIT, truncated=truncated)
