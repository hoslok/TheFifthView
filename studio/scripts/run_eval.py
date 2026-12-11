"""CLI entrypoint for the 3-topic controlled real-world evaluation."""

import argparse
import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.eval.runner import run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run The Fifth View 3-topic evaluation.")
    parser.add_argument("--live", action="store_true", help="Run against live Exa and OpenRouter APIs (incurs API cost).")
    args = parser.parse_args()

    settings = get_settings()
    results = asyncio.run(run_evaluation(settings, live=args.live))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
