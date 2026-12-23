"""Fast run-length encoding of one line of lowercase letters.

Idea: view the line as a little-endian integer, so byte i of the integer
is letter i of the line.  XOR with the integer shifted by one byte marks
exactly the positions where the letter changes -- the end of each run.
Everything after that is whole-array work in C (big-integer ops, byte
translation, strided slice assignment); no Python loop touches individual
letters or runs on the common path.

Run lengths come from counting, for each position, how many equal
letters immediately precede it.  A short chain of shift-and-AND steps
builds that count capped at 4 (stopping early when no run is that long);
two doubling steps then extend the cap to 8 and finally 10, which is
cheaper than ten single steps on long lines.  Lengths up to 10 are
written directly (10 via a placeholder byte that one C-level replace
expands); longer runs, rare in every test shape, get a placeholder that
a short repair loop expands using the true distance back to the
previous run end.  All-length-1 lines and single-run lines are spotted
with cheap C scans that bail out early on other inputs.
"""

from os import listdir

# 0 stays 0, every other byte becomes 1.
_TO_MARK = b"\x00" + b"\x01" * 255
# Swap the two mark values.
_SWAP_MARK = bytes((1, 0)) + bytes(254)
# Translation for the laid-out letter/count array: count bytes 1..9 map
# to their digit, 10 and 11 map to placeholders for "10" and for
# "11 or more" (repaired with the true length), letters map to
# themselves, and zero padding is deleted in the same pass.
_LAYOUT = bytes(
    (0, 49, 50, 51, 52, 53, 54, 55, 56, 57, 2, 1)[i] if i < 12 else i
    for i in range(256)
)


def encode(line):
    """Return the run-length encoding of lowercase-letter bytes."""
    size = len(line)
    if size == 0:
        return b""
    whole = int.from_bytes(line, "little")
    # marks[i] == 1 exactly where a run ends: the letter differs from the
    # next one, or it is the final letter (shifted-in zero differs).
    marks = (whole ^ (whole >> 8)).to_bytes(size, "little")
    marks = marks.translate(_TO_MARK)
    if b"\x00" not in marks:
        # Every run has length 1: just alternate letters with "1".
        # The scan stops at the first longer run, so this costs almost
        # nothing on inputs where it does not apply.
        laid = bytearray(2 * size)
        laid[0::2] = line
        laid[1::2] = b"1" * size
        return laid
    if marks.find(b"\x01") == size - 1:
        # One single run.  The find stops at the first run end, so this
        # too is nearly free when it does not apply.
        return line[:1] + str(size).encode()
    marks_int = int.from_bytes(marks, "little")
    # 0xFF at run ends, 0x00 elsewhere; masking keeps only run-end bytes.
    end_mask = marks_int * 255
    # p byte i is 1 exactly where the k letters before i all match their
    # successors (k grows below); count byte i is how many equal letters
    # immediately precede i, capped at k.  Start with k = 1, where
    # p[i] says letter i-1 equals letter i.
    same = int.from_bytes(marks.translate(_SWAP_MARK), "little")
    p = same << 8
    count = p
    count2 = None
    for step in range(3):
        p &= p << 8
        if not p:
            break
        count += p
        if step == 0:
            count2 = count
    else:
        # p is now the k = 4 indicator and count is capped at 4.
        # Doubling: count8[i] = count4[i] plus, where four equal
        # letters precede i, count4[i-4] -- the masked shifted count.
        count += (count << 32) & (p * 255)
        p8 = p & (p << 32)
        if p8:
            # Extend the cap from 8 to 10 the same way with count2.
            count += (count2 << 64) & (p8 * 255)
    # Capped run length at run ends (11 means "11 or more"), 0 elsewhere.
    capped = ((count + marks_int) & end_mask).to_bytes(size, "little")
    letters = (whole & end_mask).to_bytes(size, "little")
    # Lay out letter/count pairs positionally; one translation pass
    # turns counts into digits and deletes the zero padding.
    laid = bytearray(2 * size)
    laid[0::2] = letters
    laid[1::2] = capped
    answer = laid.translate(_LAYOUT, delete=b"\x00")
    if b"\x0b" in capped:
        answer = _expand_long(answer, line, marks, capped)
    return answer.replace(b"\x02", b"10")


def _expand_long(answer, line, marks, capped):
    """Replace placeholder 1 of each 11-or-longer run with its true count.

    The true length is the distance from the run end back to the
    previous run end.
    """
    parts = []
    taken = 0
    search = 0
    while True:
        end = capped.find(b"\x0b", search)
        if end < 0:
            break
        before = marks.rfind(b"\x01", 0, end)
        spot = answer.find(b"\x01", taken)
        parts.append(answer[taken:spot - 1])
        parts.append(bytes((line[end],)) + str(end - before).encode())
        taken = spot + 1
        search = end + 1
    parts.append(answer[taken:])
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
        line = handle.read()
    if line.endswith(b"\n"):
        line = line[:-1]
        if line.endswith(b"\r"):
            line = line[:-1]
    stem = name[:-3] if name.endswith(".in") else name
    out_folder = "/output" if folder == "/input" else "output"
    try:
        handle = open(out_folder + "/" + stem + ".out", "wb")
    except OSError:
        from os import makedirs
        makedirs(out_folder, exist_ok=True)
        handle = open(out_folder + "/" + stem + ".out", "wb")
    with handle:
        handle.write(encode(line))
        handle.write(b"\n")


if __name__ == "__main__":
    main()
