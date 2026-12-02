from __future__ import annotations

import base64
import hashlib
import os
import secrets
from typing import Optional, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def hash_password(password: str) -> str:
    """Hash password using PBKDF2-HMAC-SHA256 with 600,000 iterations (OWASP standard).

    Embeds $pbkdf2-sha256$ algorithm tag for transparent migration.
    """
    salt = secrets.token_bytes(16)
    iterations = 600_000
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    b64_salt = base64.b64encode(salt).decode("ascii")
    b64_hash = base64.b64encode(derived).decode("ascii")
    return f"$pbkdf2-sha256$i={iterations}${b64_salt}${b64_hash}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hashed string."""
    try:
        if hashed_password.startswith("$pbkdf2-sha256$"):
            parts = hashed_password.split("$")
            # parts: ['', 'pbkdf2-sha256', 'i=600000', 'salt', 'hash']
            iterations = int(parts[2].split("=")[1])
            salt = base64.b64decode(parts[3].encode("ascii"))
            expected_hash = base64.b64decode(parts[4].encode("ascii"))
            computed = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
            return secrets.compare_digest(computed, expected_hash)
        elif hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
            import bcrypt
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        else:
            # Fallback simple sha256 check
            computed = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()
            return secrets.compare_digest(computed, hashed_password)
    except Exception:
        return False


# =====================================================================
# Envelope Encryption (AES-256-GCM)
# =====================================================================

class EnvelopeEncryptionVault:
    def __init__(self, master_key_hex: str) -> None:
        self.master_key = bytes.fromhex(master_key_hex[:64])
        if len(self.master_key) != 32:
            self.master_key = hashlib.sha256(master_key_hex.encode("utf-8")).digest()
        self.kek_cipher = AESGCM(self.master_key)

    def encrypt_secret(self, plaintext: str) -> Tuple[str, str, str]:
        """Encrypts a secret using envelope encryption.

        Generates an ephemeral Data Encryption Key (DEK), encrypts the plaintext with DEK,
        then encrypts the DEK with the Key Encryption Key (KEK / Master Key).
        Returns: (encrypted_dek_b64, encrypted_value_b64, nonce_b64)
        """
        dek = AESGCM.generate_key(bit_length=256)
        dek_cipher = AESGCM(dek)

        nonce = secrets.token_bytes(12)
        plaintext_bytes = plaintext.encode("utf-8")
        ciphertext = dek_cipher.encrypt(nonce, plaintext_bytes, None)

        kek_nonce = secrets.token_bytes(12)
        encrypted_dek = self.kek_cipher.encrypt(kek_nonce, dek, None)

        # Store kek_nonce prepended to encrypted_dek
        stored_dek = kek_nonce + encrypted_dek

        return (
            base64.b64encode(stored_dek).decode("ascii"),
            base64.b64encode(ciphertext).decode("ascii"),
            base64.b64encode(nonce).decode("ascii"),
        )

    def decrypt_secret(self, encrypted_dek_b64: str, encrypted_value_b64: str, nonce_b64: str) -> str:
        """Decrypts a secret by unwrapping the DEK using Master KEK, then decrypting the value."""
        stored_dek = base64.b64decode(encrypted_dek_b64.encode("ascii"))
        kek_nonce = stored_dek[:12]
        encrypted_dek = stored_dek[12:]
        dek = self.kek_cipher.decrypt(kek_nonce, encrypted_dek, None)

        dek_cipher = AESGCM(dek)
        nonce = base64.b64decode(nonce_b64.encode("ascii"))
        ciphertext = base64.b64decode(encrypted_value_b64.encode("ascii"))
        plaintext_bytes = dek_cipher.decrypt(nonce, ciphertext, None)
        return plaintext_bytes.decode("utf-8")
