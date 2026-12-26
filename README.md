# voynich

attacking the voynich manuscript (beinecke ms 408, parchment 1404-1438)
the only honest way: no translation claims, only falsifiable tests.

every "solution" to this book dies the same way — rules fitted on pages
the solver already saw, cherry-picked folios, no held-out test. so this
repo builds the instrument first:

1. **clean dataset** — the three public eva transliterations (zl3b, it2a,
   rf1b) parsed into one schema, uncertainty preserved, hashes pinned.
2. **first tests** — statistics any real explanation (language / cipher /
   gibberish generator) must reproduce on held-out pages.
3. **falsification harness** (next) — a public test any claimed
   decipherment must pass before anyone should believe it.

## run it

```bash
python3 src/build_dataset.py      # download + parse -> data/processed/lines.jsonl
python3 src/run_first_tests.py    # -> results/first_tests.json
python3 -m unittest discover -s tests
```

pure python 3, no dependencies.

## first results (2026-12-26)

- 34,180 paragraph tokens (zl3b, strict), 7,453 types, 70.6% of types
  appear exactly once, zipf slope -0.89, char conditional entropy 2.12 bits.
- the two independent transliterations agree exactly on only **47.4%** of
  loci. that is the uncertainty floor under every claim about this text.
- labels next to drawings: 73% unique words vs 22% in paragraphs.
  labels behave like names, not sentences.
- adjacent word lengths correlate inside a line (r=0.11) more than across
  line breaks (r=0.03). small, real, replicated in all 3 transcriptions.
- glyph `q` is word-initial 98.9% of the time. `y` is word-final 86%.
  this script has positional rules no normal alphabet has.
- a copy-and-modify gibberish generator does **not** match: too many types
  (11,293 vs 7,453), entropy too high (2.77 vs 2.12 bits). a char-markov
  generator gets closer but still overshoots types and hapax.

full numbers: `results/first_tests.json`, write-up: `FINDINGS.md`.

## data + credit

transliterations from [voynich.nu](https://www.voynich.nu/data/) (cc0):
zl3b by zandbergen-landini, it2a by takahashi, rf1b reference
(derived from zl + claston, not independent). manuscript images:
beinecke rare book & manuscript library, yale, ms 408 (public domain).
sha256 of every raw file is printed by `build_dataset.py`.

## rules of this repo

- no decipherment claim without a held-out test, fixed in advance.
- every number reproducible from raw data by one command.
- negative results get committed too.

by anmol raj, iit bombay '28. small models, hard problems.
