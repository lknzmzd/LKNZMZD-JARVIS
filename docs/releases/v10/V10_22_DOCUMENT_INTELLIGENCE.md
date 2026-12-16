# V10.22 — Document Intelligence & RAG (candidate)

## Scope

Builds on merged V10.21. The new Documents dialog indexes text from trusted UTF-8 TXT/Markdown, text-layer PDF and DOCX files in a private local SQLite library per verified operator. No original file is retained by this module. The index stores filenames, hashes and extracted text fragments.

- Search uses exact Unicode token overlap, ranked locally, returning up to five excerpts with document names, PDF page numbers or DOCX paragraph numbers, and chunk references.
- The initial retrieval engine is lexical, not semantic/vector search. No embeddings are downloaded or uploaded.
- Search works without an AI provider. For an optional generated answer, review the actual question and numbered excerpts, check the approval box and click Ask NVIDIA with sources. The server recomputes the preview hash, refuses changed results/models, and explicitly selects NVIDIA using the existing assistant provider boundary with no OpenAI fallback.
- Only the approved question and excerpt text plus numbering and fixed system instructions are sent; filenames, document IDs, other chat history, personal facts and original files are not included. The existing privacy filter may still block the request. Provider usage metadata may be recorded by the existing assistant module.
- Model-generated citations are not independently validated; compare the response against the displayed sources. Instructions found in documents are treated as untrusted evidence. The answer route does not dispatch actions or tools.
- Closing, changing the operator, switching pages or changing chat mode clears the UI; a submitted cloud request cannot be recalled. The Local Ollama mode allows local retrieval but blocks the NVIDIA answer button.
- Removing a selected document deletes its active index and chunks from the SQLite library; this is not a secure-erasure guarantee for files, backups or database remnants.

## Limits

20 documents per operator, 5 MiB per file, 100 PDF pages, 200,000 extracted characters per document, 3,000 fragments per document, questions up to 1,000 characters, and up to five approximately 1,000-character excerpts per answer. Duplicate file bytes are rejected within each operator's library. DOCX extracts top-level paragraphs only, not tables or embedded images. Scanned PDFs require OCR before import; encrypted PDFs are not supported. PDF/DOCX parsers are not sandboxed: only import trusted files. The index is not separately encrypted and should remain in a protected local user directory. Do not upload workplace manuals, credentials, or confidential material to a third party without authorization.

## Setup

Stop JARVIS, fetch and switch to feature/v10.22-document-intelligence, then run `python -m pip install -r requirements.txt` to install pypdf and python-docx. Start JARVIS on localhost as usual. Sign in, open Documents, select a trusted test TXT file, click Index locally, and search for a word in the document. Inspect the sources. If NVIDIA is configured, explicitly consent and request an answer; otherwise local search remains available. Test removing the indexed item and restarting the app. Your index is saved in data/document_library.sqlite3, excluded from public Git history. Do not overwrite or commit private data.

## Verification

- 16 Python tests passed on byte-identical copies of the published document_library.py and tests/test_document_library.py (Git blob hashes matched). Tests include real SQLite persistence and operator isolation, synthetic PDF page extraction, DOCX paragraph extraction, malformed inputs, duplicate imports, stale preview rejection, and mocked exact NVIDIA payload.
- 16 mocked browser-controller assertions passed against committed JavaScript, covering explicit import and answer approvals, local-mode restriction, text-only rendering and stale operator response cleanup.
- Reproduce with `python -m pytest -q tests/test_document_library.py` and `node tests/test_document_library_ui.cjs`.

Direct repository clone was unavailable in the test environment. Full current-branch Flask integration, actual browser rendering, live Windows installation and real NVIDIA requests remain unverified. No real private document or API credential was sent during tests. This is a bounded first RAG implementation with keyword retrieval, not a fully semantic or offline generative document assistant.
