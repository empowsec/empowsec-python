"""docs/reference.md is generated from the clients; README code must at least compile.

Regenerate the reference after changing a method::

    python tests/test_docs.py
"""

from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path
from typing import Any

from conftest import BASE_URL
from empowsec import CompanyClient, PartnerClient
from empowsec._operations import OPERATIONS
from operation_cases import CASES

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "docs" / "reference.md"

HEADER = """# Method reference

Generated from the code by `python tests/test_docs.py`; `tests/test_docs.py` fails when this file is
out of date. Every method exists on the sync clients (`PartnerClient`, `CompanyClient`) and, with
`await`, on the async clients (`AsyncPartnerClient`, `AsyncCompanyClient`). Async `list()` methods
return an `AsyncPaginator`: `await` it for one page or use `async for` over every item.

Return types are the `TypedDict` classes of `empowsec.models`. Where two scopes are listed, either one
is enough.
"""

SECTIONS = (
    ("partner", "Partner API", "PartnerClient", "/api/v1/reseller"),
    ("company", "Company API", "CompanyClient", "/api/v1/company"),
)


def _signature(method: Any) -> str:
    parameters = []
    seen_keyword_only = False
    for parameter in inspect.signature(method).parameters.values():
        if parameter.kind is inspect.Parameter.KEYWORD_ONLY and not seen_keyword_only:
            parameters.append("*")
            seen_keyword_only = True
        if parameter.default is inspect.Parameter.empty:
            parameters.append(parameter.name)
        else:
            parameters.append(f"{parameter.name}={parameter.default!r}")
    return ", ".join(parameters)


def render_reference() -> str:
    clients = {
        "partner": PartnerClient("rsk_x", base_url=BASE_URL),
        "company": CompanyClient("csk_x", base_url=BASE_URL),
    }
    lines = [HEADER]
    for api, title, class_name, prefix in SECTIONS:
        lines.append(f"## {title} (`{class_name}`, `{prefix}`)\n")
        for case in (case for case in CASES if case.api == api):
            method: Any = clients[api]
            for part in case.method.split("."):
                method = getattr(method, part)
            operation = OPERATIONS[case.operation_id]
            returns = inspect.signature(method).return_annotation
            scopes = " or ".join(f"`{scope}`" for scope in operation.scopes) or "none"
            lines.append(f"### `client.{case.method}({_signature(method)})`\n")
            lines.append(
                f"`{operation.method} {operation.path}` - operation `{operation.operation_id}` - scope {scopes}"
                f" - returns `{returns}`\n"
            )
            lines.append(inspect.cleandoc(method.__doc__ or "") + "\n")
    for client in clients.values():
        client.close()
    return "\n".join(lines).rstrip() + "\n"


def test_reference_is_current() -> None:
    assert REFERENCE.read_text(encoding="utf-8") == render_reference(), "run: python tests/test_docs.py"


def test_readme_python_blocks_compile() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)```", readme, flags=re.DOTALL)
    assert len(blocks) >= 4
    for index, block in enumerate(blocks):
        compile(block, f"README.md block {index}", "exec")


def test_version_is_consistent() -> None:
    from empowsec import __version__

    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', pyproject, flags=re.MULTILINE)
    assert match is not None
    assert match.group(1) == __version__
    assert f"## [{__version__}]" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_docs_are_ascii() -> None:
    paths = [ROOT / "README.md", REFERENCE, *sorted(ROOT.glob("*.md"))]
    for folder in ("src", "tests", "examples", "scripts"):
        paths.extend(sorted((ROOT / folder).rglob("*.py")))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert text.isascii(), path


if __name__ == "__main__":
    REFERENCE.write_text(render_reference(), encoding="utf-8", newline="\n")
    sys.stdout.write(f"wrote {REFERENCE.relative_to(ROOT)}\n")
