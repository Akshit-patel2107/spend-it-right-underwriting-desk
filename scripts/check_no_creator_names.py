r"""
CI Safety & Privacy Guard:
1. Verifies every creator_id in /data/creator_posts.csv and /data/sim_creator_pricing.json
   strictly matches ^C-\d{3}$ (zero creator names/handles leaked).
2. Verifies zero accusatory words ("fake", "fraud", "scam", "cheating") appear in
   auditor outputs or underwriting memos.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.engine import UnderwritingEngine

BANNED_WORDS = {"fake", "fraud", "fraudulent", "scam", "bot farm", "cheating"}


def main() -> None:
    posts = pd.read_csv(ROOT / "data" / "creator_posts.csv")
    bad_ids = [cid for cid in posts["creator_id"].unique() if not re.match(r"^C-\d{3}$", str(cid))]
    assert not bad_ids, f"Non-anonymized creator IDs found: {bad_ids}"

    pricing = json.loads((ROOT / "data" / "sim_creator_pricing.json").read_text(encoding="utf-8"))
    bad_p = [c["creator_id"] for c in pricing["creators"] if not re.match(r"^C-\d{3}$", str(c["creator_id"]))]
    assert not bad_p, f"Non-anonymized pricing creator IDs found: {bad_p}"

    engine = UnderwritingEngine()
    memo = engine.underwrite(
        "We are launching a sunscreen for college students and we have ₹10,00,000.",
        ["sunscreen", "college", "skincare"],
        1_000_000,
    )
    serialized = json.dumps(memo).lower()
    for word in BANNED_WORDS:
        assert not re.search(rf"\b{re.escape(word)}\b", serialized), f"Banned accusatory term '{word}' found in memo output!"

    print(f"GUARD PASS: {posts['creator_id'].nunique()} anonymized creators verified; zero accusatory audit terms.")


if __name__ == "__main__":
    main()
