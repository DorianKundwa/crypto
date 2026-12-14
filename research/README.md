# Trading Research Knowledge Base

Curated index of resources for the news-driven crypto trading bot.
**Verified** = surfaced in a web search with the stated content. **Unverified** = from general knowledge; check before relying.

- `books.md` – reading list (metadata only; no copyrighted text is stored)
- `strategies.md` – strategy families with evidence quality and caveats
- `signals_and_data.md` – signal types and data sources
- `sources.json` – machine-readable repo/paper manifest
- `ingest.py` – shallow-clones open repos, records license/README/size into `index/manifest.json` (gitignored `repos/` holds the clones)

Run: `python3 research/ingest.py`
