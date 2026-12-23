"""Run-length encoder tuned for speed.

The whole line is treated as one little-endian integer, so byte i of the
integer is letter i of the line.  XORing the integer with itself shifted
by one byte marks every position whose letter differs from the next one:
exactly the last letter of each run.  From those end marks, a short chain
of shifted ANDs counts how many equal letters precede each run end
(capped, with longer runs repaired afterwards), and masked byte strings
are interleaved and stripped of their zero padding to form the answer.
All heavy lifting happens inside C loops (big-int ops, translate, slice
assignment); there is no per-letter or per-run Python loop on the hot path.
"""

from os import listdir, makedirs

# Byte-translation tables.  Only the first few entries are ever reached;
# the rest are padding to the required 256 entries.
_END_MARK = b"\x00" + b"\x01" * 255            # 0 -> 0, nonzero -> 1
_FLIP = bytes([1, 0]) + bytes(254)             # 0 -> 1, 1 -> 0
# Indexed by capped run length (0 = padding, 1..10 exact, 11 = "11 or more").
_ONES = bytes([0, 49, 50, 51, 52, 53, 54, 55, 56, 57, 48, 1]) + bytes(244)
_TENS = bytes([0] * 10 + [49, 0]) + bytes(244)
# Same idea indexed by run length minus one, for the split-based path:
# 0..8 -> ones digit of 1..9, 9 -> "10", 10 or more -> placeholder.
_ONES_M1 = bytes([49, 50, 51, 52, 53, 54, 55, 56, 57, 48]) + b"\x01" * 246
_TENS_M1 = bytes([0] * 9 + [49]) + bytes(246)
_LONG_M1 = bytes(10) + b"\x01" * 246  # 1 exactly where length-1 >= 10


def encode(data):
    """Return the run-length encoding of lowercase-letter bytes `data`."""
    n = len(data)
    if n == 0:
        return b""
    whole = int.from_bytes(data, "little")
    # ends[i] == 1 exactly where a run finishes (letter differs from the
    # following letter, or it is the final letter).
    ends = (whole ^ (whole >> 8)).to_bytes(n, "little").translate(_END_MARK)
    ends_int = int.from_bytes(ends, "little")
    mask = ends_int * 255  # 0xFF at run ends, 0x00 elsewhere
    if n >= 600000 and (ends.find(b"\x00" * 256) < 0 or _few_runs(ends)):
        # On long lines whose runs are all short (or which have only a
        # handful of runs), splitting the end marks and measuring the
        # pieces in C beats the streak chain, whose cost grows with the
        # line length rather than the run count.  A run longer than 255
        # would overflow the one-byte piece lengths, so that case keeps
        # the streak path unless there are too few runs to matter.
        return _encode_by_splitting(data, whole, ends, mask)
    # same_next[i] == 1 where letter i equals letter i+1.
    same_next = int.from_bytes(ends.translate(_FLIP), "little")
    # streak byte i = number of equal letters immediately before i,
    # capped at 10: term s has byte i set iff the s letters before i all
    # match their successors, and each term follows from the previous by
    # one shift and AND.  The chain stops early once no run is longer.
    streak = 0
    term = same_next << 8
    for _ in range(10):
        if not term:
            break
        streak += term
        term &= term << 8
    # Capped run length at run ends, zero elsewhere (11 means "11+").
    lengths = ((streak + ends_int) & mask).to_bytes(n, "little")
    letters = (whole & mask).to_bytes(n, "little")
    # Lay out letter / tens / ones triples positionally, then delete the
    # zero padding (non-end positions and absent tens digits).
    laid_out = bytearray(3 * n)
    laid_out[0::3] = letters
    laid_out[1::3] = lengths.translate(_TENS)
    laid_out[2::3] = lengths.translate(_ONES)
    answer = bytes(laid_out).translate(None, delete=b"\x00")
    if b"\x0b" in lengths:
        answer = _repair_long_runs(answer, data, ends, lengths)
    return answer


def _few_runs(ends):
    """True when the line has fewer than 1000 runs.

    Probing with find stops as soon as the thousandth run end shows up,
    which is far cheaper than counting every end mark.
    """
    pos = -1
    for _ in range(1000):
        pos = ends.find(b"\x01", pos + 1)
        if pos < 0:
            return True
    return False


def _encode_by_splitting(data, whole, ends, mask):
    """Encode via piece lengths between run-end marks.

    Splitting `ends` on its 1 bytes yields one piece per run whose length
    is the run length minus one (the final empty piece is dropped).
    Letters are the masked line with padding deleted.  Runs of 11 or
    more get a placeholder byte, repaired from the piece lengths.
    """
    letters = (whole & mask).to_bytes(len(data), "little")
    letters = letters.translate(None, delete=b"\x00")
    pieces = ends.split(b"\x01")
    del pieces[-1]
    try:
        lengths_m1 = bytes(map(len, pieces))
    except ValueError:
        # A piece longer than 255: only possible with very few runs
        # (see the caller's check), so capping in Python is cheap.
        lengths_m1 = bytes([min(len(piece), 200) for piece in pieces])
    laid_out = bytearray(3 * len(pieces))
    laid_out[0::3] = letters
    laid_out[1::3] = lengths_m1.translate(_TENS_M1)
    laid_out[2::3] = lengths_m1.translate(_ONES_M1)
    answer = bytes(laid_out).translate(None, delete=b"\x00")
    marker = lengths_m1.translate(_LONG_M1)
    if b"\x01" not in marker:
        return answer
    parts = []
    answer_pos = 0
    search_from = 0
    while True:
        run = marker.find(b"\x01", search_from)
        if run < 0:
            break
        placeholder = answer.find(b"\x01", answer_pos)
        parts.append(answer[answer_pos:placeholder - 1])
        parts.append(bytes([letters[run]])
                     + str(len(pieces[run]) + 1).encode())
        answer_pos = placeholder + 1
        search_from = run + 1
    parts.append(answer[answer_pos:])
    return b"".join(parts)


def _repair_long_runs(answer, data, ends, lengths):
    """Replace the placeholder byte of each 11-or-longer run.

    Such runs carry a single \\x01 byte where their count belongs; the
    true length is the distance back to the previous run end.
    """
    parts = []
    answer_pos = 0
    search_from = 0
    while True:
        end = lengths.find(b"\x0b", search_from)
        if end < 0:
            break
        previous_end = ends.rfind(b"\x01", 0, end)
        count = end - previous_end
        placeholder = answer.find(b"\x01", answer_pos)
        parts.append(answer[answer_pos:placeholder - 1])
        parts.append(bytes([data[end]]) + str(count).encode())
        answer_pos = placeholder + 1
        search_from = end + 1
    parts.append(answer[answer_pos:])
    return b"".join(parts)


def main():
    try:
        names = listdir("/input")
        folder = "/input"
    except OSError:
        # Local fallback only; the grader always provides /input.
        names = listdir("input")
        folder = "input"
    name = names[0]
    for candidate in names:
        if candidate.endswith(".in"):
            name = candidate
            break
    with open(folder + "/" + name, "rb") as handle:
        data = handle.read()
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    stem = name[:-3] if name.endswith(".in") else name
    out_folder = "/output" if folder == "/input" else "output"
    try:
        handle = open(out_folder + "/" + stem + ".out", "wb")
    except OSError:
        makedirs(out_folder, exist_ok=True)
        handle = open(out_folder + "/" + stem + ".out", "wb")
    with handle:
        handle.write(encode(data) + b"\n")


if __name__ == "__main__":
    main()
