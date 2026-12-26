"""顾客购物车。加入时校验累计数量，库存仍由原有下单流程扣减。"""
from fastapi import APIRouter, Depends, Request

from app.catalog import get_or_create_cart, save_cart_quantity
from .auth import Bearer, authorized
from .errors import APIError
from .schemas import CartAddition, CartRequest, body_docs, identifier, parse, raw_body

router = APIRouter(prefix="/v1", tags=["购物车"])


def available_dish(db, item_id):
    item = db.execute(
        """SELECT m.store_id, m.price_cents, m.available_quantity, m.status,
                  s.status AS store_status
           FROM current_menu_items m JOIN stores s ON s.id=m.store_id
           WHERE m.id=?""", (item_id,),
    ).fetchone()
    if not item:
        raise APIError("NOT_FOUND")
    if item["status"] != "listed" or item["store_status"] != "open":
        raise APIError("ITEM_UNAVAILABLE")
    return item


def owned_cart(db, cart_id, customer_id):
    cart = db.execute("SELECT customer_id,store_id FROM carts WHERE id=?",
                      (identifier(cart_id),)).fetchone()
    if not cart:
        raise APIError("NOT_FOUND")
    if cart["customer_id"] != customer_id:
        raise APIError("FORBIDDEN")
    return cart


@router.post("/carts", openapi_extra=body_docs(CartRequest))
def open_cart(request: Request, token: Bearer, raw: bytes = Depends(raw_body)):
    with authorized(token, "cart.open", write=True) as (db, actor):
        data = parse(request, raw, CartRequest)
        dish = available_dish(db, data.itemId)
        return {"cartId": get_or_create_cart(db, actor["id"], dish["store_id"])}


@router.get("/carts/{cartId}")
def read_cart(cartId: str, token: Bearer):
    with authorized(token, "cart.read") as (db, actor):
        owned_cart(db, cartId, actor["id"])
        rows = db.execute(
            """SELECT ci.item_id AS itemId, ci.quantity FROM cart_items ci
               JOIN current_menu_items m ON m.id=ci.item_id
               WHERE ci.cart_id=? ORDER BY ci.item_id""", (cartId,),
        )
        return {"cartId": cartId, "items": [dict(row) for row in rows]}


@router.post("/carts/{cartId}/items", openapi_extra=body_docs(CartAddition))
def add_item(cartId: str, request: Request, token: Bearer, raw: bytes = Depends(raw_body)):
    # BEGIN IMMEDIATE 覆盖读取、累计、库存检查和写入，防止并发请求覆盖彼此。
    with authorized(token, "cart.add", write=True) as (db, actor):
        cart = owned_cart(db, cartId, actor["id"])
        data = parse(request, raw, CartAddition)
        dish = available_dish(db, data.itemId)
        if cart["store_id"] != dish["store_id"]:
            raise APIError("STORE_MISMATCH")
        line = db.execute("SELECT quantity FROM cart_items WHERE cart_id=? AND item_id=?",
                          (cartId, data.itemId)).fetchone()
        total = (line["quantity"] if line else 0) + data.quantity
        if total > dish["available_quantity"]:
            raise APIError("INSUFFICIENT_STOCK")
        save_cart_quantity(db, actor["id"], cartId, data.itemId, total, dish["price_cents"])
        return {"itemId": data.itemId, "quantity": total}
