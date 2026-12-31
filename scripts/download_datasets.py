"""Fetch the openly licensed SMS Spam Collection; print instructions for gated datasets."""
import io
import urllib.request
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "datasets/raw"
SMS = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(SMS, timeout=60) as response:
            payload = response.read()
        (RAW / "SMSSpamCollection").write_bytes(zipfile.ZipFile(io.BytesIO(payload)).read("SMSSpamCollection"))
        print(f"SMS Spam Collection (CC BY 4.0) saved to {RAW}")
    except Exception as exc:
        print(f"Download failed ({exc}). Get it from https://archive.ics.uci.edu/dataset/228/sms+spam+collection")
    print("TwiBot-20/22, Cresci-2017 and Fakeddit need manual download or approval: see docs/datasets.md")
