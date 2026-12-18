"""List every company of your partner account with its seats.

Needs a Partner API credential with the scope ``companies:read``:

    export EMPOWSEC_API_KEY=rsk_...        # or EMPOWSEC_CLIENT_ID + EMPOWSEC_CLIENT_SECRET
    python examples/list_companies.py --status active
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional

from empowsec import EmpowSecError, PartnerClient


def main(argv: Optional[list[str]] = None, client: Optional[PartnerClient] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--search", help="partial company name")
    parser.add_argument("--status", help="for example active or suspended")
    args = parser.parse_args(argv)

    client = client or PartnerClient()
    try:
        companies = client.companies.list(search=args.search, status=args.status, per_page=100)
        print(f"{'ID':>6}  {'Company':<40} {'Status':<10} {'Seats used':>10} {'Limit':>8}  Type")
        for company in companies:  # walks every page
            limit = "-" if company["seat_limit"] is None else str(company["seat_limit"])
            print(
                f"{company['id']:>6}  {company['name'][:40]:<40} {company['status']:<10} "
                f"{company['seats_used'] or 0:>10} {limit:>8}  {company['seat_limit_type'] or '-'}"
            )
        print(f"{companies.total} companies")
    except EmpowSecError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
