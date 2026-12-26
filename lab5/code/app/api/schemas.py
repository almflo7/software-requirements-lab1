import json
import re
from decimal import Decimal, InvalidOperation
from email.message import Message
from typing import Literal

from fastapi import Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from .errors import APIError


class Payload(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Credentials(Payload):
    username: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,31}$")
    password: str = Field(min_length=8, max_length=128, json_schema_extra={"format": "password"})


class Registration(Credentials):
    displayName: str = Field(default_factory=str, min_length=1, max_length=80)

    @field_validator("displayName")
    @classmethod
    def valid_name(cls, value):
        if not value.strip(" ") or re.search(r"[\x00-\x1f\x7f]", value):
            raise ValueError("显示名无效")
        return value


class Access(Payload):
    role: Literal["admin", "customer"]
    status: Literal["active", "disabled"]


class CartRequest(Payload):
    itemId: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class CartAddition(CartRequest):
    quantity: int = Field(gt=0, description="本次增加的份数，必须为正整数")

    @field_validator("quantity", mode="before")
    @classmethod
    def positive_units(cls, value):
        # parse() 使用 Decimal 读取 JSON 数字，限制到 SQLite 整数范围再转换。
        if (isinstance(value, Decimal) and 0 < value <= 2**63 - 1
                and value == value.to_integral_value()):
            return int(value)
        return value


class Price(Payload):
    value: int = Field(ge=0, le=1_000_000)

    @field_validator("value", mode="before")
    @classmethod
    def whole_cents(cls, value):
        if isinstance(value, Decimal) and 0 <= value <= 1_000_000 and value == value.to_integral_value():
            return int(value)
        return value


def reject_constant(value):
    raise ValueError("不是 JSON 数字")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("字段重复")
    return obj


async def raw_body(request: Request):
    # 仅读取字节，等身份与权限检查完成后再解析 JSON。
    return await request.body()


def parse(request, raw, model):
    media = Message()
    media["content-type"] = request.headers.get("content-type", "")
    if media.get_content_type() != "application/json" or media.get_content_charset("utf-8") != "utf-8":
        raise APIError("UNSUPPORTED_MEDIA_TYPE")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                         parse_float=Decimal, parse_int=Decimal, parse_constant=reject_constant)
    except (ValueError, InvalidOperation, RecursionError):
        raise APIError("INVALID_JSON") from None
    try:
        return model.model_validate(obj)
    except (ValidationError, UnicodeError):
        raise APIError("INVALID_REQUEST") from None


def body_docs(model):
    return {"requestBody": {"required": True, "content": {
        "application/json": {"schema": model.model_json_schema()}
    }}}


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise APIError("INVALID_REQUEST")
    return value
