"""Bounded local embedding retrieval over live operator-owned records."""
import math
import os
from contextlib import closing
from time import monotonic

MAX_RECORDS = 128
BATCH = 8
MIN_SIMILARITY = 0.35
MAX_DIMENSIONS = 4096


class HybridLimit(ValueError):
    """Fixed, safe-to-display corpus limit errors."""


def configured_model():
    return os.getenv("JARVIS_EMBEDDING_MODEL", "").strip()


def candidates(session, mode):
    from document_library import library
    from personal_intelligence import personal_facts
    if mode == "hybrid_documents":
        owner = library.owner(session)
        with closing(library.connect()) as conn:
            rows = conn.execute(
                "SELECT d.id,d.name,c.ordinal,c.location,c.excerpt FROM docs d "
                "JOIN chunks c ON c.doc_id=d.id WHERE d.owner=? ORDER BY d.id,c.ordinal LIMIT ?",
                (owner,MAX_RECORDS+1)).fetchall()
        records = [dict(document_id=i,name=n,chunk=o+1,location=l,excerpt=t)
                   for i,n,o,l,t in rows]
    elif mode == "hybrid_memory":
        records = [dict(name="Personal memory #"+str(f["id"]),location="Operator-reported",
                        chunk=1,excerpt=f["text"])
                   for f in personal_facts(session)]
    else:
        raise ValueError("Invalid hybrid retrieval scope.")
    if len(records)>MAX_RECORDS:
        raise HybridLimit("Hybrid retrieval supports at most 128 source fragments per scope. Use existing keyword search for larger libraries.")
    if any(not isinstance(r["excerpt"],str) or not r["excerpt"].strip() or len(r["excerpt"])>1200 for r in records):
        raise HybridLimit("A source fragment exceeds hybrid retrieval limits.")
    return records


def unit(vector):
    if not isinstance(vector,list) or not 1<=len(vector)<=MAX_DIMENSIONS:
        raise RuntimeError("Invalid embedding dimensions.")
    if any(type(x) not in (int,float) or not -1e6<=x<=1e6 or not math.isfinite(x) for x in vector):
        raise RuntimeError("Invalid embedding values.")
    norm=math.hypot(*vector)
    if not norm:
        raise RuntimeError("Zero embedding.")
    return [x/norm for x in vector]


def rank(question, records, vectors):
    from document_library import tokens
    if len(vectors)!=len(records)+1:
        raise RuntimeError("Embedding count mismatch.")
    q=unit(vectors[0])
    terms=tokens(question)
    result=[]
    for index,(record,vector) in enumerate(zip(records,vectors[1:])):
        v=unit(vector)
        if len(v)!=len(q):
            raise RuntimeError("Embedding dimensions changed.")
        semantic=max(-1.0,min(1.0,math.fsum(a*b for a,b in zip(q,v))))
        lexical=len(terms & tokens(record["excerpt"]))/max(1,len(terms))
        if semantic<MIN_SIMILARITY and lexical==0:
            continue
        score=.75*max(0,semantic)+.25*lexical
        result.append((score,index,dict(record,semantic_score=round(semantic,4),
                                        keyword_score=round(lexical,4),hybrid_score=round(score,4))))
    result.sort(key=lambda x:(-x[0],x[1]))
    return [dict(row,ref=i+1) for i,(_,_,row) in enumerate(result[:3])]


def retrieve(conn, model, question, records, *, authorized, confirmed, request, clock=monotonic):
    if not records:
        return []
    if len(records)>MAX_RECORDS:
        raise HybridLimit("Hybrid corpus too large.")
    inputs=[question]+[r["excerpt"] for r in records]
    vectors=[]
    start=clock()
    for i in range(0,len(inputs),BATCH):
        if not authorized() or not confirmed():
            raise PermissionError("Session or local-only confirmation changed.")
        if clock()-start>100:
            raise RuntimeError("Local embedding time budget exceeded.")
        batch=inputs[i:i+BATCH]
        result=request(conn,"POST","/api/embed",json={"model":model,"input":batch,"truncate":False},
                       timeout=30)
        values=result.get("embeddings")
        if not isinstance(values,list) or len(values)!=len(batch):
            raise RuntimeError("Embedding count mismatch.")
        # Validate each batch immediately, before accumulating it.
        for value in values:
            unit(value)
            if vectors and len(value)!=len(vectors[0]):
                raise RuntimeError("Embedding dimensions changed.")
            vectors.append(value)
    if not authorized() or not confirmed():
        raise PermissionError("Session or local-only confirmation changed.")
    if clock()-start>100:
        raise RuntimeError("Local embedding time budget exceeded.")
    return rank(question,records,vectors)
