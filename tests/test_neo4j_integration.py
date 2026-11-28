import os
from uuid import uuid4

import pytest
from neo4j import GraphDatabase

from cybergraph.intelligence.queries import GraphQueryService


def test_indicator_chain_on_neo4j():
    uri = os.getenv("CYBERGRAPH_TEST_NEO4J_URI")
    if not uri:
        pytest.skip("Neo4j test service was not configured")
    auth = ("neo4j", "integration-only")
    prefix = f"test-{uuid4().hex}-"
    with GraphDatabase.driver(uri, auth=auth) as driver, GraphQueryService(uri, *auth) as service:
        driver.execute_query(
            """
            CREATE (indicator:Entity:BenchmarkFixture {key: $indicator, name: 'Indicator', type: 'indicator'}),
                   (malware:Entity:BenchmarkFixture {key: $malware, name: 'Malware', type: 'malware'}),
                   (actor:Entity:BenchmarkFixture {key: $actor, name: 'Actor', type: 'intrusion-set'}),
                   (technique:Entity:BenchmarkFixture {key: $technique, name: 'Technique', type: 'attack-pattern'}),
                   (indicator)-[:RELATED]->(malware),
                   (actor)-[:RELATED]->(malware),
                   (malware)-[:RELATED]->(technique)
            """,
            indicator=prefix + "indicator",
            malware=prefix + "malware",
            actor=prefix + "actor",
            technique=prefix + "technique",
        )
        try:
            rows = service.get_indicator_chain(prefix + "indicator")
            assert rows == [{
                "key": prefix + "malware",
                "name": "Malware",
                "actors": [{"key": prefix + "actor", "name": "Actor"}],
                "techniques": [{"key": prefix + "technique", "name": "Technique"}],
            }]
            assert service.get_indicator_chain(prefix + "missing") == []
        finally:
            driver.execute_query(
                "MATCH (node:BenchmarkFixture) WHERE node.key STARTS WITH $prefix DETACH DELETE node",
                prefix=prefix,
            )
