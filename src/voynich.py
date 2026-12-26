"""voynich attack: parsing + statistics + generators.

no decipherment claims live here. this module builds a clean, versioned
dataset from the public EVA transliterations and runs falsifiable tests:
statistics that any proposed explanation (language / cipher / gibberish
generator) must reproduce on held-out pages.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

LOCUS_RE = re.compile(r"^<(?P<folio>f[0-9]+[rv][0-9]*)\.(?P<line>[0-9]+),(?P<kind>[^>]*)>\s*(?P<text>.*)$")
PAGE_RE = re.compile(r"^<(?P<folio>f[0-9]+[rv][0-9]*)>\s*<!\s*(?P<meta>[^>]*)>")
META_RE = re.compile(r"\$([A-Z])=(\S+)")


@dataclass
class Line:
    source: str          # ZL3b / IT2a / RF1b
    folio: str           # f1r
    line_no: int
    locus: str           # f1r.1
    kind: str            # raw IVTFF locus kind, e.g. @P0, +P0, =Pt, *L0
    text_raw: str
    words: list          # cleaned words, uncertain readings resolved to first option
    words_strict: list   # cleaned words with uncertain (?) words dropped
    page_meta: dict      # $Q quire, $I illustration, $L currier language, $H hand...


def clean_text(text: str) -> str:
    """resolve IVTFF markup to a plain EVA string. '.' certain space, ',' uncertain."""
    text = re.sub(r"<!.*?;>", "", text)          # comments <!@254;>
    text = re.sub(r"<!.*?>", "", text)
    text = text.replace("<%>", "").replace("<$>", "")
    text = re.sub(r"\[([^:\]]+):[^\]]*\]", r"\1", text)  # [cth:oto] -> cth (first reading)
    text = re.sub(r"@\d+;", "", text)            # special glyph codes
    text = text.replace("{", "").replace("}", "").replace("'", "")
    text = re.sub(r"\s+", "", text)
    return text.strip(".,")


def split_words(cleaned: str) -> list:
    return [w for w in re.split(r"[.,]", cleaned) if w]


def parse_ivtff(path: Path, source: str) -> list:
    lines, meta = [], {}
    for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if raw.startswith("#") or not raw.strip():
            continue
        m = PAGE_RE.match(raw)
        if m:
            meta = dict(META_RE.findall(m.group("meta")))
            continue
        m = LOCUS_RE.match(raw)
        if not m:
            continue
        cleaned = clean_text(m.group("text"))
        words = split_words(cleaned)
        if not words:
            continue
        lines.append(Line(
            source=source,
            folio=m.group("folio"),
            line_no=int(m.group("line")),
            locus=f"{m.group('folio')}.{m.group('line')}",
            kind=m.group("kind"),
            text_raw=m.group("text").strip(),
            words=words,
            words_strict=[w for w in words if "?" not in w and "*" not in w],
            page_meta=dict(meta),
        ))
    return lines


def is_paragraph(line: Line) -> bool:
    return "P" in line.kind


def is_label(line: Line) -> bool:
    return "L" in line.kind


# ---------------------------------------------------------------- statistics

def entropy(counter: Counter) -> float:
    n = sum(counter.values())
    return -sum((c / n) * math.log2(c / n) for c in counter.values()) if n else 0.0


def zipf_slope(counter: Counter) -> float:
    freqs = sorted(counter.values(), reverse=True)
    xs = [math.log(i + 1) for i in range(len(freqs))]
    ys = [math.log(f) for f in freqs]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0.0


def corpus_stats(words: list) -> dict:
    types = Counter(words)
    chars = Counter("".join(words))
    bigrams = Counter()
    for w in words:
        s = "^" + w + "$"
        bigrams.update(zip(s, s[1:]))
    cond = entropy(bigrams) - entropy(Counter(c for pair in bigrams for c in [pair[0]] for _ in range(bigrams[pair])))
    lengths = [len(w) for w in words]
    hapax = sum(1 for c in types.values() if c == 1)
    return {
        "tokens": len(words),
        "types": len(types),
        "type_token_ratio": round(len(types) / len(words), 4) if words else 0,
        "hapax_share_of_types": round(hapax / len(types), 4) if types else 0,
        "mean_word_len": round(sum(lengths) / len(lengths), 3) if lengths else 0,
        "word_len_std": round((sum((x - sum(lengths)/len(lengths))**2 for x in lengths)/len(lengths))**0.5, 3) if lengths else 0,
        "char_unigram_entropy_bits": round(entropy(chars), 3),
        "char_conditional_entropy_bits": round(cond, 3),
        "word_entropy_bits": round(entropy(types), 3),
        "zipf_slope": round(zipf_slope(types), 3),
        "top_words": types.most_common(15),
    }


def position_locking(words: list, min_count: int = 200) -> dict:
    """share of each glyph's occurrences that are word-initial / word-final."""
    total, initial, final = Counter(), Counter(), Counter()
    for w in words:
        total.update(w)
        initial[w[0]] += 1
        final[w[-1]] += 1
    return {
        g: {"count": total[g],
            "initial_share": round(initial[g] / total[g], 3),
            "final_share": round(final[g] / total[g], 3)}
        for g in sorted(total) if total[g] >= min_count
    }


def length_correlation(lines_words: list) -> dict:
    """adjacent word-length correlation inside a line vs across line breaks (F-04 check)."""
    def corr(pairs):
        if len(pairs) < 3:
            return None
        xs = [p[0] for p in pairs]; ys = [p[1] for p in pairs]
        mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
        num = sum((x-mx)*(y-my) for x, y in pairs)
        den = (sum((x-mx)**2 for x in xs) * sum((y-my)**2 for y in ys)) ** 0.5
        return round(num/den, 4) if den else None
    inside, across = [], []
    prev_last = None
    for words in lines_words:
        lens = [len(w) for w in words]
        inside += list(zip(lens, lens[1:]))
        if prev_last is not None and lens:
            across.append((prev_last, lens[0]))
        if lens:
            prev_last = lens[-1]
    return {"inside_line_r": corr(inside), "inside_pairs": len(inside),
            "across_line_r": corr(across), "across_pairs": len(across)}


# ---------------------------------------------------------------- generators

def gen_shuffled(words: list, rng: random.Random) -> list:
    out = words[:]
    rng.shuffle(out)
    return out


def gen_char_markov(words: list, n: int, rng: random.Random, order: int = 2) -> list:
    trans = defaultdict(Counter)
    starts = Counter()
    for w in words:
        s = "^" * order + w + "$"
        starts[w[:order]] += 1
        for i in range(len(s) - order):
            trans[s[i:i+order]][s[i+order]] += 1
    out = []
    for _ in range(n):
        ctx = rng.choices(list(starts), weights=list(starts.values()))[0]
        w = ctx
        for _ in range(14):
            nxt = trans.get(ctx)
            if not nxt:
                break
            c = rng.choices(list(nxt), weights=list(nxt.values()))[0]
            if c == "$":
                break
            w += c
            ctx = (ctx + c)[-order:]
        out.append(w)
    return out


def gen_copy_modify(words: list, n: int, rng: random.Random,
                    copy_prob: float = 0.55, mutate_prob: float = 0.5) -> list:
    """gibberish hypothesis: copy a recent word, mutate a glyph or two."""
    alphabet = sorted(set("".join(words)))
    out = []
    for _ in range(n):
        if out and rng.random() < copy_prob:
            w = list(rng.choice(out[-12:]))
            if w and rng.random() < mutate_prob:
                i = rng.randrange(len(w))
                op = rng.random()
                if op < 0.6:
                    w[i] = rng.choice(alphabet)
                elif op < 0.8 and len(w) > 2:
                    del w[i]
                else:
                    w.insert(i, rng.choice(alphabet))
            out.append("".join(w) or rng.choice(words))
        else:
            out.append(rng.choice(words))
    return out


# ---------------------------------------------------------------- held-out LM

def char_ngram_perplexity(train_words: list, test_words: list, order: int = 3, k: float = 0.1) -> float:
    trans = defaultdict(Counter)
    alphabet = set()
    for w in train_words:
        s = "^" * order + w + "$"
        alphabet.update(s)
        for i in range(len(s) - order):
            trans[s[i:i+order]][s[i+order]] += 1
    v = len(alphabet) + 1
    logp, count = 0.0, 0
    for w in test_words:
        s = "^" * order + w + "$"
        for i in range(len(s) - order):
            ctx, c = s[i:i+order], s[i+order]
            num = trans[ctx][c] + k
            den = sum(trans[ctx].values()) + k * v
            logp += math.log2(num / den)
            count += 1
    return round(2 ** (-logp / count), 3) if count else float("inf")


def word_bigram_perplexity(train_lines: list, test_lines: list, k: float = 0.1) -> float:
    """word-order signal: real order should beat shuffled order if syntax exists."""
    trans = defaultdict(Counter)
    vocab = set()
    for words in train_lines:
        vocab.update(words)
        seq = ["<s>"] + words + ["</s>"]
        for a, b in zip(seq, seq[1:]):
            trans[a][b] += 1
    v = len(vocab) + 2
    logp, count = 0.0, 0
    for words in test_lines:
        seq = ["<s>"] + words + ["</s>"]
        for a, b in zip(seq, seq[1:]):
            logp += math.log2((trans[a][b] + k) / (sum(trans[a].values()) + k * v))
            count += 1
    return round(2 ** (-logp / count), 2) if count else float("inf")


def write_jsonl(lines: list, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(json.dumps(asdict(line), ensure_ascii=False) + "\n")
