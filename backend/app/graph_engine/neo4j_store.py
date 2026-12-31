"""Optional Neo4j persistence. The app works from NetworkX when Neo4j is not configured."""


class Neo4jStore:
    def __init__(self, uri, user, password):
        from neo4j import GraphDatabase

        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        with self.driver.session() as s:
            s.run("CREATE INDEX account_key IF NOT EXISTS FOR (a:Account) ON (a.dataset, a.id)")

    def sync(self, dataset_id: int, graph):
        nodes = [{"id": n, "username": d["username"]} for n, d in graph.nodes(data=True)]
        with self.driver.session() as s:
            s.run("MATCH (a:Account {dataset:$d}) DETACH DELETE a", d=dataset_id)
            s.run("UNWIND $rows AS r CREATE (:Account {dataset:$d, id:r.id, username:r.username})",
                  rows=nodes, d=dataset_id)
            for kind, rel in (("follow", "FOLLOWS"), ("interaction", "INTERACTS"), ("shared_content", "SHARES_CONTENT")):
                rows = [{"s": a, "t": b, "w": d["weight"]} for a, b, d in graph.edges(data=True) if d["kind"] == kind]
                s.run(f"UNWIND $rows AS r MATCH (a:Account {{dataset:$d,id:r.s}}), (b:Account {{dataset:$d,id:r.t}}) "
                      f"CREATE (a)-[:{rel} {{weight:r.w}}]->(b)", rows=rows, d=dataset_id)

    def common_targets(self, dataset_id: int, account_id: str, limit: int = 20):
        query = ("MATCH (a:Account {dataset:$d,id:$id})-[:INTERACTS|FOLLOWS]->(x)<-[:INTERACTS|FOLLOWS]-(b) "
                 "WHERE b <> a RETURN b.id AS account, count(DISTINCT x) AS shared ORDER BY shared DESC LIMIT $n")
        with self.driver.session() as s:
            return [r.data() for r in s.run(query, d=dataset_id, id=account_id, n=limit)]


def connect(settings):
    if not settings.neo4j_uri:
        return None
    return Neo4jStore(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
