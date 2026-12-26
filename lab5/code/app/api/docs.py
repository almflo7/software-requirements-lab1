"""仅定制 /openapi.json，不参与请求校验、响应序列化或业务处理。"""
from .errors import ERRORS


def ref(name):
    return {"$ref": "#/components/schemas/" + name}


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def collection(name):
    return record(items={"type": "array", "items": ref(name)})


ID = {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$"}
PRICE = {"type": "integer", "minimum": 0, "maximum": 1000000,
         "description": "菜品单价，单位为分。接受 990 和 990.0，拒绝字符串、布尔值和非整数。"}
SCHEMAS = {
    "Ready": record(ready={"type": "boolean", "const": True},
                    contract={"type": "string", "const": "common-v1"},
                    project={"type": "string", "const": "food"},
                    initialized={"type": "boolean"}),
    "Account": record(id=ID, username={"type": "string", "pattern": "^[a-z][a-z0-9_.-]{2,31}$"},
                      displayName={"type": "string", "minLength": 1, "maxLength": 80},
                      role={"type": "string", "enum": ["admin", "customer"]},
                      status={"type": "string", "enum": ["active", "disabled"]}),
    "AccountList": collection("Account"),
    "LoginResult": record(accessToken={"type": "string", "description": "本次登录签发的独立令牌"},
                          tokenType={"type": "string", "const": "Bearer"}, user=ref("Account")),
    "ItemId": record(id=ID),
    "Item": record(id=ID, value=PRICE),
    "ItemList": collection("Item"),
    "CartId": record(cartId=ID),
    "CartLine": record(itemId=ID, quantity={"type": "integer", "minimum": 1}),
    "Cart": record(cartId=ID, items={"type": "array", "items": ref("CartLine")}),
    "Error": record(code={"type": "string"}, message={"type": "string", "minLength": 1}),
}

ADMIN = {"id": "u1", "username": "course_admin", "displayName": "课程业务管理员",
         "role": "admin", "status": "active"}
CUSTOMER = {"id": "u2", "username": "student01", "displayName": "测试顾客",
            "role": "customer", "status": "active"}
DISH = {"id": "I7", "value": 990}


def response(description, schema=None, **examples):
    result = {"description": description}
    if schema:
        result["content"] = {"application/json": {
            "schema": ref(schema) if isinstance(schema, str) else schema,
            "examples": {key: {"value": value} for key, value in examples.items()},
        }}
    return result


def failures(*codes):
    grouped = {}
    for code in codes:
        status, message = ERRORS[code]
        grouped.setdefault(str(status), {})[code] = {"code": code, "message": message}
    result = {}
    for status, examples in grouped.items():
        label = "；".join(f"{key}：{value['message']}" for key, value in examples.items())
        result[status] = response(label, "Error", **examples)
        if status == "401":
            challenge = 'CourseLogin realm="common-v1"' if "INVALID_CREDENTIALS" in examples else "Bearer"
            result[status]["headers"] = {"WWW-Authenticate": {
                "required": True, "schema": {"type": "string", "example": challenge}}}
    return result


BODY_ERRORS = ("INVALID_JSON", "UNSUPPORTED_MEDIA_TYPE", "INVALID_REQUEST")
AUTH = ("UNAUTHENTICATED",)
PROTECTED = (*AUTH, "FORBIDDEN")
ITEM_ERRORS = (*PROTECTED, "NOT_FOUND", "INVALID_REQUEST")


def describe(schema):
    components = schema["components"]
    models = components.setdefault("schemas", {})
    models.update(SCHEMAS)
    # 本服务使用统一的 code/message 错误格式。
    models.pop("HTTPValidationError", None)
    models.pop("ValidationError", None)
    components["securitySchemes"]["HTTPBearer"]["description"] = (
        "只粘贴令牌本身。初始化时使用 COURSE_BOOTSTRAP_TOKEN，"
        "其他受保护操作使用登录响应中的 accessToken。切换身份前先清除旧授权。"
    )
    schema["info"]["description"] = (
        "外卖点餐与配送 · common-v1。先检查就绪状态，再初始化管理员并登录。"
        "受保护操作依次验证令牌、检查权限、校验参数。示例编号须换成实际响应中的 id。"
    )

    def operation(method, path, title, description, status, success, errors, body=None):
        op = schema["paths"]["/v1" + path][method]
        op.update(summary=title, description=description,
                  responses={str(status): success, **failures(*errors)})
        if body is not None:
            media = op["requestBody"]["content"]["application/json"]
            media["example"] = body
            fields = media["schema"]["properties"]
            if "value" in fields:
                fields["value"] = PRICE
            if "password" in fields:
                fields["password"]["writeOnly"] = True
            if "displayName" in fields:
                fields["displayName"]["description"] = (
                    "省略时取用户名。禁止 ASCII 控制字符，不能只含半角空格。")
        for param in op.get("parameters", []):
            if param["name"] == "cartId":
                param["schema"] = ID
                param["description"] = "使用同一顾客调用 POST /v1/carts 返回的 cartId。"
            if param["name"] in ("id", "accountId"):
                param["schema"] = ID
                param["required"] = method != "get"
                param["description"] = (
                    "目标账号编号，取自账号列表。" if param["name"] == "accountId"
                    else "省略时查询列表，填写时查询详情。不能传空字符串。" if method == "get"
                    else "必填，使用新增菜品时返回的 id。")

    credentials = {"username": "course_admin", "password": "ExampleOnly_123"}
    operation("get", "/ready", "检查服务就绪状态", "无需登录。initialized 表示初始管理员是否已创建。",
              200, response("服务已就绪", "Ready",
                            空库={"ready": True, "contract": "common-v1", "project": "food",
                                "initialized": False},
                            已初始化={"ready": True, "contract": "common-v1", "project": "food",
                                  "initialized": True}), ("NOT_READY",))
    operation("post", "/bootstrap", "创建初始管理员",
              "仅限空库。使用初始化令牌授权。创建成功后需单独登录。",
              201, response("已创建初始管理员", "Account", 管理员=ADMIN),
              (*AUTH, "ALREADY_INITIALIZED", *BODY_ERRORS), credentials)
    operation("post", "/accounts", "注册顾客账号",
              "服务初始化后可匿名注册。不可自行指定 role 或 status。",
              201, response("顾客账号已创建", "Account", 顾客=CUSTOMER),
              ("NOT_INITIALIZED", "USERNAME_TAKEN", *BODY_ERRORS),
              {"username": "student01", "password": "ExampleOnly_456", "displayName": "测试顾客"})
    operation("post", "/auth/login", "登录并获取令牌",
              "每次登录签发独立令牌。将 accessToken 复制到 Authorize，截图时遮蔽令牌和密码。",
              200, response("登录成功", "LoginResult",
                            登录={"accessToken": "example_only_not_a_real_token",
                                "tokenType": "Bearer", "user": ADMIN}),
              ("INVALID_CREDENTIALS", *BODY_ERRORS), credentials)
    operation("get", "/me", "查询当前身份", "返回当前登录账号的五个公开字段。",
              200, response("当前账号", "Account", 顾客=CUSTOMER, 管理员=ADMIN), AUTH)
    operation("post", "/auth/logout", "退出当前会话", "只撤销本次请求使用的登录令牌。",
              204, response("已退出，无响应正文"), AUTH)
    operation("get", "/accounts", "查询账号列表", "管理员可查询所有公共账号，含停用账号，按编号升序。",
              200, response("账号列表", "AccountList", 列表={"items": [ADMIN, CUSTOMER]}), PROTECTED)
    operation("put", "/accounts/{accountId}/access", "调整账号角色和状态",
              "仅管理员。不可修改本人或初始管理员。角色或状态实际改变时撤销目标账号的全部令牌。",
              200, response("目标账号的当前信息", "Account", 已授权={**CUSTOMER, "role": "admin"}),
              (*PROTECTED, "NOT_FOUND", *BODY_ERRORS), {"role": "admin", "status": "active"})

    operation("post", "/item", "新增菜品", "仅管理员。只提交价格即可，店铺、名称、分类和库存由服务补齐。",
              201, response("菜品已创建", "ItemId", 新编号={"id": "I7"}),
              (*PROTECTED, *BODY_ERRORS), {"value": 990})
    operation("get", "/item", "查询菜品列表或详情", "顾客和管理员均可查询。仅接受一个可选的 id 参数。",
              200, response("无 id 时返回列表，有 id 时返回单条记录",
                            {"oneOf": [ref("ItemList"), ref("Item")]},
                            列表={"items": [DISH]}, 详情=DISH, 空列表={"items": []}), ITEM_ERRORS)
    operation("patch", "/item", "修改菜品价格", "仅管理员。保留菜品编号、店铺、名称、分类和库存。",
              200, response("菜品价格已更新", "Item", 改价={"id": "I7", "value": 1200}),
              (*PROTECTED, "NOT_FOUND", *BODY_ERRORS), {"value": 1200})
    operation("delete", "/item", "删除菜品", "仅管理员。删除后再次查询、修改或删除该记录均返回 404。",
              204, response("已删除，无响应正文"), ITEM_ERRORS)

    cart_errors = (*PROTECTED, "NOT_FOUND", "ITEM_UNAVAILABLE", *BODY_ERRORS)
    operation("post", "/carts", "获取或创建本店购物车",
              "仅顾客。itemId 取自菜品列表的 id。按菜品所属店铺查找本人的购物车，此操作不加入菜品。",
              200, response("同一顾客和店铺复用同一编号", "CartId", 购物车={"cartId": "C1"}),
              cart_errors, {"itemId": "I7"})
    operation("post", "/carts/{cartId}/items", "向购物车加入菜品",
              "仅限本人的购物车。quantity 为新增份数，响应为累计份数。超过可售库存时原数量不变。",
              200, response("返回该菜品的最新数量", "CartLine", 首次添加={"itemId": "I7", "quantity": 1}),
              (*cart_errors, "INSUFFICIENT_STOCK", "STORE_MISMATCH"), {"itemId": "I7", "quantity": 1})
    operation("get", "/carts/{cartId}", "查询本人购物车",
              "返回购物车编号及未删除菜品的数量。可用于确认改动或检查失败请求是否影响原数量。",
              200, response("购物车内容", "Cart",
                            空车={"cartId": "C1", "items": []},
                            已添加={"cartId": "C1", "items": [{"itemId": "I7", "quantity": 1}]}),
              ITEM_ERRORS)


def install_openapi(app):
    """保留 FastAPI 自动生成的路由和请求模型，仅补充文档元数据。"""
    generate = app.openapi

    def openapi():
        if app.openapi_schema is None:
            schema = generate()
            describe(schema)
        return app.openapi_schema

    app.openapi = openapi
