# Contributing

Thank you for helping improve the EmpowSec Python client. Bug reports, documentation fixes and pull
requests are welcome. Security problems go to support@empowsec.com, never to a public issue (see
[SECURITY.md](SECURITY.md)).

## Ground rules

- The client calls only the operations of the public
  [OpenAPI description](https://app.empowsec.com/docs/api/openapi.yaml), copied to
  `spec/empowsec-api.yaml`. New API features arrive here after they are in that description.
- Keep the runtime dependencies at `httpx` only.
- Python 3.9 compatibility: no `match`, no `X | Y` outside annotations, no 3.10+ only APIs.
- Tests never reach the network: they answer every request with respx, mostly from the spec's
  examples. Use `example.com` addresses and fake names ("Jane Example") in tests and examples.
- Never put real credentials in code, tests, fixtures or issues.
- ASCII source, LF line endings.

## Set up

```bash
python -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e . --group dev      # needs pip 25.1+
```

## Checks (the same as CI)

```bash
ruff check .
ruff format --check .
mypy
pytest --cov
python -m build && twine check dist/*
```

## Adding or changing an operation

1. Refresh the description: `python scripts/update_spec.py`.
2. `pytest tests/test_parity.py tests/test_models.py` lists what changed.
3. Add the operation to `src/empowsec/_operations.py`, the method to the sync and async resource
   classes in `src/empowsec/resources/`, and models to `src/empowsec/models.py`.
4. Add a case to `tests/operation_cases.py` (the request it must send, using the spec's examples).
5. Regenerate the method reference: `python tests/test_docs.py`.
6. Note the change in `CHANGELOG.md`.

## Pull requests

Keep them focused, describe the user-visible change, and make sure the checks pass. By contributing
you agree that your contribution is licensed under the [MIT License](LICENSE).

## Releasing (maintainers)

Releases are published to PyPI by `.github/workflows/publish.yml` with
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/) (no API token is stored anywhere).

One-time setup, by an owner of the PyPI account of EmpowSec Corporation:

1. On PyPI, open *Your projects > Publishing* and add a **pending trusted publisher** for the project
   `empowsec`: owner `empowsec`, repository `empowsec-python`, workflow `publish.yml`, environment
   `pypi`.
2. In the GitHub repository settings, create the environment `pypi` (optionally with required
   reviewers).

Each release:

1. Update `version` in `pyproject.toml` and `src/empowsec/_version.py`, and `CHANGELOG.md`.
2. Commit, then tag and push: `git tag v0.1.0 && git push origin v0.1.0`.
3. The workflow checks that the tag matches the version, runs the tests, builds, and uploads to PyPI.
