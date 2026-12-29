"""Small command line interface for asking one handbook question."""
from __future__ import annotations

import sys

from . import answer


def main() -> None:
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
    else:
        question = input("Ask a question about the HR handbook: ")

    result = answer(question)
    print(result["answer"])
    if result["section"]:
        print(f"Source: {result['section']}")
    else:
        print("Source: none")


if __name__ == "__main__":
    main()
