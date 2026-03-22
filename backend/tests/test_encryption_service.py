import unittest

from app.application.services.encryption_service import EncryptionService


class EncryptionServiceTests(unittest.TestCase):
    def test_encrypt_and_decrypt_round_trip(self) -> None:
        service = EncryptionService("secret-value")
        token = service.encrypt("sensitive")
        plaintext = service.decrypt(token)
        self.assertEqual(plaintext, "sensitive")

    def test_decrypt_rejects_tampered_signature(self) -> None:
        service = EncryptionService("secret-value")
        token = service.encrypt("sensitive")
        tampered_token = token[:-2] + ("AA" if token[-2:] != "AA" else "BB")
        with self.assertRaises(ValueError):
            service.decrypt(tampered_token)


if __name__ == "__main__":
    unittest.main()
