"""Build todos.json from the dashboard's task list, then the wallpapers are
rendered by generator.py.

Usage:  python3 sync.py tasks.json [settings.json]
  tasks.json    - db_list/db_query export of the dashboard's `tasks` collection:
                  a JSON array of {"id":..., "data": {...}} (or of plain data dicts)
  settings.json - optional {"bills": "..."} from the `board/settings` document

Task fields: text, day ("EVERYDAY" or "MONDAY".."SUNDAY"), until ("YYYY-MM-DD" or ""),
done (bool), order (number). Done tasks and tasks past their `until` date (Asia/Manila)
are left off the images. At most MAX_ROWS rows fit on one image.
"""
import json, sys, datetime

MAX_ROWS = 10
DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]

def load_tasks(path):
    raw = json.load(open(path))
    if isinstance(raw, dict):
        raw = raw.get("documents") or raw.get("docs") or list(raw.values())
    out = []
    for r in raw:
        d = r.get("data", r) if isinstance(r, dict) else None
        if d and d.get("text"):
            out.append(d)
    return out

def main():
    tasks = load_tasks(sys.argv[1])
    settings = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()

    def live(t):
        if t.get("done"):
            return False
        u = (t.get("until") or "").strip()
        return not u or u >= today

    def ordered(day):
        sel = [t for t in tasks if (t.get("day") or "").upper() == day and live(t)]
        return [t["text"].strip() for t in sorted(sel, key=lambda t: (t.get("order", 0), t["text"]))]

    board = json.load(open("todos.json"))
    board["everyday"] = ordered("EVERYDAY")
    if settings.get("bills"):
        board["bills"] = settings["bills"]
    report = {}
    for day in board["days"]:
        room = max(0, MAX_ROWS - len(board["everyday"]))
        items = ordered(day["day"])
        day["focus"] = items[:room]
        report[day["day"]] = (len(items) + len(board["everyday"]), len(items) - len(day["focus"]))
    json.dump(board, open("todos.json", "w"), indent=2, ensure_ascii=False)
    for d, (n, cut) in report.items():
        print(f"{d}: {n} rows" + (f"  ({cut} left off - too many)" if cut else ""))

if __name__ == "__main__":
    main()
