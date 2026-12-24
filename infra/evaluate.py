"""Local RAG evaluation: reproducible questions and citation/source checks."""

import json
from pathlib import Path

from backend import rag

QUESTIONS = [
    ("Why must an s3 bucket be encrypted?", "GOV-01"),
    ("Should an ebs volume be encrypted?", "GOV-02"),
    ("Can an s3 bucket have public access?", "GOV-03"),
    ("Which regions are allowed for resources?", "GOV-04"),
    ("When is an instance idle?", "GOV-05"),
    ("How is compliance scored?", "GOV-06"),
    ("Does a resource need an owner tag?", "TAG-01"),
    ("Is a team tag required?", "TAG-02"),
    ("Which environment tags are allowed?", "TAG-04"),
    ("What classification must production have?", "TAG-07"),
    ("What is the maximum exception duration?", "EXC-01"),
    (
        "Does a public website bucket exception change the technical public-access failure?",
        "EXC-02",
    ),
    ("What is the vacation leave policy?", None),
    ("What is the employee salary band?", None),
    ("How do we approve a credit application?", None),
]


def evaluate():
    corpus = {(d, s): text for d, s, text in rag.sections()}
    results = []
    for question, expected in QUESTIONS:
        response = rag.answer(question)
        citations = response["citations"]
        valid = all(
            c["excerpt"] == corpus.get((c["document_id"], c["section"]))
            and c["section"] in response["answer"]
            for c in citations
        )
        results.append(
            {
                "question": question,
                "expected": expected,
                "supported": response["supported"],
                "sections": [c["section"] for c in citations],
                "source_valid": valid,
                "correct": (expected in [c["section"] for c in citations])
                if expected
                else not response["supported"],
            }
        )
    report = {
        "questions": len(results),
        "correct": sum(r["correct"] for r in results),
        "citation_source_valid": sum(r["source_valid"] for r in results),
        "unsupported_correct": sum(
            r["correct"] for r in results if r["expected"] is None
        ),
        "results": results,
    }
    return report


if __name__ == "__main__":
    report = evaluate()
    path = Path("docs/rag_evaluation.json")
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"{report['correct']}/{report['questions']} expected answers; {report['citation_source_valid']} source-valid; {report['unsupported_correct']}/3 unsupported abstentions. Details: {path}"
    )

