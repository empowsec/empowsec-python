"""Files downloaded from the API, such as the file of an evidence export."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from dataclasses import dataclass, field
from typing import Optional, cast

import httpx

from .errors import ChecksumMismatchError
from .models import EvidenceExportBundle

__all__ = ["CHECKSUM_HEADER", "EvidenceExportFile"]

CHECKSUM_HEADER = "X-EmpowSec-Checksum-SHA256"
"""The response header carrying the SHA-256 (hex) of a downloaded file."""

_FILENAME = re.compile(r'filename\s*=\s*(?:"([^"]*)"|([^;\s]+))', re.IGNORECASE)
_SAFE_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


def _filename(content_disposition: Optional[str]) -> Optional[str]:
    """The file name of a ``Content-Disposition`` header, when it is a plain, safe base name."""
    match = _FILENAME.search(content_disposition or "")
    if match is None:
        return None
    name = match.group(1) if match.group(1) is not None else match.group(2)
    return name if _SAFE_FILENAME.match(name) and name not in (".", "..") else None


def _checksum(value: Optional[str]) -> Optional[str]:
    if value is None or not value.strip():
        return None
    return value.strip().lower()


@dataclass(frozen=True)
class EvidenceExportFile:
    """The file of an evidence export, as returned by ``client.governance.exports.download()``.

    The download does not check the file by itself: call :meth:`verify` before you hand the file on.

    Example::

        file = client.governance.exports.download(16)
        file.verify()  # raises ChecksumMismatchError when the bytes do not match
        with open(file.filename or "evidence-export.json", "wb") as handle:
            handle.write(file.content)
    """

    export_id: int
    """The ID of the export."""
    content: bytes = field(repr=False)
    """The file exactly as received (after any gzip or brotli decoding), byte for byte."""
    filename: Optional[str]
    """The file name of ``Content-Disposition`` (``empowsec-evidence-export-{id}-{YYYY-MM-DD}.json``),
    or ``None`` when the header is missing or the name is not a plain file name."""
    checksum_sha256: Optional[str]
    """The ``X-EmpowSec-Checksum-SHA256`` header (lower-case hex): the SHA-256 the file must have, the same
    value as ``checksum_sha256`` in the export list. ``None`` when the header was missing."""
    content_type: Optional[str] = None
    """The ``Content-Type`` header."""

    @classmethod
    def from_response(cls, export_id: int, response: httpx.Response) -> EvidenceExportFile:
        """Build the file from the answer of ``companyDownloadEvidenceExport``."""
        return cls(
            export_id=export_id,
            content=response.content,
            filename=_filename(response.headers.get("content-disposition")),
            checksum_sha256=_checksum(response.headers.get(CHECKSUM_HEADER)),
            content_type=response.headers.get("content-type"),
        )

    @property
    def sha256(self) -> str:
        """The SHA-256 (lower-case hex) of :attr:`content`."""
        return hashlib.sha256(self.content).hexdigest()

    def verify(self, expected: Optional[str] = None) -> str:
        """Check the SHA-256 of :attr:`content` and return it.

        The content is compared with :attr:`checksum_sha256` (the response header) and, when you pass it,
        with ``expected`` as well, for example the ``checksum_sha256`` of the export in
        ``client.governance.exports.list()``. Comparison ignores case.

        Raises:
            ChecksumMismatchError: The content does not match a checksum, a checksum is not 64 hex
                characters, or there was nothing to compare with (no header and no ``expected``).
        """
        actual = self.sha256
        candidates = [value for value in (self.checksum_sha256, _checksum(expected)) if value is not None]
        if not candidates:
            raise ChecksumMismatchError(
                f"Evidence export {self.export_id}: the answer carried no {CHECKSUM_HEADER} header and no "
                "expected checksum was given, so the file cannot be verified.",
                expected=None,
                actual=actual,
            )
        for candidate in candidates:
            if not _SHA256_HEX.match(candidate) or not hmac.compare_digest(candidate, actual):
                raise ChecksumMismatchError(
                    f"Evidence export {self.export_id}: SHA-256 of the file is {actual}, expected {candidate}. "
                    "Do not use this file; download it again.",
                    expected=candidate,
                    actual=actual,
                )
        return actual

    def json(self) -> EvidenceExportBundle:
        """The file parsed as JSON (an evidence bundle)."""
        return cast(EvidenceExportBundle, json.loads(self.content))
