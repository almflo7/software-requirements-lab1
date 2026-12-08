"""Seeded S1: verify the seven-character masking boundary."""


def mask_phone(phone: str) -> str:
    if len(phone) <= 7:
        return "****"
    return phone[:3] + "****" + phone[-4:]


assert mask_phone("1234567") == "123****4567"
