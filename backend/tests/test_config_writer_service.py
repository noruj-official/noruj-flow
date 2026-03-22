import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from app.application.services.config_writer_service import ConfigWriterService
from app.application.services.encryption_service import EncryptionService
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


class ConfigWriterServiceTests(unittest.TestCase):
    def test_postgres_config_contains_encrypted_password(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "config.xml"
            service = ConfigWriterService(
                encryption_service=EncryptionService("task7-secret"),
                output_path=output_path,
            )
            settings = PostgresConnectionSettings(
                host="localhost",
                port=5432,
                database="noruj",
                user="admin",
                password="plain-password",
            )
            service.write_postgres(settings)
            root = ElementTree.parse(output_path).getroot()
            database = root.find("database")
            self.assertIsNotNone(database)
            self.assertEqual(database.get("provider"), "postgres")
            password_element = database.find("password")
            self.assertIsNotNone(password_element)
            self.assertEqual(password_element.get("encrypted"), "true")
            self.assertNotEqual(password_element.text, settings.password)
            onboarding_completed_element = root.find("onboarding_completed")
            self.assertIsNotNone(onboarding_completed_element)
            self.assertEqual(onboarding_completed_element.text, "true")

    def test_sqlite_config_contains_encrypted_file_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "config.xml"
            service = ConfigWriterService(
                encryption_service=EncryptionService("task7-secret"),
                output_path=output_path,
            )
            settings = SqliteConnectionSettings(file_path="./tmp/noruj-flow.db")
            service.write_sqlite(settings)
            root = ElementTree.parse(output_path).getroot()
            database = root.find("database")
            self.assertIsNotNone(database)
            self.assertEqual(database.get("provider"), "sqlite")
            file_path_element = database.find("file_path")
            self.assertIsNotNone(file_path_element)
            self.assertEqual(file_path_element.get("encrypted"), "true")
            self.assertNotEqual(file_path_element.text, settings.file_path)
            onboarding_completed_element = root.find("onboarding_completed")
            self.assertIsNotNone(onboarding_completed_element)
            self.assertEqual(onboarding_completed_element.text, "true")


if __name__ == "__main__":
    unittest.main()
