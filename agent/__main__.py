"""Command-line entry point for the UnderCover Agent."""

import argparse
from uuid import uuid4

from agent.main import run


def main() -> None:
    """Work one claim named on the command line."""
    parser = argparse.ArgumentParser(description="Work an UnderCover claim")
    parser.add_argument("claim_id")
    arguments = parser.parse_args()
    print(run(arguments.claim_id, str(uuid4())))


if __name__ == "__main__":
    main()
