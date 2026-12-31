def test_authentication(api, token):
    assert api("GET", "/api/auth/me")[0] == 401
    assert api("GET", "/api/auth/me", token="bad")[0] == 401
    assert api("GET", "/api/auth/me", token=token)[1]["email"] == "a@example.com"
    assert api("POST", "/api/auth/register", {"email": "a@example.com", "password": "correct horse 1", "name": "A"})[0] == 409
    assert api("POST", "/api/auth/register", {"email": "b@example.com", "password": "short", "name": "B"})[0] == 422
    assert api("POST", "/api/auth/login", {"email": "a@example.com", "password": "correct horse 1"})[0] == 200
    for _ in range(8):
        assert api("POST", "/api/auth/login", {"email": "a@example.com", "password": "wrong password"})[0] == 401
    assert api("POST", "/api/auth/login", {"email": "a@example.com", "password": "wrong password"})[0] == 429


def test_full_workflow(api, token):
    def call(method, path, body=None, **query):
        status, data = api(method, path, body, token, query)
        assert status == 200, (path, data)
        return data

    assert call("GET", "/api/dashboard")["analysis"] is None
    ds = call("POST", "/api/datasets/demo")
    assert ds["is_demo"] == 1
    base = f"/api/analyses/{call('POST', f'/api/datasets/{ds['id']}/analyze')['id']}"
    dash = call("GET", "/api/dashboard")
    assert dash["cards"]["accounts"] == 203 and dash["timeline"] and dash["alerts"]

    page = call("GET", base + "/accounts", q="user_015", size="5", sort="username", order="asc")
    assert page["total"] >= 1 and all("user_015" in r["username"] for r in page["items"])
    assert all(r["level"] == "high" for r in call("GET", base + "/accounts", level="high")["items"])
    account = page["items"][0]["id"]
    assert call("GET", f"{base}/accounts/{account}")["behaviour"]["top_features"]
    assert call("GET", base + "/groups")["groups"]
    assert call("GET", base + "/graph", account=account)["nodes"]
    assert call("GET", base + "/graph", group="1")["edges"]
    hunted = call("GET", base + "/hunt", keyword="meetup")
    assert hunted["total"] == 8 and hunted["items"][0]["matches"]

    for fmt, magic in (("pdf", b"%PDF"), ("csv", b"account_id"), ("json", b"{")):
        assert call("GET", base + "/report", format=fmt).startswith(magic)

    alert = call("GET", "/api/alerts")[0]
    call("PATCH", f"/api/alerts/{alert['id']}", {"status": "resolved"})
    assert call("GET", "/api/alerts", status="resolved")[0]["id"] == alert["id"]

    call("POST", "/api/messages/analyze", {"text": "You won $500 claim now"})
    assert len(call("GET", "/api/messages/history")) == 1
    assert call("GET", "/api/models")["monitoring"]["predictions"] == 1

    cfg = call("GET", "/api/settings")["risk"]
    cfg["levels"]["high"] = 0.6
    call("PUT", "/api/settings", cfg)
    assert call("GET", "/api/settings")["risk"]["levels"]["high"] == 0.6
    bad = {**cfg, "levels": {"critical": 0.2, "high": 0.6, "medium": 0.3}}
    assert api("PUT", "/api/settings", bad, token)[0] == 422

    call("DELETE", f"/api/datasets/{ds['id']}")
    assert call("GET", "/api/analyses") == [] and call("GET", "/api/alerts") == []


def test_users_are_isolated(api, token):
    ds = api("POST", "/api/datasets/demo", token=token)[1]
    other = api("POST", "/api/auth/register", {"email": "c@example.com", "password": "correct horse 2", "name": "C"})[1]["token"]
    assert api("POST", f"/api/datasets/{ds['id']}/analyze", token=other)[0] == 404
    assert api("DELETE", f"/api/datasets/{ds['id']}", token=other)[0] == 404


def test_bad_requests(api, token):
    assert api("POST", "/api/datasets", b"junk", token, {"name": "x.json"})[0] == 422
    assert api("GET", "/api/analyses/abc/groups", token=token)[0] == 404
    assert api("GET", "/api/nope", token=token)[0] == 404
