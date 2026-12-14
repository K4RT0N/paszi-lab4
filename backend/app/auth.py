import os

from argon2 import PasswordHasher, Type

if os.getenv("HASH_SCHEME", "argon2id") != "argon2id":
    raise ValueError("Поддерживается HASH_SCHEME=argon2id")

hasher = PasswordHasher(
    time_cost=int(os.getenv("ARGON2_TIME_COST", "3")),
    memory_cost=int(os.getenv("ARGON2_MEMORY_COST", "65536")),
    parallelism=int(os.getenv("ARGON2_PARALLELISM", "4")),
    type=Type.ID,
)
