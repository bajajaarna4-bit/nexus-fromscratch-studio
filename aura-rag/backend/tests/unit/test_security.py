from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hashing():
    raw_pass = "CosmicPassword123!"
    hashed = hash_password(raw_pass)
    
    assert hashed != raw_pass
    assert hashed.startswith("$2b$")
    assert verify_password(raw_pass, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


def test_jwt_access_token_creation_and_decoding():
    data = {"sub": "user-uuid-123", "role": "admin", "email": "cosmic@aurarag.io"}
    token = create_access_token(data)
    
    assert isinstance(token, str)
    assert len(token) > 20
    
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-uuid-123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"
    assert "exp" in payload


def test_jwt_refresh_token():
    data = {"sub": "user-uuid-456"}
    refresh_token = create_refresh_token(data)
    
    payload = decode_token(refresh_token)
    assert payload is not None
    assert payload["sub"] == "user-uuid-456"
    assert payload["type"] == "refresh"


def test_invalid_token_decoding():
    assert decode_token("invalid.jwt.token") is None
