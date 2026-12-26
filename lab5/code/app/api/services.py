from uuid import uuid4

from app.catalog import insert_menu_item
from .errors import APIError


def default_store(db):
    # 内部商家只有归属记录，没有密码、会话或公共登录名。
    row = db.execute("SELECT id FROM stores WHERE id='food-default-store'").fetchone()
    if row:
        return row["id"]
    merchant_id = uuid4().hex
    db.execute("INSERT INTO accounts(id,role,status,phone) VALUES (?,'merchant','active','')",
               (merchant_id,))
    point = uuid4().hex
    db.execute("""INSERT INTO map_points(id,name,kind,x,y,active)
                  VALUES (?,?,'store',0,0,1)""", (point, "默认店铺取餐点-" + point))
    db.execute("""INSERT INTO stores(id,merchant_id,name,status,delivery_areas,
                                     delivery_fee_cents,store_point_id)
                  VALUES ('food-default-store',?,'默认店铺','open','["campus"]',0,?)""",
               (merchant_id, point))
    return "food-default-store"


def create_dish(db, actor_id, value):
    category = db.execute("""SELECT name FROM menu_categories WHERE active=1
                             ORDER BY name='主食' DESC, name LIMIT 1""").fetchone()
    if not category:
        raise APIError("NOT_READY")
    return insert_menu_item(db, actor_id, default_store(db), "菜品-" + uuid4().hex,
                            category["name"], value, 100)


def find_dish(db, item_id):
    row = db.execute("SELECT id,store_id,price_cents FROM current_menu_items WHERE id=?",
                     (item_id,)).fetchone()
    if not row:
        raise APIError("NOT_FOUND")
    return row
