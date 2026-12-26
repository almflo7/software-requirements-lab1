from fastapi import APIRouter, Depends, Query, Request, Response

from app.audit import write_audit_log
from .auth import Bearer, authorized
from .errors import APIError
from .schemas import Price, body_docs, identifier, parse, raw_body
from .services import create_dish, find_dish

router = APIRouter(prefix="/v1", tags=["菜品"])


def query_id(request, *, optional=False):
    pairs = request.query_params.multi_items()
    if not pairs and optional:
        return None
    if len(pairs) != 1 or pairs[0][0] != "id":
        raise APIError("INVALID_REQUEST")
    return identifier(pairs[0][1])


@router.post("/item", status_code=201, openapi_extra=body_docs(Price))
def create(request: Request, token: Bearer, raw: bytes = Depends(raw_body)):
    with authorized(token, "item.create", write=True) as (db, actor):
        if request.query_params:
            raise APIError("INVALID_REQUEST")
        data = parse(request, raw, Price)
        return {"id": create_dish(db, actor["id"], data.value)}


@router.get("/item")
def read(request: Request, token: Bearer, item_id: str | None = Query(None, alias="id")):
    with authorized(token, "item.read") as (db, _):
        query_id(request, optional=True)
        if item_id is None:
            rows = db.execute("SELECT id,price_cents AS value FROM current_menu_items ORDER BY id")
            return {"items": [dict(row) for row in rows]}
        row = find_dish(db, item_id)
        return {"id": row["id"], "value": row["price_cents"]}


@router.patch("/item", openapi_extra=body_docs(Price))
def update(request: Request, token: Bearer, item_id: str | None = Query(None, alias="id"),
           raw: bytes = Depends(raw_body)):
    with authorized(token, "item.update", write=True) as (db, actor):
        item_id = query_id(request)
        data = parse(request, raw, Price)
        row = find_dish(db, item_id)
        db.execute("UPDATE menu_items SET price_cents=? WHERE id=?", (data.value, item_id))
        write_audit_log(db, actor["id"], None, "update_menu_item", "success",
                        item_id, store_id=row["store_id"])
        return {"id": item_id, "value": data.value}


@router.delete("/item", status_code=204, response_class=Response)
def delete(request: Request, token: Bearer, item_id: str | None = Query(None, alias="id")):
    with authorized(token, "item.delete", write=True) as (db, actor):
        item_id = query_id(request)
        row = find_dish(db, item_id)
        db.execute("INSERT INTO deleted_menu_items(item_id,deleted_by) VALUES (?,?)",
                   (item_id, actor["id"]))
        db.execute("UPDATE menu_items SET status='unlisted' WHERE id=?", (item_id,))
        write_audit_log(db, actor["id"], None, "delete_menu_item", "success",
                        item_id, store_id=row["store_id"])
    return Response(status_code=204)
