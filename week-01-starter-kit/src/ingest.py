"""Week 1 ingestion script: pull GitHub issues into Parquet, safely re-runnable.

Pipeline habits practised here:
- secrets from .env, never hard-coded
- a requests Session with retries and backoff
- pagination that stops correctly
- nested JSON flattened into tidy rows
- structured logging instead of ad-hoc debug output
- idempotent output: same input -> same Parquet, every run
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("ingest")

GITHUB_API = "https://api.github.com"
SAMPLE_PATH = Path(__file__).with_name("sample_issues.json")


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def build_session(token: str | None) -> requests.Session:
    """Create a session that retries transient failures with backoff."""
    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=1.0,  # waits 1s, 2s, 4s, 8s... between retries
        status_forcelist=(429, 500, 502, 503, 504),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update(
        {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
    )
    if token:
        session.headers["Authorization"] = f"Bearer {token}"
        logger.info("Using GitHub token from environment")
    else:
        logger.info("No GITHUB_TOKEN set; using unauthenticated requests")
    return session


def fetch_issues(
    session: requests.Session, owner: str, repo: str, max_pages: int
) -> list[dict]:
    """Fetch issues page by page until there is no next page."""
    records: list[dict] = []
    url: str | None = f"{GITHUB_API}/repos/{owner}/{repo}/issues"
    params: dict | None = {"state": "all", "per_page": 100, "page": 1}
    page = 0

    while url and page < max_pages:
        page += 1
        logger.info("Fetching page %s", page)
        response = session.get(url, params=params, timeout=30)
        response.raise_for_status()
        batch = response.json()
        if not isinstance(batch, list):
            raise ValueError(f"Unexpected API payload type: {type(batch).__name__}")
        records.extend(batch)
        logger.info("Page %s returned %s records", page, len(batch))
        # Follow the Link header instead of guessing page numbers.
        url = response.links.get("next", {}).get("url")
        params = None  # the next URL already carries its query string

    logger.info("Fetched %s records in total", len(records))
    return records


def load_sample() -> list[dict]:
    logger.info("Loading bundled sample data from %s", SAMPLE_PATH)
    with SAMPLE_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def flatten_issues(records: list[dict]) -> pd.DataFrame:
    """Flatten nested issue JSON into tidy, deterministic rows.

    Idempotency lives here: duplicates are dropped by id and rows are
    sorted, so the same input always produces the same output.
    """
    if not records:
        logger.warning("No records to flatten")
        return pd.DataFrame(
            columns=[
                "id",
                "number",
                "title",
                "state",
                "author",
                "label_names",
                "created_at",
                "updated_at",
                "html_url",
            ]
        )

    frame = pd.json_normalize(records)

    def column(name: str, default: object = None) -> pd.Series:
        if name in frame.columns:
            return frame[name]
        return pd.Series([default] * len(frame))

    labels = column("labels", [])
    label_names = labels.apply(
        lambda items: ", ".join(
            sorted(
                item.get("name", "")
                for item in (items or [])
                if isinstance(item, dict)
            )
        )
    )

    tidy = pd.DataFrame(
        {
            "id": column("id"),
            "number": column("number"),
            "title": column("title"),
            "state": column("state"),
            "author": column("user.login"),
            "label_names": label_names,
            "created_at": column("created_at"),
            "updated_at": column("updated_at"),
            "html_url": column("html_url"),
        }
    )

    tidy = tidy.dropna(subset=["id"]).copy()
    tidy["id"] = tidy["id"].astype("int64")
    tidy = tidy.sort_values(["id", "updated_at"]).drop_duplicates(
        subset=["id"], keep="last"
    )
    tidy = tidy.sort_values("id").reset_index(drop=True)
    logger.info("Flattened to %s tidy rows", len(tidy))
    return tidy


def write_parquet(frame: pd.DataFrame, output: Path) -> None:
    """Write Parquet atomically: temp file first, then replace."""
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(".tmp.parquet")
    frame.to_parquet(tmp, index=False)
    os.replace(tmp, output)
    logger.info("Wrote %s rows to %s", len(frame), output)


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    load_dotenv()

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", default="apache", help="GitHub repo owner")
    parser.add_argument("--repo", default="spark", help="GitHub repo name")
    parser.add_argument("--max-pages", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("data/issues.parquet"))
    parser.add_argument(
        "--sample", action="store_true", help="Use bundled sample data (no network)"
    )
    args = parser.parse_args(argv)

    try:
        if args.sample:
            records = load_sample()
        else:
            session = build_session(os.getenv("GITHUB_TOKEN"))
            records = fetch_issues(session, args.owner, args.repo, args.max_pages)
        frame = flatten_issues(records)
        write_parquet(frame, args.output)
    except requests.HTTPError as exc:
        logger.error("GitHub API request failed: %s", exc)
        return 1
    except requests.RequestException as exc:
        logger.error("Network error while calling the API: %s", exc)
        return 1
    except (ValueError, KeyError) as exc:
        logger.error("Could not process API data: %s", exc)
        return 1

    logger.info("Done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
