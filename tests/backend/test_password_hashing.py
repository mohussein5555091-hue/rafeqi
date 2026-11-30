"""Passwords are hashed with argon2id in ONE lane (parallelism=1). With the library default (4 lanes) argon2's C code
starts its own threads for every hash; on Windows, a few sign-ups at the same moment deadlocked with the server
starting a worker thread, and the whole API froze until the clients went away (found 2026-11-30 with thread dumps of
the e2e server: three threads stuck in argon2 hash_secret, the event loop stuck in Thread.start)."""

import threading

from argon2 import PasswordHasher

from app.security import hash_password, verify_password


def test_one_lane_and_the_strong_default_costs():
    h = hash_password("password123")
    assert h.startswith("$argon2id$") and ",p=1$" in h
    assert "m=65536,t=3," in h  # memory and time stay at the library's recommended values
    assert verify_password(h, "password123") and not verify_password(h, "password124")


def test_passwords_hashed_before_the_change_still_work():
    old = PasswordHasher(parallelism=4).hash("password123")  # what accounts made before 2026-11-30 have
    assert verify_password(old, "password123") and not verify_password(old, "wrong-password1")


def test_many_sign_ups_at_once_while_threads_start():
    """What froze the server: hashes in parallel while new threads keep starting. Must finish, and quickly."""
    results, errors = [], []

    def work(i: int):
        try:
            results.append(verify_password(hash_password(f"password{i}"), f"password{i}"))
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)
    assert not any(t.is_alive() for t in threads), "hashing hung"
    assert not errors and results == [True] * 12
