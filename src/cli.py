"""Command-line interface for the grounding checker."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from examples.cases import CASES, REFERENCE_POLICY
from .checker import check_answer, result_to_dict


def _read_text(value: str | None, path: str | None) -> str:
    """Read text from an argument, file, or stdin."""
    if path:
        return Path(path).read_text(encoding="utf-8")
    if value is not None:
        return value
    return sys.stdin.read()


def build_parser() -> argparse.ArgumentParser:
    """Construct the command-line argument parser."""
    parser = argparse.ArgumentParser(description="Check whether answer claims are grounded in a reference document.")
    parser.add_argument("--reference", help="Reference text, or use --reference-file / stdin")
    parser.add_argument("--reference-file", help="UTF-8 file containing the reference document")
    parser.add_argument("--answer", help="AI answer text, or use --answer-file / stdin")
    parser.add_argument("--answer-file", help="UTF-8 file containing the AI answer")
    parser.add_argument("--demo", action="store_true", help="Run the three built-in example answers")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the checker CLI and return a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.demo:
        outputs = {
            name: result_to_dict(check_answer(REFERENCE_POLICY, case["answer"]))
            for name, case in CASES.items()
        }
        if args.json:
            print(json.dumps(outputs, indent=2))
        else:
            for name, output in outputs.items():
                print(f"{name}: {output['overall_status']}")
                for claim in output["claims"]:
                    evidence = claim["evidence"]
                    evidence_text = evidence["text"] if evidence else "(none)"
                    print(f"  {claim['verdict']}: {claim['claim']}\n    reason: {claim['reason']}\n    evidence: {evidence_text}")
        return 0

    if not (args.reference or args.reference_file) or not (args.answer or args.answer_file):
        parser.error("provide --reference (or --reference-file) and --answer (or --answer-file), or use --demo")
    reference = _read_text(args.reference, args.reference_file)
    answer = _read_text(args.answer, args.answer_file)
    result = result_to_dict(check_answer(reference, answer))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Overall: {result['overall_status']}")
        for claim in result["claims"]:
            evidence = claim["evidence"]
            evidence_text = evidence["text"] if evidence else "(none)"
            print(f"{claim['verdict']}: {claim['claim']}\n  reason: {claim['reason']}\n  evidence: {evidence_text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
