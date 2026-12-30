"""The numbers behind D-69 (one finder for riders and teams, not two). It is an analysis tool, not part of the build.

Question: would two search boxes, one for riders and one for teams, save typing or avoid mixed lists?
The page has one box with a native list of the 31 team projects (listed first) and then the 681 riders in order of experience (`FD` in
dashboard/index.html). A name matches when the typed text occurs in it, accents and capitals ignored, in the name a rider is known by or in his
registered name, as in `fhit()` of the page.

Measures
  1. mixed lists: of all strings of k letters that occur in a team name, the share that also occurs in a rider's name (and the reverse);
  2. typing cost of the shared list: for each team and each rider, the number of letters of the name that must be typed (a) until only one entry
     matches and (b) until the entry is among the first five options (what a person who picks from the list needs), in a list of its own kind and
     in the shared list. The teams come first in the shared list, so a typed text never pushes a team below a rider; it can push a rider down
     by the number of teams that match. The difference between the two lists is what a split would save.

Run:  python tools/finder_stats.py        (reads dashboard/data.js; no network)"""
import json, re, statistics as st, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load():
    t = (ROOT / "dashboard/data.js").read_text(encoding="utf-8").strip()
    return json.loads(t[len("window.TDF="):].rstrip(";"))


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).lower()


def entries(D):
    """(teams, riders), each a list of entries in the order of the page's list; an entry is its folded names, the main name first."""
    used = {D["TP"][r[1]] for y in D["y"] for r in D["E"][str(y)]["gc"]}
    names = {}
    for t, n in enumerate(D["TN"]): names.setdefault(D["TP"][t], set()).add(n)
    teams = [[fold(D["K"][i])] + [fold(n) for n in sorted(names[i]) if n != D["K"][i]] for i in sorted(used)]
    order = sorted(D["M"], key=lambda m: (-m[4], -m[1], D["R"][m[0]]))
    riders = [[fold(D["R"][m[0]])] + ([fold(D["AL"][str(m[0])])] if str(m[0]) in D["AL"] else []) for m in order]
    return teams, riders


def matches(e, q): return any(q in n for n in e)


def substrings(es, k):
    out = set()
    for e in es:
        for n in e:
            for i in range(len(n) - k + 1):
                q = n[i:i + k]
                if re.fullmatch(r"[a-z0-9]+", q): out.add(q)
    return out


def letters(idx, own, other, own_first):
    """Letters of the main name of own[idx] to type until (one) only it matches and (five) it is among the first five options,
    in the list of its own kind (_own) and in the shared list (_all)."""
    name = own[idx][0]; r = {}
    for k in range(1, len(name) + 1):
        q = name[:k].strip()
        if not q or not matches(own[idx], q): continue
        mo = [matches(e, q) for e in own]; mx = sum(matches(e, q) for e in other); pos = sum(mo[:idx + 1])
        for key, ok_ in (("one_own", sum(mo) == 1), ("one_all", sum(mo) + mx == 1), ("five_own", pos <= 5), ("five_all", pos + (0 if own_first else mx) <= 5)):
            if key not in r and ok_: r[key] = k
        if len(r) == 4: break
    return r


def extra(rs, a, b):
    """(entries that need more letters in the shared list, letters in all, entries that never reach the target in one of the lists)."""
    both = [r for r in rs if a in r and b in r]
    return (sum(1 for r in both if r[b] > r[a]), sum(r[b] - r[a] for r in both if r[b] > r[a]), len(rs) - len(both))


def stats():
    D = load(); teams, riders = entries(D); res = {"teams": len(teams), "riders": len(riders), "mixed": {}}
    for k in (3, 4, 5):
        s_t, s_r = substrings(teams, k), substrings(riders, k)
        res["mixed"][k] = (len(s_t), sum(any(matches(e, q) for e in riders) for q in s_t), len(s_r), sum(any(matches(e, q) for e in teams) for q in s_r))
    tl = [letters(i, teams, riders, True) for i in range(len(teams))]; rl = [letters(i, riders, teams, False) for i in range(len(riders))]
    for kind, rs in (("teams", tl), ("riders", rl)):
        res[kind + "_one"] = extra(rs, "one_own", "one_all"); res[kind + "_five"] = extra(rs, "five_own", "five_all")
    both = [r for r in tl if "one_own" in r and "one_all" in r]
    res["median_one"] = (len(both), st.median(r["one_own"] for r in both), st.median(r["one_all"] for r in both))
    return res


if __name__ == "__main__":
    r = stats(); print(f"{r['teams']} team projects, {r['riders']} riders")
    for k, (nt, mt, nr, mr) in r["mixed"].items():
        print(f"{k} letters: {nt} strings occur in a team name, {mt} ({100 * mt / nt:.1f} %) also in a rider's; {nr} occur in a rider's name, {mr} ({100 * mr / nr:.1f} %) also in a team's")
    for kind in ("teams", "riders"):
        for key, what in (("one", "until one entry matches"), ("five", "until it is among the first five options")):
            n, e, u = r[f"{kind}_{key}"]
            print(f"{kind}, {what}: {n} of {r[kind]} need more letters in the shared list, {e} letters in all ({u} never get there in one of the lists)")
    print(f"median letters to a single team ({r['median_one'][0]} teams that reach one in both lists): teams only {r['median_one'][1]}, shared list {r['median_one'][2]}")
