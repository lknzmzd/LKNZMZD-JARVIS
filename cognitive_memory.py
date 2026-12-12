"""Local, operator-scoped cognitive memory. No model or tool execution.
Independent implementation: explicit facts, relationships and bounded retrieval.
"""
import json
import re
import time
import unicodedata

SCHEMA = '''
CREATE TABLE IF NOT EXISTS fact_id_counter (slot INTEGER PRIMARY KEY CHECK(slot=1), last_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS fact_revisions (
 id INTEGER PRIMARY KEY, fact_id INTEGER NOT NULL, owner TEXT NOT NULL,
 value TEXT NOT NULL, valid_from REAL NOT NULL, valid_to REAL NOT NULL);
CREATE INDEX IF NOT EXISTS fact_revision_owner ON fact_revisions(owner,fact_id,id);
CREATE TRIGGER IF NOT EXISTS fact_revision_cleanup AFTER DELETE ON facts
BEGIN DELETE FROM fact_revisions WHERE owner=OLD.owner AND fact_id=OLD.id; END;
'''

STOP = set('my the a an about is what do you remember did i tell me of to and in for on was are with'.split())

def normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', str(text)).casefold().split())

def tokens(text):
    return set(re.findall(r'[^\W_]+', normalize(text))) - STOP

def relation_parts(row):
    if row['kind'] == 'relation':
        parts = json.loads(row['subject'])
        return parts[0], parts[1], row['value']
    if row['kind'] == 'location':
        return row['subject'], 'last reported location', row['value']
    if row['kind'] == 'profile':
        return 'me', row['subject'], row['value']
    return None

def fact_text(row):
    parts = relation_parts(row)
    return ' → '.join(parts) if parts else row['value']

def ranked(rows, query, limit=8):
    q = tokens(query)
    if not q: return []
    result = []
    for row in rows:
        text = fact_text(row)
        terms = tokens(text)
        overlap = q & terms
        if not overlap: continue
        score = 4 * len(overlap) / len(q) + len(overlap) / max(1,len(terms))
        if normalize(query) in normalize(text): score += 2
        result.append((score, row))
    result.sort(key=lambda pair: (pair[0], pair[1]['updated'], pair[1]['id']),reverse=True)
    return [r for _,r in result[:limit]]

def graph(rows, query):
    """Explicit relations only, exact endpoint match; bounded two-hop traversal."""
    frontier = {normalize(query)}; visited = set(); result = []
    for depth in (1, 2):
        following = set()
        for row in rows:
            parts = relation_parts(row)
            if not parts or row['id'] in visited: continue
            ends = {normalize(parts[0]), normalize(parts[2])}
            if ends & frontier:
                result.append({'id':row['id'],'subject':parts[0],'relation':parts[1],'object':parts[2],'hop':depth,'source':'operator-reported','updated':row['updated']})
                visited.add(row['id']); following.update(ends)
                if len(result)>=20: return result
        frontier = following - frontier
    return result

def archive_revision(conn, owner, previous, now):
    conn.execute('INSERT INTO fact_revisions(fact_id,owner,value,valid_from,valid_to) VALUES (?,?,?,?,?)', (previous['id'],owner,previous['value'],previous['updated'],now))
    # Keep a bounded record per fact; no hidden copies after the fact is deleted.
    conn.execute('DELETE FROM fact_revisions WHERE owner=? AND fact_id=? AND id NOT IN (SELECT id FROM fact_revisions WHERE owner=? AND fact_id=? ORDER BY id DESC LIMIT 10)',(owner,previous['id'],owner,previous['id']))

def revision_rows(conn,owner,identifier):
    row=conn.execute('SELECT * FROM facts WHERE owner=? AND id=?',(owner,identifier)).fetchone()
    if not row: return None
    old=conn.execute('SELECT value,valid_from,valid_to FROM fact_revisions WHERE owner=? AND fact_id=? ORDER BY id DESC',(owner,identifier)).fetchall()
    return {'id':identifier,'current':fact_text(row),'updated':row['updated'],'source':'operator-reported','revisions':[dict(r) for r in old]}

def split_fields(text,count):
    parts=[x.strip() for x in text.split('|')]
    if len(parts)!=count or any(not x or len(x)>300 for x in parts):
        raise ValueError(f'Provide {count} fields separated by | (1–300 characters each).')
    if any(re.search(r'\b(?:password|passphrase|pin|api[ _-]?key|secret|credential|private key|access token)\b|\b(?:nvapi-|sk-(?:proj-)?)[\w-]{8,}',x,re.I) for x in parts):
        raise ValueError('Do not store credentials in personal memory.')
    return parts
