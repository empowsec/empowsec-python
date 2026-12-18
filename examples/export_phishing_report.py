"""Export the phishing simulation report of your company to CSV, one row per campaign.

Needs a Company API credential with the scope ``reports:read`` or ``phishing:read``:

    export EMPOWSEC_API_KEY=csk_...
    python examples/export_phishing_report.py --start 2026-09-01 --end 2026-11-30 -o phishing.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from typing import Optional

from empowsec import CompanyClient, EmpowSecError

COLUMNS = (
    "campaign_id",
    "campaign_name",
    "created_at",
    "sent",
    "opened",
    "clicked",
    "reported",
    "click_rate",
    "skipped_unverified",
    "delivery_uncertain",
)


def main(argv: Optional[list[str]] = None, client: Optional[CompanyClient] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", help="start date YYYY-MM-DD (default: three months ago)")
    parser.add_argument("--end", help="end date YYYY-MM-DD, inclusive (default: today)")
    parser.add_argument("-o", "--output", default="phishing-report.csv", help="CSV file to write")
    args = parser.parse_args(argv)

    client = client or CompanyClient()
    try:
        report = client.reports.phishing(start_date=args.start, end_date=args.end)
    except EmpowSecError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    finally:
        client.close()

    with open(args.output, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for campaign in report["by_campaign"]:
            writer.writerow(dict(campaign))

    summary = report["summary"]
    period = report["date_range"]
    print(
        f"{period['start']} to {period['end']}: {summary['total_campaigns']} campaigns, "
        f"{summary['total_emails_sent']} sent, click rate {summary['click_rate']}%, "
        f"report rate {summary['report_rate']}% -> {args.output}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
