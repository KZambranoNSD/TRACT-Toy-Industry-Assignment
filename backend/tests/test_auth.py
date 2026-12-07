from app.auth import hash_password, verify_password


def test_hash_and_verify_round_trip():
    stored = hash_password("correct horse")

    assert stored.startswith("scrypt$")
    assert "correct horse" not in stored
    assert verify_password("correct horse", stored)


def test_wrong_password_fails():
    assert not verify_password("wrong", hash_password("correct horse"))


def test_same_password_gets_a_different_salt():
    assert hash_password("correct horse") != hash_password("correct horse")


def test_malformed_stored_hash_fails():
    assert not verify_password("anything", "not-a-hash")
    assert not verify_password("anything", "bcrypt$1$2$3$00$00")
