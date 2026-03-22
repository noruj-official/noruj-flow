import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ExportOpenApiScriptTests(unittest.TestCase):
    def test_script_exports_onboarding_paths_and_schemas(self) -> None:
        backend_root = Path(__file__).resolve().parents[1]
        script_path = backend_root / "scripts" / "export_openapi.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "openapi.json"
            subprocess.run(
                [sys.executable, str(script_path), str(output_path)],
                cwd=backend_root,
                check=True,
            )
            schema = json.loads(output_path.read_text(encoding="utf-8"))
        self.assertIn("/api/onboarding/database/test-connection", schema["paths"])
        self.assertIn("/api/onboarding/complete", schema["paths"])
        self.assertIn("/api/onboarding/status", schema["paths"])
        self.assertIn("/api/onboarding/repository/register", schema["paths"])
        self.assertIn("/api/onboarding/repository/services", schema["paths"])
        self.assertIn("/api/onboarding/repository/open", schema["paths"])
        schemas = schema["components"]["schemas"]
        self.assertIn("DatabaseConnectionTestRequest", schemas)
        self.assertIn("OnboardingCompletionRequest", schemas)
        self.assertIn("OnboardingStatusResponse", schemas)
        self.assertIn("RepositoryRegistrationRequest", schemas)
        self.assertIn("RepositoryRegistrationResponse", schemas)
        self.assertIn("RepositoryServiceListResponse", schemas)
        self.assertIn("RepositoryOpenRequest", schemas)


if __name__ == "__main__":
    unittest.main()
