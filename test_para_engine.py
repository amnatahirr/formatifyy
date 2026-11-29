"""Direct check of the local paragraph-relevance engine. No server, no database, no API.
Run from the project root:  python test_para_engine.py
"""
import asyncio
import json
import os
import sys
from pathlib import Path

os.environ["PARA_REL_ENGINE"] = "local"
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

import functions.para_relevance as pr  # noqa: E402
from models import Batch, ParagraphBlock  # noqa: E402

DATABASE_TEXT = (
    "The database schema contains separate tables for users, orders and products. Each table has a "
    "primary key, and foreign keys link every order to the user who placed it. Indexes were added on "
    "frequently queried columns so that search queries stay fast as the number of records grows."
)
CASES = [
    ("correct heading", "3.2 Database Design", DATABASE_TEXT),
    ("wrong heading", "4.3 User Interface Design", DATABASE_TEXT),
    ("too short", "3.2 Database Design", "The database stores user records."),
    # Extra case: the one above can land in the review band, which creates no issue.
    ("clearly wrong heading", "5.2 Payment Gateway Integration", DATABASE_TEXT),
]


class NoApi:
    """Fails loudly if the engine falls back to Claude."""

    class messages:
        @staticmethod
        async def create(**_kwargs):
            raise AssertionError("fell back to Claude: the local model did not run")


def paragraph(i, heading, text):
    return ParagraphBlock(paragraph_id=f"p{i}", page_number=1, heading_context=heading, text=text)


async def main():
    model = pr._get_local_model()
    if model is None:
        raise SystemExit("FAILED: local model did not load (see warning above)")
    for i, (name, heading, text) in enumerate(CASES):
        print(f"\n=== {name}: under \"{heading}\" ===")
        print("model :", model.score(text, heading, "System Design"))
        chapter = ParagraphBlock(paragraph_id="h0", page_number=1, style="Heading 1", text="Chapter 3: System Design")
        sub = ParagraphBlock(paragraph_id="h1", page_number=1, style="Heading 2", text=heading)
        batch = Batch(batch_index=0, page_start=1, page_end=1, paragraphs=[chapter, sub, paragraph(i, heading, text)])
        issues = await pr.check_para_relevance(NoApi(), batch)
        print("issues:", json.dumps(issues, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
