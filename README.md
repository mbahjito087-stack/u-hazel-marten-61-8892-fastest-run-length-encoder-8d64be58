# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Encodes one line of lowercase letters by run length — `aaabbc` becomes
`a3b2c1`, `abcd` becomes `a1b1c1d1`, ten `z`s become `z10` — tuned for
the least CPU time in pure Python 3.13, standard library only.

The trick is to never loop over letters or runs in Python. The line is
read as one little-endian big integer; XORing it with itself shifted by
one byte marks exactly where each run ends. From those marks, a short
chain of shifted ANDs counts how many equal letters precede each
position (capped at 4, then extended to 8 and 10 by doubling steps,
with longer runs repaired afterwards). Letters and counts are then
interleaved positionally, and one translation pass turns counts into
digits and deletes the zero padding, so every heavy step runs inside C
loops: big-integer arithmetic, byte translation, and strided slice
assignment. All-length-1 lines and single-run lines are spotted with
cheap C scans and answered directly.

## Run

```sh
python3 main.py
```

Reads the single `/input/<id>.in` file (1–900,000 lowercase letters
plus a line feed) and writes the encoding as one line to
`/output/<id>.out`.

---

Built for [make.fun](https://make.fun) · referral code `2behakk4` · https://make.fun/r/2behakk4
