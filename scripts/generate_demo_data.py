"""Seeded SYNTHETIC data. Nothing here describes real people, accounts or organisations."""
import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2026, 1, 1, tzinfo=timezone.utc)

TEMPLATES = {
    "legitimate": [
        "Just finished {hobby} with friends, such a good {time}", "Does anyone have tips for learning {topic}?",
        "The {food} at the new place near me was great", "Working on my {topic} project this {time}",
        "Happy birthday {name}, hope you have a lovely {time}", "Traffic was terrible this {time}, stayed home instead",
        "Reading a book about {topic} and really enjoying it", "Can we move our call to tomorrow {time}?",
        "My {pet} will not stop sleeping on my keyboard", "Great match yesterday, what a finish",
        "I tried cooking {food} and it actually worked", "Looking forward to the weekend {hobby} trip"],
    "scam": [
        "Congratulations you won {money} claim your prize now {url}", "Send {money} crypto and get double back today",
        "Earn {money} daily from home with no experience, message me", "Guaranteed returns invest {money} now limited slots",
        "You are the lucky winner, pay a small fee to release {money}", "Free giveaway of {money} just share your wallet {url}",
        "Urgent I am stuck abroad please transfer {money} today", "Double your savings in one week with our trading bot {url}"],
    "phishing": [
        "Your account is suspended verify your password here {url}", "Unusual login detected confirm your identity {url}",
        "Your parcel is on hold update payment details {url}", "Security alert reset your password immediately {url}",
        "Your bank KYC expires today update now {url}", "Click to verify your email or lose access {url}",
        "Invoice overdue sign in to review the charge {url}", "Your OTP is required to unlock the account {url}"],
    "promotional": [
        "Flash sale {money} off everything this {time} only {url}", "Follow and retweet to get early access {url}",
        "Buy one get one free on all {food} orders {url}", "New drop is live shop the collection {url}",
        "Limited offer subscribe today and save big {url}", "Best deals of the season are here {url}",
        "Use code SAVE for a discount on {topic} courses", "Boost your followers fast with our package {url}"],
    "impersonation": [
        "This is the official support team, DM us your password to fix it", "I am your manager, buy gift cards and send me the codes",
        "Official {brand} helpdesk here, share the code we sent you", "Hi mum this is my new number please send {money}",
        "We are the verification department, reply with your login", "This is the CEO, I need an urgent wire transfer of {money}",
        "Customer care of {brand} speaking, install this app so we can assist", "Tax office agent here, pay {money} now to avoid arrest"],
}
SLOTS = {"hobby": ["cycling", "painting", "gaming", "hiking"], "time": ["morning", "evening", "afternoon", "week"],
         "topic": ["python", "gardening", "history", "design", "music"], "food": ["pizza", "biryani", "ramen", "dosa"],
         "name": ["Asha", "Ben", "Chen", "Dev", "Eli"], "pet": ["cat", "dog", "rabbit"],
         "brand": ["ExampleBank", "ExampleShop", "ExampleMail"], "money": ["$500", "$1000", "₹5000", "$250"]}
WORDS = "today really maybe honestly again soon friends everyone please thanks wow okay later finally".split()


def fill(template, rng, url=None):
    out = template
    for key, values in SLOTS.items():
        out = out.replace("{%s}" % key, rng.choice(values))
    return out.replace("{url}", url or f"http://{rng.choice(['deal', 'secure', 'verify', 'shop'])}-{rng.randrange(99)}.example.{rng.choice(['com', 'net', 'org'])}/x")


def noisy(text, rng):
    words = text.split()
    for _ in range(rng.randrange(3)):
        words.insert(rng.randrange(len(words) + 1), rng.choice(WORDS))
    return " ".join(words)


def text_corpus(n_per_template=12, seed=42):
    """(text, label, template_id). Split by template_id to test unseen wording."""
    rng = random.Random(seed)
    return [(noisy(fill(t, rng), rng), label, f"{label}-{i}")
            for label, templates in TEMPLATES.items() for i, t in enumerate(templates) for _ in range(n_per_template)]


def generate(seed=7, normal=150, campaigns=3, campaign_size=10, lone=15, fans=8):
    rng = random.Random(seed)
    accounts, posts, interactions = [], [], []

    def account(kind, age, followers, following, label, campaign=None):
        i = len(accounts)
        aid = f"acc{i:04d}"
        row = {"id": aid, "username": f"demo_user_{i:04d}", "created_at": (START - timedelta(days=age)).isoformat(),
               "followers": int(followers), "following": int(following), "label": label,
               "campaign": campaign, "synthetic_type": kind}
        if rng.random() < 0.05:
            row["followers"] = None  # missing data on purpose
        accounts.append(row)
        return aid

    def post(aid, text, when):
        posts.append({"id": f"p{len(posts):05d}", "account_id": aid, "text": text, "created_at": when.isoformat()})

    def when(day=None, hour=None):
        return START + timedelta(days=rng.randrange(30) if day is None else day,
                                 hours=rng.randrange(7, 24) if hour is None else hour, seconds=rng.randrange(3600))

    legit = TEMPLATES["legitimate"]
    humans = [account("normal", rng.randrange(60, 3000), rng.lognormvariate(5, 1.2), rng.lognormvariate(5, .9), 0)
              for _ in range(normal)]
    for aid in humans:
        for _ in range(rng.randrange(3, 14)):
            pool = TEMPLATES["promotional"] if rng.random() < 0.07 else legit
            post(aid, noisy(fill(rng.choice(pool), rng), rng), when())
        circle = rng.sample(humans, 10)
        for _ in range(rng.randrange(3, 18)):
            interactions.append({"source": aid, "target": rng.choice(circle), "type": rng.choice(["reply", "follow", "repost", "like"])})

    for c in range(campaigns):
        kind = ["scam", "phishing", "promotional"][c % 3]
        born = rng.randrange(20, 200)
        url = f"http://claim-prize-{c}.example.xyz/win"
        members = [account("coordinated", born + rng.randrange(8), rng.lognormvariate(3.3, 1), rng.lognormvariate(5.5, .8), 1, c)
                   for _ in range(campaign_size)]
        targets = rng.sample(humans, 8)
        for wave in range(rng.randrange(6, 10)):
            at = when(hour=rng.randrange(24))
            message = fill(rng.choice(TEMPLATES[kind]), rng, url)
            for aid in members:
                if rng.random() < 0.8:
                    post(aid, noisy(message, rng) if rng.random() < 0.4 else message, at + timedelta(seconds=rng.randrange(90)))
        for aid in members:
            for _ in range(rng.randrange(0, 5)):  # camouflage posts
                post(aid, noisy(fill(rng.choice(legit), rng), rng), when())
            for t in rng.sample(targets, 5):
                interactions.append({"source": aid, "target": t, "type": rng.choice(["reply", "follow", "repost"])})
            for other in rng.sample(members, 3):
                if other != aid:
                    interactions.append({"source": aid, "target": other, "type": "repost"})

    for _ in range(lone):  # independent spam accounts: visible individually, not as a group
        aid = account("lone_spam", rng.randrange(5, 400), rng.lognormvariate(3, 1.3), rng.lognormvariate(6, .9), 1)
        kind = rng.choice(["scam", "phishing", "impersonation"])
        base = fill(rng.choice(TEMPLATES[kind]), rng)
        for _ in range(rng.randrange(8, 30)):
            post(aid, base if rng.random() < 0.5 else noisy(fill(rng.choice(TEMPLATES[kind]), rng), rng), when(hour=rng.randrange(24)))

    # Hard negative: a benign fan club that posts the same link at the same time.
    club = [account("benign_fan_club", rng.randrange(200, 2000), rng.lognormvariate(5, 1), rng.lognormvariate(5, 1), 0) for _ in range(fans)]
    for event in range(3):
        at = when(hour=19)
        for aid in club:
            post(aid, f"Our community meetup is live now join us http://club.example.org/meet{event}", at + timedelta(seconds=rng.randrange(100)))
    for aid in club:
        for _ in range(6):
            post(aid, noisy(fill(rng.choice(legit), rng), rng), when())
        for other in rng.sample(club, 4):
            if other != aid:
                interactions.append({"source": aid, "target": other, "type": "reply"})

    return {"synthetic": True, "accounts": accounts, "posts": posts, "interactions": interactions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "datasets/sample/demo_bundle.json")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(generate(args.seed), indent=1), encoding="utf-8")
    print(f"wrote {args.out}")
