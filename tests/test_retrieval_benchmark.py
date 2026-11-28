import json
from pathlib import Path

from experiments.eval_retrieval import evaluate


FIXTURE = Path(__file__).resolve().parents[1] / "experiments" / "retrieval_cases.json"


def test_uses_expected_relationship_without_relying_on_relevance_labels():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    result = evaluate(fixture, k=3)
    case = next(case for case in result["cases"] if case["id"] == "scripting-children")
    assert set(case["methods"]["graph_augmented"]["ranked"]) == {
        "T1059.001", "T1059.004", "T1059.006",
    }
    fixture["cases"][0]["relevant"] = ["T1059"]
    changed = evaluate(fixture, k=3)["cases"][0]
    assert changed["methods"]["graph_augmented"]["ranked"] == case["methods"]["graph_augmented"]["ranked"]


def test_lookup_is_identical_without_graph_context():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    result = evaluate(fixture, k=3)
    case = next(case for case in result["cases"] if case["id"] == "scripting-lookup")
    assert case["methods"]["lexical"] == case["methods"]["graph_augmented"]
    assert case["methods"]["lexical"]["ranked"][0] == "T1059.001"
