"""Set company seat allocations from a CSV file (dry run unless --apply).

The CSV needs the columns ``company_id``, ``seat_limit`` and ``seat_limit_type`` (hard, soft or
unlimited), for example exported from your PSA or billing system::

    company_id,seat_limit,seat_limit_type
    101,120,hard
    102,50,soft

Needs a Partner API credential with the scopes ``seats:read`` and ``seats:write``:

    export EMPOWSEC_API_KEY=rsk_...
    python examples/sync_seats_from_csv.py seats.csv            # show what would change
    python examples/sync_seats_from_csv.py seats.csv --apply    # change it
"""

from __future__ import annotations

import argparse
import csv
import sys
from typing import Optional, cast

from empowsec import EmpowSecError, PartnerClient
from empowsec.models import SeatLimitType

SEAT_LIMIT_TYPES = ("hard", "soft", "unlimited")


def main(argv: Optional[list[str]] = None, client: Optional[PartnerClient] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_file", help="CSV with company_id, seat_limit, seat_limit_type")
    parser.add_argument("--apply", action="store_true", help="change the allocations (default: dry run)")
    args = parser.parse_args(argv)

    with open(args.csv_file, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    client = client or PartnerClient()
    changed = failed = 0
    try:
        for line, row in enumerate(rows, start=2):
            try:
                company_id = int(row["company_id"])
                limit_type = row["seat_limit_type"].strip().lower()
                if limit_type not in SEAT_LIMIT_TYPES:
                    raise ValueError(f"seat_limit_type must be one of {', '.join(SEAT_LIMIT_TYPES)}")
                limit = None if limit_type == "unlimited" else int(row["seat_limit"])
            except (KeyError, ValueError) as error:
                print(f"line {line}: skipped ({error})", file=sys.stderr)
                failed += 1
                continue

            try:
                current = client.companies.seats.get(company_id)
                if current["seat_limit_type"] == limit_type and (limit is None or current["seat_limit"] == limit):
                    continue
                print(
                    f"{current['company_name']} ({company_id}): {current['seat_limit']} {current['seat_limit_type']}"
                    f" -> {limit if limit is not None else '-'} {limit_type}"
                    f" (in use: {current['seats_used']})"
                )
                if args.apply:
                    client.companies.seats.update(
                        company_id, seat_limit_type=cast(SeatLimitType, limit_type), seat_limit=limit
                    )
                changed += 1
            except EmpowSecError as error:
                print(f"company {company_id}: {error}", file=sys.stderr)
                failed += 1
    finally:
        client.close()

    verb = "changed" if args.apply else "would change"
    print(f"{changed} allocation(s) {verb}, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
