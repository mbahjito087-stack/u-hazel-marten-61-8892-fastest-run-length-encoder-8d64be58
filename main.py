import os


def encode(s):
    n = len(s)
    if n == 0:
        return b""
    if n == 1 or (s[1] == s[0] and s == s[:1] * n):
        return s[:1] + str(n).encode()
    x = int.from_bytes(s, "little")
    one = int.from_bytes(b"\x01" * n, "little")
    m31 = one * 31
    # Byte i of d is s[i] ^ s[i+1] (last byte: s[-1] & 31, still nonzero),
    # so it is zero exactly where a run continues. Adding 31 per byte sets
    # bit 5 exactly on the nonzero bytes; shifting it down to bit 0 and
    # masking gives a 0/1 plane marking every run end.
    d = (x ^ (x >> 8)) & m31
    end = ((d + m31) >> 5) & one
    # c has byte 1 where a letter continues the previous one, so the run
    # length ending at a byte is 1 plus the consecutive c bytes ending
    # there. a_k marks bytes with at least k consecutive c bytes ending
    # there; s_k holds that count capped at k. Doubling: s_2k extends
    # s_k by the s_k value k bytes earlier, gated on a_k.
    c = (one - end) << 8
    if not c:
        out = bytearray(2 * n)
        out[0::2] = s
        out[1::2] = b"1" * n
        return bytes(out)
    a2 = c & (c << 8)
    s2 = c + a2
    longs = 0
    if not a2:
        total = one + s2
    else:
        s4 = s2 + ((s2 << 16) & (a2 * 255))
        a4 = a2 & (a2 << 16)
        if not a4:
            total = one + s4
        else:
            s8 = s4 + ((s4 << 32) & (a4 * 255))
            a8 = a4 & (a4 << 32)
            total = one + s8
            if a8:
                # Byte 1 at run ends whose run has length at least 10.
                longs = a8 & (c << 64) & end
    # total is the run length capped at 9, per byte. Adding the longs
    # plane turns the capped digit of a long run into ":" (one past
    # "9"), a placeholder no genuine digit uses, repaired below.
    mask = end * 255
    letters = (x & mask).to_bytes(n, "little")
    digits = ((total + one * 48 + longs) & mask).to_bytes(n, "little")
    out = bytearray(2 * n)
    out[0::2] = letters
    out[1::2] = digits
    base = bytes(out).translate(None, delete=b"\x00")
    if not longs:
        return base
    if not (longs & (c << 72)):
        # No run reaches length 11, so every placeholder is a run of
        # exactly 10 and one replace repairs them all, however many.
        return base.replace(b":", b"10")
    # Repair runs of length >= 10, whose digit above is the placeholder.
    end_b = end.to_bytes(n, "little")
    long_b = longs.to_bytes(n, "little")
    parts = []
    prev_cut = 0
    prev_pos = 0
    cum_runs = 0
    pos = long_b.find(1)
    while pos != -1:
        cum_runs += end_b.count(1, prev_pos, pos + 1)
        prev_pos = pos + 1
        digit_off = 2 * cum_runs - 1
        ch = s[pos:pos + 1]
        width = 64
        while True:
            start = pos + 1 - width
            if start < 0:
                start = 0
            window = s[start:pos + 1]
            stripped = window.rstrip(ch)
            if stripped or start == 0:
                run_len = len(window) - len(stripped)
                break
            width *= 16
        parts.append(base[prev_cut:digit_off])
        parts.append(str(run_len).encode())
        prev_cut = digit_off + 1
        pos = long_b.find(1, pos + 1)
    parts.append(base[prev_cut:])
    return b"".join(parts)


def main():
    in_dir = "/input"
    out_dir = "/output"
    try:
        names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if not names:
        in_dir = "input"
        out_dir = "output"
        try:
            names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
        except OSError:
            names = []
    if not names:
        return
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    answer = encode(data.rstrip(b"\r\n"))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
        fh.write(answer + b"\n")


if __name__ == "__main__":
    main()
