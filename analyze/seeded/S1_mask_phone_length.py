"""ESBMC 输入：在 0 至 11 位的固定字符前缀上验证脱敏。"""


def mask_phone(phone: str) -> str:
    if len(phone) <= 7:
        return "****"
    return phone[:3] + "****" + phone[-4:]


length: int = nondet_int()
__ESBMC_assume(0 <= length <= 11)
phone: str = "12345678901"[:length]
masked: str = mask_phone(phone)
if length < 7:
    assert masked == "****"
else:
    assert len(masked) == 11
    assert masked[:3] == phone[:3]
    assert masked[-4:] == phone[-4:]
