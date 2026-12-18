"""The scripts in examples/ run against mocked answers."""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import httpx
import pytest
import respx

from conftest import BASE_URL
from empowsec import CompanyClient, PartnerClient
from spec_helpers import success_example

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, EXAMPLES / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_list_companies(api: respx.MockRouter, capsys: pytest.CaptureFixture[str]) -> None:
    _, body = success_example("partnerListCompanies")
    route = api.get("/api/v1/reseller/companies").mock(return_value=httpx.Response(200, json=body))
    code = _load("list_companies").main(["--status", "active"], PartnerClient("rsk_x", base_url=BASE_URL))
    assert code == 0
    output = capsys.readouterr().out
    assert "Acme Corp" in output
    assert "1 companies" in output
    assert dict(route.calls[0].request.url.params) == {"status": "active", "per_page": "100"}


def test_list_companies_error(api: respx.MockRouter, capsys: pytest.CaptureFixture[str]) -> None:
    api.get("/api/v1/reseller/companies").mock(
        return_value=httpx.Response(403, json={"error": {"code": "FORBIDDEN", "message": "Missing required scope"}})
    )
    code = _load("list_companies").main([], PartnerClient("rsk_x", base_url=BASE_URL))
    assert code == 1
    assert "403 FORBIDDEN" in capsys.readouterr().err


@pytest.mark.parametrize("apply", [False, True])
def test_sync_seats_from_csv(
    api: respx.MockRouter, tmp_path: Path, capsys: pytest.CaptureFixture[str], apply: bool
) -> None:
    seats_file = tmp_path / "seats.csv"
    seats_file.write_text(
        "company_id,seat_limit,seat_limit_type\n101,150,hard\n102,40,soft\nabc,1,hard\n103,10,weird\n",
        encoding="utf-8",
    )
    _, seats_101 = success_example("partnerGetCompanySeats")
    seats_102 = {"data": {**seats_101["data"], "company_id": 102, "seat_limit": 40, "seat_limit_type": "soft"}}
    api.get("/api/v1/reseller/companies/101/seats").mock(return_value=httpx.Response(200, json=seats_101))
    api.get("/api/v1/reseller/companies/102/seats").mock(return_value=httpx.Response(200, json=seats_102))
    _, updated = success_example("partnerUpdateCompanySeats")
    update = api.patch("/api/v1/reseller/companies/101/seats").mock(return_value=httpx.Response(200, json=updated))

    argv = [str(seats_file)] + (["--apply"] if apply else [])
    code = _load("sync_seats_from_csv").main(argv, PartnerClient("rsk_x", base_url=BASE_URL))

    captured = capsys.readouterr()
    assert code == 1  # two invalid lines
    assert "Acme Corp (101): 100 hard -> 150 hard" in captured.out
    assert ("1 allocation(s) changed" if apply else "1 allocation(s) would change") in captured.out
    assert "line 4: skipped" in captured.err
    assert "line 5: skipped" in captured.err
    assert update.call_count == (1 if apply else 0)
    if apply:
        assert json.loads(update.calls[0].request.content) == {"seat_limit": 150, "seat_limit_type": "hard"}


def test_sync_seats_api_error(api: respx.MockRouter, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    seats_file = tmp_path / "seats.csv"
    seats_file.write_text("company_id,seat_limit,seat_limit_type\n999,,unlimited\n", encoding="utf-8")
    api.get("/api/v1/reseller/companies/999/seats").mock(
        return_value=httpx.Response(404, json={"error": {"code": "NOT_FOUND", "message": "Company not found."}})
    )
    code = _load("sync_seats_from_csv").main([str(seats_file)], PartnerClient("rsk_x", base_url=BASE_URL))
    assert code == 1
    assert "company 999: 404 NOT_FOUND: Company not found." in capsys.readouterr().err


def test_export_phishing_report(api: respx.MockRouter, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _, body = success_example("companyPhishingReport")
    route = api.get("/api/v1/company/reports/phishing").mock(return_value=httpx.Response(200, json=body))
    output = tmp_path / "phishing.csv"
    argv = ["--start", "2026-09-01", "--end", "2026-11-30", "-o", str(output)]
    code = _load("export_phishing_report").main(argv, CompanyClient("csk_x", base_url=BASE_URL))
    assert code == 0
    assert dict(route.calls[0].request.url.params) == {"start_date": "2026-09-01", "end_date": "2026-11-30"}
    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["campaign_name"] == "Q4 invoice lure"
    assert rows[0]["click_rate"] == "7.8"
    assert "3 campaigns, 270 sent" in capsys.readouterr().out


def test_export_phishing_report_error(api: respx.MockRouter, tmp_path: Path) -> None:
    api.get("/api/v1/company/reports/phishing").mock(
        return_value=httpx.Response(
            422,
            json={
                "message": "Bad date.",
                "errors": {"end_date": ["Bad date."]},
                "error": {"code": "VALIDATION_ERROR", "message": "Bad date."},
            },
        )
    )
    code = _load("export_phishing_report").main(
        ["-o", str(tmp_path / "x.csv")], CompanyClient("csk_x", base_url=BASE_URL)
    )
    assert code == 1
