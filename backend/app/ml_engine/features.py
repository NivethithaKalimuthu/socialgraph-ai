"""Per-account behavioural features. Unknown values stay NaN and are imputed inside the model pipeline."""
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

import numpy as np
import pandas as pd

URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.I)

FEATURES = [
    "account_age_days", "followers", "following", "follower_following_ratio", "posts_per_day",
    "avg_message_length", "duplicate_content_ratio", "url_ratio", "active_hour_entropy",
    "night_post_ratio", "max_posts_per_hour", "median_gap_minutes", "interactions_per_post",
    "reply_ratio", "reciprocity",
]


def parse_time(value) -> datetime | None:
    if value in (None, "") or (isinstance(value, float) and math.isnan(value)):
        return None
    try:
        t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        try:  # classic Twitter format used by TwiBot-20 and Cresci-2017
            t = datetime.strptime(str(value).strip(), "%a %b %d %H:%M:%S %z %Y")
        except ValueError:
            return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def normalise_text(text: str) -> str:
    text = URL_RE.sub(" URL ", text.lower())
    return " ".join(re.sub(r"[^\w\s]|\d", " ", text).split())


def _num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return np.nan


def extract_features(data: dict) -> pd.DataFrame:
    posts, out, incoming = defaultdict(list), defaultdict(list), defaultdict(set)
    for p in data.get("posts", []):
        posts[p["account_id"]].append(p)
    for i in data.get("interactions", []):
        out[i["source"]].append(i)
        incoming[i["target"]].add(i["source"])
    stamps = [t for p in data.get("posts", []) if (t := parse_time(p.get("created_at")))]
    now = max(stamps) if stamps else datetime.now(timezone.utc)

    rows = {}
    for a in data["accounts"]:
        aid = a["id"]
        f = dict.fromkeys(FEATURES, np.nan)
        created = parse_time(a.get("created_at"))
        if created:
            f["account_age_days"] = max((now - created).total_seconds() / 86400, 0)
        f["followers"], f["following"] = _num(a.get("followers")), _num(a.get("following"))
        f["follower_following_ratio"] = f["followers"] / (f["following"] + 1)
        mine = posts.get(aid, [])
        if mine:
            texts = [str(p.get("text", "")) for p in mine]
            f["avg_message_length"] = float(np.mean([len(t) for t in texts]))
            counts = Counter(normalise_text(t) for t in texts)
            f["duplicate_content_ratio"] = 1 - len(counts) / len(texts)
            f["url_ratio"] = sum(bool(URL_RE.search(t)) for t in texts) / len(texts)
            times = sorted(t for p in mine if (t := parse_time(p.get("created_at"))))
            if times:
                span = max((times[-1] - times[0]).total_seconds() / 86400, 1)
                f["posts_per_day"] = len(times) / span
                hours = np.bincount([t.hour for t in times], minlength=24) / len(times)
                nz = hours[hours > 0]
                f["active_hour_entropy"] = float(-(nz * np.log2(nz)).sum())
                f["night_post_ratio"] = float(hours[0:6].sum())
                f["max_posts_per_hour"] = max(Counter(t.strftime("%Y%m%d%H") for t in times).values())
                if len(times) > 1:
                    gaps = [(b - c).total_seconds() / 60 for c, b in zip(times, times[1:])]
                    f["median_gap_minutes"] = float(np.median(gaps))
        acts = out.get(aid, [])
        if acts:
            f["interactions_per_post"] = len(acts) / max(len(mine), 1)
            f["reply_ratio"] = sum(i.get("type") == "reply" for i in acts) / len(acts)
            targets = {i["target"] for i in acts}
            f["reciprocity"] = len(targets & incoming.get(aid, set())) / len(targets)
        rows[aid] = f
    return pd.DataFrame.from_dict(rows, orient="index", columns=FEATURES).astype(float)
