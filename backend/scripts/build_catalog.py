"""Resolve the slug lists in seed/data against a LeetCode index and write catalog.json.

Usage: python scripts/build_catalog.py path/to/leetcode.json
The index is the public dataset github.com/Zanger67/leetcode-question-data (data/leetcode.json).
Numbers, titles, difficulty and URLs come from the index, never from hand-typed values.
"""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app" / "seed" / "data"
PRIORITY = {"M": "Must Do", "I": "Important", "O": "Optional"}
MINUTES = {"Easy": 20, "Medium": 35, "Hard": 55}


def main(index_path: str) -> None:
    raw = json.loads(Path(index_path).read_text())["data"]["problemsetQuestionList"]["questions"]
    index = {q["titleSlug"]: q for q in raw}
    out, errors, seen = [], [], set()
    for name in ("dsa.txt", "dsa2.txt", "sql.txt"):
        topic = sub = ""
        for line_no, line in enumerate((DATA / name).read_text().splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            if line.startswith("## "):
                sub = line[3:]
                continue
            if line.startswith("# "):
                topic = line[2:]
                continue
            is_sql = name == "sql.txt"
            item = {"track": "sql" if is_sql else "dsa", "topic": topic, "subtopic": sub}
            if line.startswith("@"):
                url, title, diff, pri, pattern, tc, sc, hint = line[1:].split("|")
                item.update(number=None, url=url, title=title, difficulty=diff, source="GeeksforGeeks", premium=False)
                key = url
            else:
                parts = line.split("|")
                if is_sql:
                    slug, pri, pattern, hint = parts
                    tc = sc = ""
                else:
                    slug, pri, pattern, tc, sc, hint = parts
                q = index.get(slug)
                if not q:
                    errors.append(f"{name}:{line_no} unknown slug {slug}")
                    continue
                item.update(
                    number=int(q["frontendQuestionId"]),
                    url=f"https://leetcode.com/problems/{slug}/",
                    title=q["title"].strip(),
                    difficulty=q["difficulty"],
                    source="LeetCode",
                    premium=bool(q["paidOnly"]),
                )
                diff, key = q["difficulty"], slug
            if key in seen:
                errors.append(f"{name}:{line_no} duplicate {key}")
                continue
            seen.add(key)
            item.update(priority=PRIORITY[pri], pattern=pattern, time_complexity=tc, space_complexity=sc,
                        hint=hint, minutes=MINUTES[item["difficulty"]])
            out.append(item)
    if errors:
        sys.exit("\n".join(errors))
    (DATA / "catalog.json").write_text(json.dumps(out, indent=1))
    from collections import Counter
    print(len(out), "items", Counter(i["track"] for i in out), Counter(i["priority"] for i in out),
          Counter(i["difficulty"] for i in out))
    print("premium:", [i["title"] for i in out if i["premium"]])


if __name__ == "__main__":
    main(sys.argv[1])
