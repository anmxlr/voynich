# findings — round 1 (2026-12-26)

all numbers from `results/first_tests.json`, reproducible with
`python3 src/run_first_tests.py`. paragraph text only, strict words
(uncertain `?` readings dropped), unless stated.

## what stands

1. **transcription uncertainty is the floor.** zl3b vs it2a agree exactly
   on 47.4% of 5,205 common loci. any statistic that flips sign between
   transcriptions is not a finding.
2. **labels are not sentences.** unique-word share 0.73 in labels vs 0.22
   in paragraphs, all three transcriptions. consistent with names/sigla.
3. **word-length rhythm inside lines.** adjacent length correlation
   r=0.108-0.118 inside lines vs r=0.030-0.081 across breaks.
4. **position locking.** `q` initial 98.9%, `y` final 86.1% (zl3b).
5. **word order carries signal.** held-out word-bigram perplexity 2,844 in
   real order vs 3,555 with test lines shuffled. whatever this is, word
   sequence is not random — syntax-like or generator-like, still open.
6. **too regular to be plain language, too structured for naive gibberish.**
   char conditional entropy 2.12 bits; hapax share 70.6%; zipf -0.89.
   copy-modify gibberish overshoots types by 52% and entropy by 0.65 bits.
   char-markov order-2 is closer on entropy, still off on types/hapax/zipf.

## what this does not show

- no reading, no language identification, no proof of meaning or meaninglessness.
- generator parameters were hand-set, not fitted. round 2 fits them and
  scores distance across all metrics jointly, on held-out folios.
- controls so far are internal. round 2 adds latin/italian/german corpora
  and period ciphers of them, same pipeline, same metrics.

## next

1. fit generator families properly, joint metric distance, held-out folios.
2. natural-language + cipher controls through the identical pipeline.
3. falsification harness v0: given a claimed mapping/rules, score it on
   folios the claim never saw. publish the test before scoring anyone.
4. glyph reader from yale scans to shrink the transcription floor.
