import os
import logging
import argparse
from dotenv import load_dotenv

def main() -> None:
    parser = argparse.ArgumentParser(description="Process a file with optional settings.")
    parser.add_argument("-o", "--output", choices=["terminal", "hub75e"], default="terminal", help="Where to send flight tracking info.")
    args = parser.parse_args()
    os.environ["OUTPUT"] = args.output

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        filename="flightboard.log"
    )

    load_dotenv()
    print("flightboard v0.1.0")
    print("by jackstanton6")

if __name__ == "__main__":
    main()