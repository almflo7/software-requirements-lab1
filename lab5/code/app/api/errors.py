from fastapi.responses import JSONResponse

ERRORS = {
    "INVALID_JSON": (400, "JSON 格式错误或字段重复"),
    "INVALID_CREDENTIALS": (401, "用户名或密码错误，或账号已停用"),
    "UNAUTHENTICATED": (401, "缺少有效令牌"),
    "FORBIDDEN": (403, "无权执行此操作"),
    "NOT_FOUND": (404, "记录不存在"),
    "ALREADY_INITIALIZED": (409, "已完成初始化或已有账号"),
    "NOT_INITIALIZED": (409, "请先初始化管理员"),
    "USERNAME_TAKEN": (409, "用户名已被占用"),
    "INSUFFICIENT_STOCK": (409, "购物车中的总数量将超过可售库存"),
    "ITEM_UNAVAILABLE": (409, "菜品未上架或店铺未营业"),
    "STORE_MISMATCH": (409, "菜品与购物车不属于同一家店铺"),
    "UNSUPPORTED_MEDIA_TYPE": (415, "请使用 UTF-8 application/json"),
    "INVALID_REQUEST": (422, "请求参数、字段或取值不符合约定"),
    "NOT_READY": (503, "数据存储尚未就绪"),
}


class APIError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


async def error_response(request, exc):
    status, message = ERRORS[exc.code]
    headers = {}
    if status == 401:
        headers["WWW-Authenticate"] = (
            'CourseLogin realm="common-v1"' if exc.code == "INVALID_CREDENTIALS" else "Bearer"
        )
    return JSONResponse({"code": exc.code, "message": message}, status, headers=headers)
