"""Capture the exact meter data used by a load study, or read its saved copy."""

import re
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import ClassVar


@dataclass
class MeterCsvCapture:
    filename: ClassVar[str] = "meter-source.csv"
    digest_key: ClassVar[str] = "csv_sha256"

    input_file: Path
    expected_digest: str | None = None
    data: bytes | None = field(default=None, init=False, repr=False)

    @classmethod
    def for_request(cls, input_file: str, inputs: object) -> "MeterCsvCapture":
        """Separate the packet's CSV fingerprint from the calculator's inputs."""
        expected = None
        if isinstance(inputs, dict) and cls.digest_key in inputs:
            expected = inputs.pop(cls.digest_key)
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise ValueError("The saved load study has an invalid CSV fingerprint. Use the original input.json.")
        return cls(Path(input_file), expected)

    def read_saved(self) -> bytes:
        saved = self.input_file.with_name(self.filename)
        try:
            if saved.is_symlink() or not saved.is_file():
                raise OSError("Missing regular file")
            data = saved.read_bytes()
        except OSError as exc:
            raise ValueError(f"Cannot read the saved meter CSV. Restore {self.filename} beside input.json.") from exc
        if sha256(data).hexdigest() != self.expected_digest:
            raise ValueError(f"The saved {self.filename} does not match the study's CSV fingerprint. "
                             "Restore the original saved copy before replaying this study.")
        return data
