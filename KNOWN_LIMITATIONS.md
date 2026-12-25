# Known limitations

## External integrations

- Telegram Bot API was not called in the audit environment.
- Bitrix24 REST was not called because no portal webhook was supplied.
- Google Drive was not called because no OAuth credential was supplied.
- OpenAI-compatible LLM and embeddings were not called because no API key was supplied.
- Qdrant remote retrieval was not called because no running Qdrant instance was supplied.
- AdsPower, YouTube UI and Claude or ChatGPT browser sessions were not opened.
- Blender render and FFmpeg media assembly were not rerun because the source snapshot depends on private assets and a local render environment.

## Project limits

- The Sales Agent local test uses deterministic qualification fallback. LLM structured-output quality still needs a separate provider-backed run.
- Bitrix24 sync has an uncertain-mutation path. A timeout is recorded as uncertain and needs reconciliation before retry.
- The RAG local fallback combines cosine ranking with a two-term lexical rescue rule. It is measured separately from embeddings and Qdrant, which remain untested here.
- RAG conflict resolution across independent documents needs a dedicated policy and benchmark. Version replacement for one document ID is tested.
- The RAG benchmark is synthetic and does not measure business search-time savings or production cost.
- AltHistAnalyze browser selectors and manual download steps depend on external UI state. The manual fallback remains part of the design.
- Blocktoon contains legacy comments and episode-specific patches. The public source snapshot documents the known V218 resolution discrepancy and normalizes the 4K command for the portfolio copy.
- The source snapshots are reviewable code packages. They are not drop-in builds without the original private asset libraries, credentials and desktop dependencies.
