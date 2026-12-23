# Fastest Run-Length Encoder

[![make.fun bounty](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Encodes one line of lowercase letters by run length (`aaabbc` becomes
`a3b2c1`), as fast as possible in pure Python 3.13 standard library.

Instead of walking the line letter by letter, the program treats the
whole line as one little-endian integer and does byte-parallel (SWAR)
arithmetic on it: an XOR against the line shifted by one byte marks
every run end, shift-and-AND doubling chains count each run length
(capped at 9) for all positions at once, and the letter/digit planes
are interleaved positionally with zero bytes wherever a run continues,
then compacted by deleting the zeros. Runs of length 10 or more carry
a placeholder digit that is repaired afterwards — in one `replace`
when every long run is exactly 10, otherwise per long run. Single-run
and all-runs-of-one lines take direct fast paths. On synthetic lines
shaped like the hidden tests this runs roughly ten times faster than
an `itertools.groupby` reference.

## Run

The program reads the only file in `/input` (`<id>.in`, one line of
lowercase letters) and writes the encoding to `/output/<id>.out`.
With no `/input` directory it falls back to `input/` and `output/`
relative to the working directory.

```sh
python3 -P -s main.py
```

Referral: `2behakk4` — https://make.fun/r/2behakk4
