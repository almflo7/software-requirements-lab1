"""ESBMC 输入：对非确定字符串核查手机号脱敏规则。"""


def mask_phone(phone: str) -> str:
    if len(phone) < 7:
        return "****"
    return phone[:3] + "****" + phone[-4:]


phone: str = input()
masked: str = mask_phone(phone)
if len(phone) < 7:
    assert masked == "****"
else:
    assert len(masked) == 11
    assert masked[:3] == phone[:3]
    assert masked[-4:] == phone[-4:]
