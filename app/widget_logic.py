from math import isqrt
import random
import re



def normalize_name(name: str) -> str:
    return re.sub(r'[^a-z0-9]', '', name.lower())


def contains_palindrome(name: str, min_length: int = 3) -> bool:
    normalized = normalize_name(name)
    length = len(normalized)
    for start in range(length):
        for end in range(start + min_length, length + 1):
            segment = normalized[start:end]
            if segment == segment[::-1]:
                return True
    return False



def is_prime(value: int) -> bool:
    if value <= 1:
        return False
    if value <= 3:
        return True
    if value % 2 == 0 or value % 3 == 0:
        return False
    limit = isqrt(value)
    factor = 5
    while factor <= limit:
        if value % factor == 0 or value % (factor + 2) == 0:
            return False
        factor += 6
    return True


def determine_outcome(name: str, complexity_score: int) -> bool:
    if contains_palindrome(name):
        return True

    if is_prime(complexity_score):
        return random.random() >= 0.15

    return random.random() < 0.8

