import tempfile
import unittest
from pathlib import Path

from app.application.services.config_reader_service import ConfigReaderService


class ConfigReaderServiceTests(unittest.TestCase):
    def test_returns_false_when_config_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "missing.xml"
            service = ConfigReaderService(config_path)
            self.assertFalse(service.is_onboarding_completed())

    def test_returns_true_when_onboarding_completed_flag_is_true(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.xml"
            config_path.write_text(
                """<?xml version="1.0" encoding="utf-8"?>
<config>
  <database provider="sqlite" />
  <onboarding_completed>true</onboarding_completed>
</config>
""",
                encoding="utf-8",
            )
            service = ConfigReaderService(config_path)
            self.assertTrue(service.is_onboarding_completed())

    def test_returns_false_when_onboarding_completed_flag_is_absent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.xml"
            config_path.write_text(
                """<?xml version="1.0" encoding="utf-8"?>
<config>
  <database provider="sqlite" />
</config>
""",
                encoding="utf-8",
            )
            service = ConfigReaderService(config_path)
            self.assertFalse(service.is_onboarding_completed())


if __name__ == "__main__":
    unittest.main()
