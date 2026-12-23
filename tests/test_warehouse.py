"""Exercise snapshot replacement without a real dataset or cloud account."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

from src.warehouse import load_duckdb, load_snowflake


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        # Two customers can have the same observed attributes.
        self.frame = pd.DataFrame({"visit": [0, 0], "spend": [0.0, 0.0]})

    @unittest.skipUnless(find_spec("duckdb"), "Requires warehouse/requirements.txt")
    def test_reloading_preserves_identical_assignments_once_each(self):
        import duckdb

        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.duckdb"
            load_duckdb(self.frame, path)
            load_duckdb(self.frame, path)
            with duckdb.connect(str(path), read_only=True) as connection:
                rows = connection.execute(
                    "select assignment_id, spend from campaigniq_raw.hillstrom order by assignment_id"
                ).fetchall()
            self.assertEqual(rows, [(1, 0.0), (2, 0.0)])

    @patch.dict("os.environ", {}, clear=True)
    def test_cloud_requires_explicit_settings(self):
        with self.assertRaisesRegex(ValueError, "SNOWFLAKE_ACCOUNT"):
            load_snowflake(self.frame)

    @unittest.skipUnless(find_spec("snowflake"), "Requires warehouse/requirements-snowflake.txt")
    @patch("snowflake.connector.connect")
    @patch("snowflake.connector.pandas_tools.write_pandas")
    def test_publish_only_after_a_complete_upload(self, write, connect):
        names = [
            "SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_DATABASE",
            "SNOWFLAKE_WAREHOUSE", "SNOWFLAKE_ROLE", "SNOWFLAKE_PRIVATE_KEY_PATH",
            "DBT_ENV_SECRET_SNOWFLAKE_KEY_PASSPHRASE",
        ]
        connection = connect.return_value.__enter__.return_value
        sql = connection.cursor.return_value.__enter__.return_value.execute
        with patch.dict("os.environ", dict.fromkeys(names, "mock")):
            write.return_value = (True, 1, 1, [])
            with self.assertRaisesRegex(RuntimeError, "Incomplete"):
                load_snowflake(self.frame)
            sql.assert_not_called()

            write.return_value = (True, 1, 2, [])
            load_snowflake(self.frame)
            self.assertEqual(write.call_args.kwargs["table_type"], "temporary")
            self.assertEqual(write.call_args.args[1]["ASSIGNMENT_ID"].tolist(), [1, 2])
            sql.assert_called_once()
            self.assertEqual(sql.call_args.args[1], (write.call_args.args[2],))
