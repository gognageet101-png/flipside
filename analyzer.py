"""FlipsideAnalyzer: compares overall results with subgroup results (pure Python)."""
import math
from collections import Counter, defaultdict

WORDS = {"yes": 1, "true": 1, "success": 1, "survived": 1, "accepted": 1, "admitted": 1, "alive": 1, "pass": 1, "passed": 1,
         "no": 0, "false": 0, "fail": 0, "failure": 0, "rejected": 0, "dead": 0, "died": 0, "failed": 0}


def _num(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return WORDS.get(str(text).strip().lower())


def _stats(vals):
    n = len(vals)
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / (n - 1) if n > 1 else 0.0
    return mean, n, var


def _sign(x):
    return int(x > 0) - int(x < 0)


class FlipsideAnalyzer:
    def __init__(self, rows, outcome, treatment, group):
        if not rows:
            raise ValueError("The file has no data rows.")
        for c in (outcome, treatment, group):
            if c not in rows[0]:
                raise ValueError(f"Column '{c}' not found in your file.")
        if len({outcome, treatment, group}) < 3:
            raise ValueError("Pick three different columns.")
        recs = []
        for r in rows:
            y, t, g = _num(r.get(outcome)), (r.get(treatment) or "").strip(), (r.get(group) or "").strip()
            if y is not None and t and g:
                recs.append([y, t, g])
        if not recs:
            raise ValueError("No usable rows. Is the outcome column a number or yes/no?")
        gv = [_num(r[2]) for r in recs]
        if all(v is not None for v in gv) and len(set(gv)) > 8:
            s = sorted(gv)
            q1, q2 = s[len(s) // 3], s[2 * len(s) // 3]
            for r, v in zip(recs, gv):
                r[2] = f"low (<= {q1:g})" if v <= q1 else f"mid (<= {q2:g})" if v <= q2 else f"high (> {q2:g})"
        if len({r[1] for r in recs}) < 2:
            raise ValueError("The compare column needs at least 2 different values.")
        self.recs, self.names = recs, (outcome, treatment, group)
        self.is_rate = {r[0] for r in recs} <= {0.0, 1.0}

    def _fmt(self, v):
        return f"{v * 100:.1f}%" if self.is_rate else f"{v:.2f}"

    def run(self):
        a, b = sorted(t for t, _ in Counter(r[1] for r in self.recs).most_common(2))
        recs = [r for r in self.recs if r[1] in (a, b)]
        by_t, cells = defaultdict(list), defaultdict(list)
        for y, t, g in recs:
            by_t[t].append(y)
            cells[(g, t)].append(y)
        (ma, na, va), (mb, nb, vb) = _stats(by_t[a]), _stats(by_t[b])
        ov = ma - mb
        se_ov = math.sqrt(va / na + vb / nb)
        groups = []
        for g in sorted({k[0] for k in cells}):
            if (g, a) in cells and (g, b) in cells:
                (xa, ca, sa), (xb, cb, sb) = _stats(cells[(g, a)]), _stats(cells[(g, b)])
                groups.append({"name": g, "a": xa, "b": xb, "na": ca, "nb": cb, "diff": xa - xb, "_v": sa / ca + sb / cb})
        if not groups:
            raise ValueError("No group contains both options, so nothing can be compared.")
        total = sum(g["na"] + g["nb"] for g in groups)
        for g in groups:
            g["w"] = (g["na"] + g["nb"]) / total
        adj = sum(g["w"] * g["diff"] for g in groups)
        se_adj = math.sqrt(sum(g["w"] ** 2 * g["_v"] for g in groups))
        flips = [g for g in groups if _sign(g["diff"]) == -_sign(ov) and g["diff"] != 0]
        reversal = _sign(ov) != 0 and _sign(adj) == -_sign(ov) and len(flips) * 2 >= len(groups)
        reliable = bool(se_ov and se_adj and abs(ov / se_ov) >= 2 and abs(adj / se_adj) >= 2)
        mix = {g["name"]: {"a": g["na"] / na, "b": g["nb"] / nb} for g in groups}
        return {"a": a, "b": b, "pct": self.is_rate, "reversal": reversal, "reliable": reliable,
                "overall": {"a": ma, "b": mb, "na": na, "nb": nb}, "adjusted_diff": adj, "adjusted": {"a": sum(g["w"] * g["a"] for g in groups), "b": sum(g["w"] * g["b"] for g in groups)},
                "groups": [{k: v for k, v in g.items() if k != "_v"} for g in groups], "mix": mix,
                "explanation": self._explain(a, b, ma, mb, mix, ov, adj, reversal, reliable)}

    def _explain(self, a, b, ma, mb, mix, ov, adj, reversal, reliable):
        out = f"Overall, {a if ov > 0 else b} looks better ({self._fmt(ma)} for {a} vs {self._fmt(mb)} for {b}). "
        if not reversal:
            return out + "Comparing like with like (inside each group) points the same way, so no Simpson's paradox here."
        g = max(mix, key=lambda k: abs(mix[k]["a"] - mix[k]["b"]))
        ys = [r[0] for r in self.recs if r[2] == g]
        winner_o, winner_g = (a if ov > 0 else b), (a if adj > 0 else b)
        out += f"But once the data is split by {self.names[2]}, {winner_g} comes out ahead in most groups. "
        out += f"The cause is the mix: {mix[g]['a']:.0%} of {a}'s cases are in '{g}' versus {mix[g]['b']:.0%} for {b}, and '{g}' averages {self._fmt(sum(ys) / len(ys))} for everyone. "
        out += f"So {winner_o}'s overall edge comes from the mix, not from doing better."
        return out + (" Caution: the gap is small compared with the noise, so this may be chance." if not reliable else "")


def _is_float(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def scan(rows, outcome, treatment):
    """Try every other column as the split and rank by how much it changes the story."""
    if not rows or outcome not in rows[0] or treatment not in rows[0]:
        raise ValueError("Pick the outcome and compare columns first.")
    found = []
    for col in rows[0]:
        if col in (outcome, treatment):
            continue
        vals = {r.get(col) for r in rows if r.get(col) not in (None, "")}
        numeric = all(_is_float(v) for v in vals)
        if len(vals) < 2 or (not numeric and len(vals) > 20) or len(vals) > 0.9 * len(rows):
            continue
        try:
            r = FlipsideAnalyzer(rows, outcome, treatment, col).run()
        except ValueError:
            continue
        shift = abs(r["adjusted_diff"] - (r["overall"]["a"] - r["overall"]["b"]))
        found.append({"column": col, "reversal": r["reversal"], "shift": shift})
    return sorted(found, key=lambda f: (not f["reversal"], -f["shift"]))