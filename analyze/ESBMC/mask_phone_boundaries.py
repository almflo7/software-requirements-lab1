"""ESBMC 输入：复制 app.access.mask_phone 并检查长度边界。"""


# 以下函数与 code/app/access.py:13-16 保持一致。
def mask_phone(phone: str) -> str:
    if len(phone) < 7:
        return "****"
    return phone[:3] + "****" + phone[-4:]


assert mask_phone("123456") == "****"
assert mask_phone("1234567") == "123****4567"
assert mask_phone("13800138000") == "138****8000"
