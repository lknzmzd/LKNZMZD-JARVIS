"""Conservative heuristic for user-entered text; not a DLP guarantee."""
import re

PRIVATE_TOPICS = ['people', 'security', 'door', 'camera', 'room', 'location', 'presence', 'identity', 'operator', 'session', 'password', 'credential', 'secret', 'token', 'api key', 'private key', 'memory', 'personal', 'internal log', 'confidential', 'employee', 'address', 'screenshot']
_PATTERNS = [(topic, re.compile(r'(?<!\w)' + re.escape(topic).replace(r'\ ', r'[\s_-]+') + r's?(?!\w)', re.I)) for topic in PRIVATE_TOPICS]
_SECRET = re.compile(r'\b(?:nvapi-|sk-(?:proj-)?)[\w-]{8,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b', re.I)


def classify_privacy(text):
    text = str(text or '')
    hits = [topic for topic, pattern in _PATTERNS if pattern.search(text)]
    if _SECRET.search(text):
        hits.append('possible credential or email')
    return {'private': bool(hits), 'hits': hits, 'recommendation': 'local_or_redacted' if hits else 'cloud_ok_if_needed'}
