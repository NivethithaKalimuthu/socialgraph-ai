"""Parse and validate uploads. JSON bundle, or ZIP with accounts.csv, posts.csv, interactions.csv."""
import csv
import io
import json
import zipfile

from pydantic import ValidationError

from ..schemas.schemas import Bundle

MAX_UNZIPPED = 100 * 1024 * 1024


def parse_upload(raw: bytes, filename: str, max_accounts: int) -> dict:
    if filename.lower().endswith(".zip"):
        data = _from_zip(raw)
    elif filename.lower().endswith(".json"):
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"not valid UTF-8 JSON: {exc}") from None
    else:
        raise ValueError("upload a .json bundle or a .zip of CSV files")
    try:
        bundle = Bundle.model_validate(data).model_dump()
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ValueError(f"invalid dataset at {'.'.join(map(str, first['loc']))}: {first['msg']}") from None
    if len(bundle["accounts"]) > max_accounts:
        raise ValueError(f"too many accounts (limit {max_accounts})")
    if len({a["id"] for a in bundle["accounts"]}) != len(bundle["accounts"]):
        raise ValueError("account ids must be unique")
    return bundle


def _from_zip(raw: bytes) -> dict:
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        raise ValueError("not a ZIP file") from None
    if sum(i.file_size for i in archive.infolist()) > MAX_UNZIPPED:
        raise ValueError("archive is too large when unpacked")
    data = {}
    for key in ("accounts", "posts", "interactions"):
        if f"{key}.csv" in archive.namelist():  # read in memory only; nothing is extracted to disk
            text = archive.read(f"{key}.csv").decode("utf-8-sig", errors="replace")
            data[key] = [{k: (v if v != "" else None) for k, v in row.items()} for row in csv.DictReader(io.StringIO(text))]
    if "accounts" not in data:
        raise ValueError("ZIP must contain accounts.csv")
    return data
