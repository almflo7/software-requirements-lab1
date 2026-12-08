"""Seeded S1: a normal telephone number must be masked in a list."""


def mask_phone(phone: str) -> str:
    if len(phone) < 7:
        return "****"
    return phone


assert mask_phone("13812345678") == "138****5678"
