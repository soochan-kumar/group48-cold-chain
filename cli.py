"""Interactive conversational CLI for the Group 48 cold-chain demo."""
import argparse
import os
from pathlib import Path

from coldchain import ColdChainCoordinator


def main():
    parser = argparse.ArgumentParser(description="Simulated food cold-chain excursion coordinator")
    parser.add_argument("--db", default=os.environ.get("COLDCHAIN_DB", str(Path(__file__).parent / "data" / "coldchain.sqlite3")))
    args = parser.parse_args()
    app = ColdChainCoordinator(args.db)
    session = "local-demo"
    print("Group 48 Cold-Chain Coordinator. Type help or exit. Demo only; thresholds are not food-safety advice.")
    while True:
        try: message = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSession ended."); break
        if message.lower() in {"exit", "quit"}: break
        print("assistant>", app.respond(session, message))


if __name__ == "__main__": main()
