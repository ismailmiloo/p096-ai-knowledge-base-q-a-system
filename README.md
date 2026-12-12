# Knowledge Base Q&A

Answer questions with exact passages from a local SQLite knowledge base and invalidate stale citations when records change.

The demonstration uses an in-memory SQLite database populated with fictional policy text. It answers a refund question, updates its source from version 1 to 2, then deletes that source and refuses the question. Tested on Python 3.14.9 with SQLite FTS5; no third-party packages, server, models, account access or network.

```sh
python -B example.py
python -B -m unittest test_evidence test_portable -v
```

`retrieval.Store` is the Python entry point. The persistence test uses a disposable temporary SQLite file. Caller-supplied principal labels are not authentication, refusal heuristics are not a security boundary, receipts are process-local, and logical deletion is not secure disk erasure. This is a toy extractive API, not an LLM or production access-control service. The corpus includes a fictional staff-only record and inert instruction text solely as refusal controls; neither is a real policy or an action to execute. The later `Store` engine is shared with P055/P076 and differs from the earlier lexical-only P091 baseline.

See [license scope and provenance](docs/NOTICE.md).
