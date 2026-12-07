"""Built-in datasets that show Simpson's paradox."""
EXAMPLES = {
    "kidney": {
        "title": "Kidney stone treatments",
        "story": "Real data (Charig et al., 1986). Treatment B looks better overall, but treatment A wins for small AND large stones.",
        "cols": ("treatment", "stone_size", "success"),
        "rows": [("A_open_surgery", "small", 81, 87), ("A_open_surgery", "large", 192, 263),
                 ("B_percutaneous", "small", 234, 270), ("B_percutaneous", "large", 55, 80)],
    },
    "abtest": {
        "title": "A/B test (made-up numbers)",
        "story": "",
        "cols": ("variant", "user_type", "converted"),
        "rows": [("Variant_A", "new", 160, 800), ("Variant_A", "returning", 120, 200),
                 ("Variant_B", "new", 36, 200), ("Variant_B", "returning", 456, 800)],
    },
    "hospital": {
        "title": "Two hospitals (made-up numbers)",
        "story": "Illustrative data. Hospital B has the better survival rate overall, yet Hospital A does better for mild AND severe patients.",
        "cols": ("hospital", "severity", "survived"),
        "rows": [("Hospital_A", "mild", 49, 50), ("Hospital_A", "severe", 760, 950),
                 ("Hospital_B", "mild", 864, 900), ("Hospital_B", "severe", 70, 100)],
    },
}


def get_example(name):
    ex = EXAMPLES.get(name)
    if not ex:
        raise ValueError("Unknown example.")
    lines = [",".join(ex["cols"])]
    for t, g, ok, n in ex["rows"]:
        lines += [f"{t},{g},1"] * ok + [f"{t},{g},0"] * (n - ok)
    return {"title": ex["title"], "story": ex["story"], "csv": "\n".join(lines) + "\n",
            "treatment": ex["cols"][0], "group": ex["cols"][1], "outcome": ex["cols"][2]}