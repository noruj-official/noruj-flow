from pathlib import Path
from xml.etree import ElementTree


class ConfigReaderService:
    def __init__(self, config_path: Path) -> None:
        self._config_path = config_path

    def is_onboarding_completed(self) -> bool:
        if not self._config_path.exists():
            return False
        root = ElementTree.parse(self._config_path).getroot()
        onboarding_completed = root.find("onboarding_completed")
        if onboarding_completed is None or onboarding_completed.text is None:
            return False
        return onboarding_completed.text.strip().lower() == "true"
