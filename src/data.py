"""Read the verified public experiment. Download it only on an explicit request."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "raw" / "marketing.csv"
FILENAME = "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"
SOURCES = (
    "https://www.minethatdata.com/" + FILENAME,
    "https://raw.githubusercontent.com/W-Tran/uplift-modelling/master/data/hillstrom/" + FILENAME,
)
# TensorFlow Datasets publishes this digest for the original Windows line endings.
CHECKSUM = "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece"
COLUMNS = [
    "recency", "history_segment", "history", "mens", "womens", "zip_code",
    "newbie", "channel", "segment", "visit", "conversion", "spend",
]
CONTROL = "No E-Mail"
EMAILS = ("Mens E-Mail", "Womens E-Mail")


def verify(content: bytes) -> None:
    """Accept either common line ending, but reject edits to the observations."""
    normalized = content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if sha256(normalized).hexdigest() != CHECKSUM:
        raise ValueError("File does not match the published Hillstrom CSV checksum.")


def download(path: Path = CSV) -> None:
    """Keep existing data intact, including a file the user needs to inspect."""
    if path.exists():
        verify(path.read_bytes())
        return

    errors = []
    for url in SOURCES:
        try:
            with urlopen(url, timeout=20) as response:
                content = response.read(5_000_000)
            verify(content)
        except (URLError, OSError, ValueError) as error:
            errors.append(f"{url} — {error}")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as output:
            output.write(content)
        return
    raise RuntimeError("No verified download available.\n" + "\n".join(errors))


def load_data(path=None) -> pd.DataFrame:
    """Return one row per assignment, including identical customer profiles."""
    source = Path(path) if path is not None else CSV
    if not source.is_file():
        raise FileNotFoundError("Missing Hillstrom CSV. Run python -m src.data --download.")
    content = source.read_bytes()
    verify(content)
    data = pd.read_csv(BytesIO(content))
    if len(data) != 64_000 or data.columns.tolist() != COLUMNS:
        raise ValueError("CSV dimensions or header differ from the Hillstrom experiment.")
    if data.isna().any().any() or set(data["segment"]) != {CONTROL, *EMAILS}:
        raise ValueError("Check the missing values and experiment assignments.")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Fetch the CSV if absent.")
    if parser.parse_args().download:
        download()
    frame = load_data()
    print(f"Verified {len(frame):,} assignments across {frame.segment.nunique()} groups.")
