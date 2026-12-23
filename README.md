# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/mbahjito087-stack/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A run-length encoder for one line of lowercase letters (`aaabbc` becomes
`a3b2c1`), built to be as fast as possible in pure Python 3.13 stdlib.
Instead of looping over letters or runs in Python, it treats the whole
line as one big integer: XOR with a one-byte shift marks every run end,
a short chain of shifted ANDs counts run lengths (capped, with longer
runs repaired), and masked byte strings are interleaved and stripped of
zero padding — all inside C loops. Long lines with only short runs take
a split-and-measure path instead. It reads the single file in `/input`
and writes the encoding to the matching file in `/output`.

## Run

```sh
python3 main.py
```

Reads `/input/<id>.in` (1–900,000 lowercase letters plus a line feed)
and writes the encoding as one line to `/output/<id>.out`.

---

Built for [make.fun](https://make.fun) · referral code `2behakk4` · https://make.fun/r/2behakk4
