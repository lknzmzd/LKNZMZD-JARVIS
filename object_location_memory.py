"""Local, user-reported object locations backed by the existing notes file.

No cloud calls or camera access. The legacy notes store is shared by the local
installation; this is not authenticated per-user memory.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from threading import RLock

import memory

_LOCK = RLock()
_PREFIX = re.compile(r"^(?:(?:hey |ok )?jarvis[,:\s]+|please\s+|(?:can|could|would) you\s+)", re.I)
# Deliberately narrow grammar: an explicit user-reported location, not inferred facts.
_NOUN = r"[\w][\w'’ -]{0,79}?"
_LOCATION = r"(?:on|in|inside|under|above|behind|beside|near|next to|at|between|by)\s+[^.!?;\n\r]{1,160}"
_FACT = re.compile(rf"^(?:I\s+(?:left|put|placed|stored|keep|kept|moved)\s+(?:my|the)\s+|(?:my|the)\s+)(?P<object>{_NOUN})\s+(?:(?:is|was)\s+)?(?P<location>{_LOCATION})$", re.I)
_SAVE = re.compile(r"^remember(?:\s+that)?\s+(.+)$", re.I)
_RECALL = re.compile(rf"^(?:where\s+(?:is|are)\s+my|where\s+did\s+i\s+(?:last\s+)?(?:leave|put|place|store|keep)\s+(?:my|the)|where\s+was\s+my)\s+(?P<object>{_NOUN})(?:\s+last\s+(?:seen|saved|located))?$", re.I)
# Existing screenshot and tracking commands retain their dedicated routes.
_RESERVED = {'last screenshot', 'screenshot', 'last command', 'last response', 'current project', 'active project', 'location', 'current location'}


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).strip(" .!?")


def _normalize_command(value: str) -> str:
    value = value.strip()
    while True:
        cleaned = _PREFIX.sub('', value, count=1).strip()
        if cleaned == value:
            break
        value = cleaned
    return _clean(value)


def _key(value: str) -> str:
    return _clean(value).casefold()


def _fact(value: str):
    value = _clean(value)
    match = _FACT.fullmatch(value)
    if not match:
        return None
    obj = _clean(match['object'])
    location = _clean(match['location'])
    # Avoid interpreting compound requests, guesses or negations as reliable locations.
    if re.search(r"\b(?:and|or|but|maybe|perhaps|probably|not|never|if|unless|then)\b", obj + ' ' + location, re.I):
        return None
    return obj, location


def _notes():
    """Strict read: don't acknowledge a save over a corrupt legacy notes file."""
    path = Path(memory.MEMORY_FILE)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or not isinstance(data.get('notes'), list):
        raise ValueError('Invalid notes file')
    return data['notes']


def _lookup(notes, obj):
    for note in reversed(notes):
        text = note if isinstance(note, str) else note.get('text', '') if isinstance(note, dict) else ''
        found = _fact(str(text))
        if found and _key(found[0]) == _key(obj):
            stamp = note.get('created_at_iso') if isinstance(note, dict) else None
            return found[1], stamp
    return None


def answer_object_location(command: str) -> str | None:
    """Return a local answer only for supported explicit save/recall commands."""
    text = _normalize_command(str(command))
    save = _SAVE.fullmatch(text)
    fact = _fact(save[1]) if save else None
    recall = _RECALL.fullmatch(text)
    if recall:
        obj = _clean(recall['object'])
        if _key(obj) in _RESERVED or re.search(r'\b(?:nearest|closest|tracked|camera|image|photo|picture|screen)\b', obj, re.I):
            recall = None
    if not fact and not recall:
        return None
    try:
        with _LOCK:
            notes = _notes()
            if fact:
                obj, location = fact
                previous = _lookup(notes, obj)
                if previous and _key(previous[0]) == _key(location):
                    return f'Already saved: your {obj} was last reported {location}.'
                if not memory.remember_note(save[1]):
                    raise RuntimeError('Note was not saved')
                verified = _lookup(_notes(), obj)
                if not verified or _key(verified[0]) != _key(location):
                    raise RuntimeError('Save could not be verified')
                return f'Saved locally: your {obj} was last reported {location}.'
            result = _lookup(notes, obj)
            if result:
                location, stamp = result
                timestamp = f' (saved {stamp})' if stamp else ''
                return f'You last told me your {obj} was {location}{timestamp}. I have not verified its current location.'
            return f'I have no saved location for your {obj}. Tell me where you left it and I can remember that locally.'
    except (OSError, ValueError, TypeError, RuntimeError):
        return 'I could not access or verify the local notes file. No successful memory operation can be confirmed.'
