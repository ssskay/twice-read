"""Compares two typings of the same page and finds every place where they differ.

Spaces and quotation marks are tidied first. Blank lines count as spaces. A line break is a difference."""
import difflib
import re

QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "‚": "'"})
TOKEN = re.compile(r"\n|[^\W_]+(?:['-][^\W_]+)*|\S")


def tidy(text):
    text = text.translate(QUOTES).replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t\u00a0\u2009\u200a\u202f]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def tokens(text):
    """Words, single marks and line breaks, with their places: [(token, start, end)]."""
    return [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(text)]


def differences(a, b):
    """Every place where a and b differ, in page order. Each has the exact characters from both."""
    a, b = tidy(a), tidy(b)
    if a == b:
        return []
    ta, tb = tokens(a), tokens(b)
    start_of = lambda toks, i, text: toks[i][1] if i < len(toks) else len(text)
    spots = []
    matcher = difflib.SequenceMatcher(None, [t[0] for t in ta], [t[0] for t in tb], autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            # the words agree, but the space between two of them may not
            for k in range(1, i2 - i1):
                span_a = [ta[i1 + k - 1][2], ta[i1 + k][1]]
                span_b = [tb[j1 + k - 1][2], tb[j1 + k][1]]
                if a[slice(*span_a)] != b[slice(*span_b)]:
                    spots.append({"a_span": span_a, "b_span": span_b})
            continue
        # from the end of the last shared word to the start of the next one
        spots.append(
            {
                "a_span": [ta[i1 - 1][2] if i1 else 0, start_of(ta, i2, a)],
                "b_span": [tb[j1 - 1][2] if j1 else 0, start_of(tb, j2, b)],
            }
        )
    for n, spot in enumerate(spots, 1):
        _fill(spot, n, a, b)
    if rebuild(a, spots, ["B"] * len(spots)) != b:
        spots = [_one_big_spot(a, b)]
    return spots


def _fill(spot, n, a, b):
    start, end = spot["a_span"]
    spot.update(n=n, a=a[start:end], b=b[slice(*spot["b_span"])], before=a[max(0, start - 40):start], after=a[end:end + 40])


def _one_big_spot(a, b):
    """Used when the small spots do not add up to b: one spot from the first difference to the last."""
    most, head, tail = min(len(a), len(b)), 0, 0
    while head < most and a[head] == b[head]:
        head += 1
    while tail < most - head and a[-1 - tail] == b[-1 - tail]:
        tail += 1
    spot = {"a_span": [head, len(a) - tail], "b_span": [head, len(b) - tail]}
    _fill(spot, 1, a, b)
    return spot


def rebuild(a, spots, picks):
    """The text of the page once every spot has an answer. A pick is "A", "B" or ("text", words)."""
    a, out, at = tidy(a), [], 0
    for spot, pick in zip(spots, picks):
        start, end = spot["a_span"]
        out += [a[at:start], spot["a"] if pick == "A" else spot["b"] if pick == "B" else pick[1]]
        at = end
    return "".join(out) + a[at:]


def with_blank_lines(text, first_reading):
    """Puts the first reading's blank lines back, line by line. rebuild() leaves them out."""
    gaps, blank = [], False
    for line in first_reading.strip().split("\n"):
        if line.strip():
            gaps.append(blank)
            blank = False
        else:
            blank = True
    out = ""
    for i, line in enumerate(text.split("\n")):
        out += ("" if i == 0 else "\n\n" if i < len(gaps) and gaps[i] else "\n") + line
    return out
