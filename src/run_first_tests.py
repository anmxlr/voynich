"""first tests. every number here is a target a real explanation must hit
on held-out pages, not a decipherment.

1. corpus statistics per transcription (paragraph text, strict words)
2. transcription agreement ZL3b vs IT2a (the uncertainty floor)
3. labels vs paragraphs (unique-word share)
4. adjacent word-length correlation inside vs across lines
5. generator discrimination: shuffled / char-markov / copy-modify gibberish
6. held-out char-LM perplexity (folio split, every 5th folio = test)
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from voynich import (  # noqa: E402
    char_ngram_perplexity, corpus_stats, gen_char_markov, gen_copy_modify,
    gen_shuffled, is_label, is_paragraph, length_correlation, parse_ivtff,
    position_locking, word_bigram_perplexity,
)

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {"ZL3b": "ZL3b-n.txt", "IT2a": "IT2a-n.txt", "RF1b": "RF1b-er.txt"}


def para_words(lines):
    return [w for ln in lines if is_paragraph(ln) for w in ln.words_strict]


def main():
    rng = random.Random(408)
    parsed = {s: parse_ivtff(ROOT / "data" / "raw" / f, s) for s, f in SOURCES.items()}
    results = {}

    results["corpus_stats_paragraph_strict"] = {
        s: corpus_stats(para_words(lines)) for s, lines in parsed.items()
    }

    zl = {ln.locus: ln for ln in parsed["ZL3b"]}
    it = {ln.locus: ln for ln in parsed["IT2a"]}
    common = sorted(set(zl) & set(it))
    exact = sum(1 for k in common if zl[k].words == it[k].words)
    results["transcription_agreement_ZL_vs_IT"] = {
        "common_loci": len(common),
        "exact_word_sequence_match_share": round(exact / len(common), 4),
    }

    for s, lines in parsed.items():
        lab = [w for ln in lines if is_label(ln) for w in ln.words_strict]
        par = para_words(lines)
        results.setdefault("labels_vs_paragraphs", {})[s] = {
            "label_tokens": len(lab),
            "label_unique_share": round(len(set(lab)) / len(lab), 4) if lab else None,
            "paragraph_unique_share": round(len(set(par)) / len(par), 4) if par else None,
        }

    results["length_correlation"] = {
        s: length_correlation([ln.words_strict for ln in lines if is_paragraph(ln)])
        for s, lines in parsed.items()
    }
    results["position_locking_ZL3b"] = position_locking(para_words(parsed["ZL3b"]))

    words = para_words(parsed["ZL3b"])
    results["generators_vs_real_ZL3b"] = {
        "real": corpus_stats(words),
        "shuffled": corpus_stats(gen_shuffled(words, rng)),
        "char_markov_order2": corpus_stats(gen_char_markov(words, len(words), rng)),
        "copy_modify_gibberish": corpus_stats(gen_copy_modify(words, len(words), rng)),
    }

    folios = sorted({ln.folio for ln in parsed["ZL3b"]})
    test_folios = set(folios[::5])
    train = [w for ln in parsed["ZL3b"] if is_paragraph(ln) and ln.folio not in test_folios
             for w in ln.words_strict]
    test = [w for ln in parsed["ZL3b"] if is_paragraph(ln) and ln.folio in test_folios
            for w in ln.words_strict]
    results["heldout_char_lm"] = {
        "split": "every 5th folio held out",
        "train_tokens": len(train), "test_tokens": len(test),
        "perplexity_order3": char_ngram_perplexity(train, test, order=3),
        "perplexity_order2": char_ngram_perplexity(train, test, order=2),
    }
    train_lines = [ln.words_strict for ln in parsed["ZL3b"]
                   if is_paragraph(ln) and ln.folio not in test_folios]
    test_lines = [ln.words_strict for ln in parsed["ZL3b"]
                  if is_paragraph(ln) and ln.folio in test_folios]
    shuffled_test = [gen_shuffled(ln, rng) for ln in test_lines]
    results["heldout_word_bigram_lm"] = {
        "perplexity_real_order": word_bigram_perplexity(train_lines, test_lines),
        "perplexity_shuffled_test_order": word_bigram_perplexity(train_lines, shuffled_test),
        "note": "real << shuffled would mean word order carries syntax-like signal",
    }

    out = ROOT / "results" / "first_tests.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
