# Datasets

No third-party data is bundled. Only the synthetic bundle in `datasets/sample/` ships with the project.
Check each source's current terms before use.

| Dataset | Purpose | Features / labels | Access | Use here |
|---|---|---|---|---|
| [TwiBot-20](https://github.com/BunsenFeng/TwiBot-20) | Bot detection with follow graph | profile, tweets, neighbours; human/bot | Apply to the authors | `python -m training.adapters twibot20 train.json out.json` |
| [TwiBot-22](https://github.com/LuoUndergradXJTU/TwiBot-22) | Large graph benchmark | users, tweets, relations; human/bot | Apply by institutional email | No adapter; convert to the bundle format |
| [Cresci-2017](https://botometer.osome.iu.edu/bot-repository/datasets.html) | Spambots, fake followers | users.csv, tweets.csv; genuine vs bot groups | Academic research only | `python -m training.adapters cresci2017 folder out.json` |
| [Fakeddit](https://github.com/entitize/Fakeddit) | Multimodal fake-content research | titles, images, 2/3/6-way labels | See repository usage notes | Export `text,label` CSV for `train_text`. Its labels are not scam labels; images are unused |
| [UCI SMS Spam](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) | Spam text | text; ham/spam | CC BY 4.0 | `python scripts/download_datasets.py` |

For phishing, impersonation and promotion classes, supply your own licensed, labelled `text,label` CSV.
Label benign text `ham` or `legitimate`.

## Training on real data (from `backend/`)

    python -m training.train_text --data ../datasets/raw/SMSSpamCollection
    python -m training.train_behaviour --data ../datasets/processed/twibot.json

TwiBot-20 tweets have no timestamps, so temporal features are missing and account age is measured from today.

## Upload format

JSON: `{"accounts":[{"id","username","created_at","followers","following","label"?}],
"posts":[{"account_id","text","created_at"}], "interactions":[{"source","target","type"}]}`
where `type` is follow, reply, repost or like, and `label` is 0 or 1.
Or a ZIP with `accounts.csv`, `posts.csv`, `interactions.csv` using the same column names.
