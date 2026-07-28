existing = [{'start_sec': 0.0}, {'start_sec': 2.0}, {'start_sec': 4.0}]
parsed = [{'start_sec': 0.0}, {'start_sec': 4.0}]

used = set()
for p in parsed:
    best_i = -1
    min_diff = 1.0
    for i, e in enumerate(existing):
        if i in used: continue
        diff = abs(e['start_sec'] - p['start_sec'])
        if diff < min_diff:
            min_diff = diff
            best_i = i
    if best_i != -1:
        print(f"Match: parsed {p['start_sec']} -> existing {existing[best_i]['start_sec']}")
        used.add(best_i)
    else:
        print(f"No match for parsed {p['start_sec']}")
