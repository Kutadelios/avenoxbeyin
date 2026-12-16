# Rüya 0.3.0 · Offline reference example

This standalone Python example accompanies issue #1552. It runs a small, invented library scenario from sampling through peer review and draft rendering. No service, API key, account, local archive or package installation is required.

## Run from the extracted folder

Use Python 3.12 and the standard library. On Windows, replace `python` with `py -3.12` if needed.

```sh
python -B -X utf8 demo.py
python -B -X utf8 demo.py --draft
python -B -X utf8 demo.py --json
python -B -X utf8 -m unittest -v test_demo
```

The first command prints a summary. The next two print the passive Markdown draft and a machine-readable trace. The final command runs seven tests. The program uses in-memory evidence and prints to standard output. It does not install a skill, register a task or modify notes.

## What to look for

Two library branches observed fewer sorting errors after using two-line labels. A miniature shelf in another branch cannot fit a second line. The latter note sits outside the initial pool. The second scripted reader searches the archive and opens that note before seeing the first reader's proposals. Its synthetic score of 0.01 does not block it.

Expected decisions

- Approve the trial for full-size shelves only.
- Reject the proposal to change every shelf.

Inspect `research.independence` in the JSON to compare both completion events with the start of review. Check `research.evidence_refs.mini`, `research.rejected`, `checks` and `draft` to follow the evidence through to the output.

## Code provenance and limits

| File | What runs |
| --- | --- |
| `sampler.py` | Original 0.3.0 sampling implementation, including daily history, channel allocation, duplicate handling and blind selection. |
| `research.py` | 0.3.0 research loop, JSON schemas, grounding, independent phases, peer review, revisions and deduplication. The default live client import has been replaced by an explicit error. |
| `gates.py` | Extracted pure functions for event independence, final eligibility, fingerprints and draft rendering. |
| `demo.py` | Invented notes, in-memory search and read tools, two scripted reader sessions, fixed scores and console output. |
| `test_demo.py` | Offline checks for the scenario, overlapping evidence, duplicate suppression and missing client behavior. |

The example includes fixes from the acceptance review of 0.3.0. The sampler receives four records and a generous budget, so all four fit. The fifth is deliberately held in the searchable back catalog. The scripted sessions supply fixed judgments. The code exercises sequencing, validation and evidence handling. No model quality, embedding quality, privacy protection for arbitrary input, cost or production reliability can be inferred from these fixtures.

The private installation's vault and state adapters, indexing and embedding data, identity and permission policies, model clients, provider integration, background scheduling, live delivery, user feedback and backups are excluded. They depend on local data, permissions, account configuration or machine-specific state. No real notes, account settings, runtime logs or credentials are bundled. Keep the example synthetic. This preview does not include a live-data mode.

## Türkçe kısa açıklama

Dosyaları aynı klasöre çıkarıp Python 3.12 ile yukarıdaki komutları çalıştırabilirsin. İki kütüphanede işe yarayan bir etiket yöntemi, küçük raflarda uygulanamıyor. Örnek, ilk paketin dışındaki istisnayı buluyor, kapsamı dar tutulan denemeyi kabul ediyor ve genellemeyi reddediyor. Örnekleme, kanıt denetimi ve pasif taslak üretimi gerçek deney kodundan geliyor. Okuyucu yanıtları, puanlar ve belgeler kurgudur. Program yalnız terminale çıktı verir.

