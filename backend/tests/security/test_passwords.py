from app.security.passwords import hash_password, verify_password


def test_hashes_and_verifies_password() -> None:
    password_hash = hash_password("correct-horse-battery-staple")

    assert password_hash != "correct-horse-battery-staple"
    assert verify_password("correct-horse-battery-staple", password_hash)
    assert not verify_password("incorrect-password", password_hash)
