"""Read the public leaderboard without an API key."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evalforgeservice.client import ServiceClient


def main() -> int:
    base_url = os.environ.get(
        "EVALFORGE_API_URL", "https://evalforgeservice.onrender.com"
    )
    with ServiceClient(base_url) as client:
        print("health:", client.health())
        for row in client.leaderboard():
            print(row["model"], row.get("mean_combined"), row.get("gate"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
