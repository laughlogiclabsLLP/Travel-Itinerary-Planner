"""Password hashing using the argon2-cffi library."""

from argon2 import PasswordHasher

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
	"""Produce an Argon2 hash with a fresh library-generated salt."""
	return _hasher.hash(password)