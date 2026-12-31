import json

from training.adapters import cresci2017, text_file, twibot20


def test_twibot20(tmp_path):
    f = tmp_path / "t.json"
    f.write_text(json.dumps([{"ID": "1 ", "label": "1", "tweet": ["hi"], "neighbor": {"following": ["2"]},
                              "profile": {"screen_name": "a ", "followers_count": "3 ", "friends_count": "4 ",
                                          "created_at": "Mon Jan 05 10:00:00 +0000 2015 "}}]))
    out = twibot20(f)
    assert out["accounts"][0]["username"] == "a" and out["posts"] and out["interactions"][0]["target"] == "2"


def test_cresci2017(tmp_path):
    d = tmp_path / "genuine_accounts.csv"
    d.mkdir()
    (d / "users.csv").write_text("id,screen_name,created_at,followers_count,friends_count\n1,a,,2,3\n")
    (d / "tweets.csv").write_text("id,user_id,text,created_at,in_reply_to_user_id\n9,1,hello,,0\n")
    out = cresci2017(tmp_path)
    assert out["accounts"][0]["label"] == 0 and len(out["posts"]) == 1


def test_sms_format(tmp_path):
    f = tmp_path / "SMSSpamCollection"
    f.write_text("ham\thello\nspam\twin now\n")
    assert text_file(f) == (["hello", "win now"], ["ham", "spam"])
