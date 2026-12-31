"""Convert research datasets into the application's bundle format (see docs/datasets.md)."""
import csv
import json
import sys
from pathlib import Path


def twibot20(path: Path) -> dict:
    """TwiBot-20 train/dev/test.json. Tweets carry no timestamps in this release."""
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    accounts, posts, interactions = [], [], []
    for r in records:
        aid = str(r["ID"]).strip()
        prof = {k: str(v).strip() for k, v in (r.get("profile") or {}).items()}
        accounts.append({"id": aid, "username": prof.get("screen_name", aid), "created_at": prof.get("created_at"),
                         "followers": prof.get("followers_count"), "following": prof.get("friends_count"),
                         "label": r.get("label")})
        for i, text in enumerate((r.get("tweet") or [])[:200]):
            posts.append({"id": f"{aid}-{i}", "account_id": aid, "text": text, "created_at": None})
        for target in (r.get("neighbor") or {}).get("following", []) or []:
            interactions.append({"source": aid, "target": str(target), "type": "follow"})
    return {"accounts": accounts, "posts": posts, "interactions": interactions}


def cresci2017(root: Path) -> dict:
    """Folder containing <group>.csv/users.csv and tweets.csv. 'genuine' folders are label 0."""
    accounts, posts, interactions = [], [], []
    seen = set()
    for users in sorted(Path(root).rglob("users.csv")):
        label = 0 if "genuine" in users.parent.name else 1
        with users.open(encoding="utf-8", errors="replace", newline="") as fh:
            for u in csv.DictReader(fh):
                if u["id"] in seen:
                    continue
                seen.add(u["id"])
                accounts.append({"id": u["id"], "username": u.get("screen_name"), "created_at": u.get("created_at"),
                                 "followers": u.get("followers_count"), "following": u.get("friends_count"), "label": label})
        tweets = users.parent / "tweets.csv"
        if tweets.exists():
            count = {}
            with tweets.open(encoding="utf-8", errors="replace", newline="") as fh:
                for t in csv.DictReader((line.replace("\0", "") for line in fh)):
                    uid = t.get("user_id")
                    if uid in seen and count.get(uid, 0) < 200:
                        count[uid] = count.get(uid, 0) + 1
                        posts.append({"id": t.get("id"), "account_id": uid, "text": t.get("text", ""), "created_at": t.get("created_at")})
                        if t.get("in_reply_to_user_id") not in (None, "", "0"):
                            interactions.append({"source": uid, "target": t["in_reply_to_user_id"], "type": "reply"})
    return {"accounts": accounts, "posts": posts, "interactions": interactions}


def text_file(path: Path):
    """Returns (texts, labels). UCI SMS format (label<TAB>text) or CSV with text,label columns."""
    path = Path(path)
    with path.open(encoding="utf-8", errors="replace", newline="") as fh:
        if path.suffix.lower() == ".csv":
            rows = [(r["text"], r["label"]) for r in csv.DictReader(fh)]
        else:
            rows = [(line.rstrip("\n").split("\t", 1)[1], line.split("\t", 1)[0]) for line in fh if "\t" in line]
    return [r[0] for r in rows], [r[1] for r in rows]


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("twibot20", "cresci2017"):
        sys.exit("usage: python -m training.adapters twibot20|cresci2017 INPUT OUTPUT.json")
    bundle = {"twibot20": twibot20, "cresci2017": cresci2017}[sys.argv[1]](Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(bundle), encoding="utf-8")
    print(f"{len(bundle['accounts'])} accounts, {len(bundle['posts'])} posts")
