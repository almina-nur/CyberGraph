"""Compare lexical retrieval with typed graph expansion on an offline fixture."""

import argparse
from collections import defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from statistics import mean

from cybergraph.evaluation.metrics import evaluate_top_k


ROOT = Path(__file__).resolve().parent
METRICS = ("precision_at_k", "recall_at_k", "f1_at_k")
METHODS = ("lexical", "anchor_prefix", "graph_augmented")


def terms(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def evaluate(fixture, k):
    nodes = fixture["nodes"]
    node_names = {node["id"]: node["name"] for node in nodes}
    node_terms = {key: terms(f"{key} {name}") for key, name in node_names.items()}
    children = defaultdict(set)
    for edge in fixture["edges"]:
        if edge["child"] not in node_names or edge["parent"] not in node_names:
            raise ValueError("An edge references a node outside the fixture.")
        if edge["type"] == "subtechnique-of":
            children[edge["parent"]].add(edge["child"])

    results = []
    for case in fixture["cases"]:
        expected = set(case["relevant"])
        if not expected or not expected <= node_names.keys():
            raise ValueError(f"Unknown or empty relevance labels in case {case['id']}.")
        query_terms = terms(case["query"])
        overlap = {key: len(query_terms & words) for key, words in node_terms.items()}
        lexical = sorted(
            (key for key, score in overlap.items() if score),
            key=lambda key: (-overlap[key], key),
        )
        anchor = case.get("anchor")
        if anchor is not None and anchor not in node_names:
            raise ValueError(f"Unknown anchor in case {case['id']}.")
        related = children.get(anchor, set())
        graph = sorted(related, key=lambda key: (-overlap[key], key))
        graph.extend(key for key in lexical if key not in related)
        prefix_matches = {
            key for key in node_names if anchor is not None and key.startswith(f"{anchor}.")
        }
        prefix = sorted(prefix_matches, key=lambda key: (-overlap[key], key))
        prefix.extend(key for key in lexical if key not in prefix_matches)
        rankings = {"lexical": lexical, "anchor_prefix": prefix, "graph_augmented": graph}
        results.append({
            "id": case["id"],
            "category": case["category"],
            "relevant": sorted(expected),
            "methods": {
                method: {
                    "ranked": ranking[:k],
                    **asdict(evaluate_top_k(ranking, expected, k=k)),
                }
                for method, ranking in rankings.items()
            },
        })

    categories = sorted({case["category"] for case in results})
    summary = {"all": summarize(results)}
    for category in categories:
        summary[category] = summarize([case for case in results if case["category"] == category])
    return {"k": k, "summary": summary, "cases": results}


def summarize(cases):
    return {
        "cases": len(cases),
        **{
            method: {
                metric: round(mean(case["methods"][method][metric] for case in cases), 4)
                for metric in METRICS
            }
            for method in METHODS
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "retrieval_cases.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be positive")
    raw = args.fixture.read_bytes()
    result = evaluate(json.loads(raw), args.k)
    result["fixture_sha256"] = hashlib.sha256(raw).hexdigest()
    rendered = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
