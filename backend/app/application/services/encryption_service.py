import base64
import hmac
import os
from hashlib import sha256

class EncryptionService:
    def __init__(self, secret: str) -> None:
        normalized_secret = secret.strip()
        if not normalized_secret:
            raise ValueError("Encryption secret is required")
        self._key = sha256(normalized_secret.encode("utf-8")).digest()

    def encrypt(self, plaintext: str) -> str:
        nonce = os.urandom(16)
        payload = plaintext.encode("utf-8")
        keystream = self._build_keystream(nonce, len(payload))
        ciphertext = bytes(value ^ mask for value, mask in zip(payload, keystream, strict=True))
        signature = hmac.new(self._key, nonce + ciphertext, sha256).digest()
        token = nonce + signature + ciphertext
        return base64.urlsafe_b64encode(token).decode("utf-8")

    def decrypt(self, token: str) -> str:
        raw_token = base64.urlsafe_b64decode(token.encode("utf-8"))
        if len(raw_token) < 48:
            raise ValueError("Encrypted token is invalid")
        nonce = raw_token[:16]
        signature = raw_token[16:48]
        ciphertext = raw_token[48:]
        expected_signature = hmac.new(self._key, nonce + ciphertext, sha256).digest()
        if not hmac.compare_digest(signature, expected_signature):
            raise ValueError("Encrypted token signature is invalid")
        keystream = self._build_keystream(nonce, len(ciphertext))
        plaintext = bytes(
            value ^ mask for value, mask in zip(ciphertext, keystream, strict=True)
        )
        return plaintext.decode("utf-8")

    def _build_keystream(self, nonce: bytes, length: int) -> bytes:
        stream = bytearray()
        counter = 0
        while len(stream) < length:
            block = hmac.new(
                self._key,
                nonce + counter.to_bytes(4, "big"),
                sha256,
            ).digest()
            stream.extend(block)
            counter += 1
        return bytes(stream[:length])
