"""Refresh the complete Hillstrom snapshot locally or in an approved Snowflake account."""

import argparse
import os
from pathlib import Path
from uuid import uuid4

import pandas as pd

from src.data import ROOT, load_data

DATABASE = ROOT / "data" / "processed" / "campaigniq.duckdb"


def assignments(frame: pd.DataFrame) -> pd.DataFrame:
    """Number rows in the checksum-verified file. These IDs are not customer identifiers."""
    return frame.assign(assignment_id=range(1, len(frame) + 1))


def load_duckdb(frame: pd.DataFrame, path: Path = DATABASE) -> None:
    import duckdb

    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as connection:
        connection.register("incoming", assignments(frame))
        connection.execute("create schema if not exists campaigniq_raw")
        # One statement replaces the snapshot. Retrying cannot append a second copy.
        connection.execute(
            "create or replace table campaigniq_raw.hillstrom as select * from incoming"
        )


def load_snowflake(frame: pd.DataFrame) -> None:
    """Publish only after an upload to a session-scoped table has succeeded."""
    settings = {
        "account": "SNOWFLAKE_ACCOUNT",
        "user": "SNOWFLAKE_USER",
        "database": "SNOWFLAKE_DATABASE",
        "warehouse": "SNOWFLAKE_WAREHOUSE",
        "role": "SNOWFLAKE_ROLE",
        "private_key_file": "SNOWFLAKE_PRIVATE_KEY_PATH",
        "private_key_file_pwd": "DBT_ENV_SECRET_SNOWFLAKE_KEY_PASSPHRASE",
    }
    missing = [name for name in settings.values() if not os.getenv(name)]
    if missing:
        raise ValueError("Missing Snowflake settings: " + ", ".join(missing))

    import snowflake.connector
    from snowflake.connector.pandas_tools import write_pandas

    credentials = {key: os.environ[name] for key, name in settings.items()}
    temporary = "HILLSTROM_LOAD_" + uuid4().hex.upper()
    with snowflake.connector.connect(schema="CAMPAIGNIQ_RAW", **credentials) as connection:
        success, _, rows, _ = write_pandas(
            connection,
            assignments(frame).rename(columns=str.upper),
            temporary,
            auto_create_table=True,
            table_type="temporary",
        )
        if not success or rows != len(frame):
            raise RuntimeError("Incomplete Snowflake upload. The previous snapshot is unchanged.")
        with connection.cursor() as cursor:
            cursor.execute(
                "create or replace table campaigniq_raw.hillstrom copy grants "
                "as select * from identifier(%s)",
                (temporary,),
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snowflake", action="store_true", help="Use approved cloud resources.")
    args = parser.parse_args()
    frame = load_data()
    if args.snowflake:
        load_snowflake(frame)
        target = "Snowflake"
    else:
        load_duckdb(frame)
        target = "DuckDB"
    print(f"{target} refreshed campaigniq_raw.hillstrom with {len(frame):,} assignments.")


if __name__ == "__main__":
    main()
