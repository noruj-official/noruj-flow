from pathlib import Path
from xml.etree import ElementTree

from app.application.services.encryption_service import EncryptionService
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


class ConfigWriterService:
    def __init__(
        self,
        encryption_service: EncryptionService,
        output_path: Path,
    ) -> None:
        self._encryption_service = encryption_service
        self._output_path = output_path

    def write_postgres(self, settings: PostgresConnectionSettings) -> Path:
        root = ElementTree.Element("config")
        database = ElementTree.SubElement(root, "database", provider="postgres")
        ElementTree.SubElement(database, "host").text = settings.host
        ElementTree.SubElement(database, "port").text = str(settings.port)
        ElementTree.SubElement(database, "name").text = settings.database
        ElementTree.SubElement(database, "user").text = settings.user
        ElementTree.SubElement(
            database,
            "password",
            encrypted="true",
        ).text = self._encryption_service.encrypt(settings.password)
        ElementTree.SubElement(root, "onboarding_completed").text = "true"
        return self._write(root)

    def write_sqlite(self, settings: SqliteConnectionSettings) -> Path:
        root = ElementTree.Element("config")
        database = ElementTree.SubElement(root, "database", provider="sqlite")
        ElementTree.SubElement(
            database,
            "file_path",
            encrypted="true",
        ).text = self._encryption_service.encrypt(settings.file_path)
        ElementTree.SubElement(root, "onboarding_completed").text = "true"
        return self._write(root)

    def _write(self, root: ElementTree.Element) -> Path:
        self._output_path.parent.mkdir(parents=True, exist_ok=True)
        tree = ElementTree.ElementTree(root)
        ElementTree.indent(tree, space="  ")
        tree.write(self._output_path, encoding="utf-8", xml_declaration=True)
        return self._output_path
