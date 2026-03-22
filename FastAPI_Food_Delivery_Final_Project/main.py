from fastapi import FastAPI, Query, Response
from pydantic import BaseModel, Field
from typing import Optional
import math

app = FastAPI()

# ------------------ DATA ------------------

menu = [
    {"id": 1, "name": "Pizza", "price": 250, "category": "Pizza", "is_available": True},
    {"id": 2, "name": "Burger", "price": 120, "category": "Burger", "is_available": True},
    {"id": 3, "name": "Pasta", "price": 180, "category": "Pizza", "is_available": False},
    {"id": 4, "name": "Coke", "price": 50, "category": "Drink", "is_available": True},
    {"id": 5, "name": "Ice Cream", "price": 90, "category": "Dessert", "is_available": True},
    {"id": 6, "name": "Sandwich", "price": 100, "category": "Burger", "is_available": True}
]

orders = []
order_counter = 1

cart = []

# ------------------ MODELS ------------------

class OrderRequest(BaseModel):
    customer_name: str = Field(..., min_length=2)
    item_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=20)
    delivery_address: str = Field(..., min_length=10)
    order_type: str = "delivery"


class NewMenuItem(BaseModel):
    name: str = Field(..., min_length=2)
    price: int = Field(..., gt=0)
    category: str = Field(..., min_length=2)
    is_available: bool = True


class CheckoutRequest(BaseModel):
    customer_name: str
    delivery_address: str


# ------------------ HELPERS ------------------

def find_menu_item(item_id):
    for item in menu:
        if item["id"] == item_id:
            return item
    return None


def calculate_bill(price, quantity, order_type="delivery"):
    total = price * quantity
    if order_type == "delivery":
        total += 30
    return total


def filter_menu_logic(category, max_price, is_available):
    result = menu
    if category is not None:
        result = [i for i in result if i["category"].lower() == category.lower()]
    if max_price is not None:
        result = [i for i in result if i["price"] <= max_price]
    if is_available is not None:
        result = [i for i in result if i["is_available"] == is_available]
    return result


# ------------------ BASIC ------------------

@app.get("/")
def home():
    return {"message": "Welcome to QuickBite Food Delivery"}


@app.get("/menu")
def get_menu():
    return {"total": len(menu), "items": menu}


@app.get("/menu/summary")
def summary():
    total = len(menu)
    available = sum(1 for i in menu if i["is_available"])
    return {
        "total": total,
        "available": available,
        "unavailable": total - available,
        "categories": list(set(i["category"] for i in menu))
    }


@app.get("/menu/filter")
def filter_menu(category: Optional[str] = None,
                max_price: Optional[int] = None,
                is_available: Optional[bool] = None):
    data = filter_menu_logic(category, max_price, is_available)
    return {"count": len(data), "items": data}


@app.get("/menu/search")
def search_menu(keyword: str):
    result = [i for i in menu if keyword.lower() in i["name"].lower() or keyword.lower() in i["category"].lower()]
    if not result:
        return {"message": "No items found"}
    return {"total_found": len(result), "items": result}


@app.get("/menu/sort")
def sort_menu(sort_by: str = "price", order: str = "asc"):
    if sort_by not in ["price", "name", "category"]:
        return {"error": "Invalid sort_by"}
    reverse = True if order == "desc" else False
    sorted_data = sorted(menu, key=lambda x: x[sort_by], reverse=reverse)
    return {"items": sorted_data}


@app.get("/menu/page")
def paginate(page: int = 1, limit: int = 3):
    start = (page - 1) * limit
    total = len(menu)
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": math.ceil(total / limit),
        "items": menu[start:start + limit]
    }


@app.get("/menu/browse")
def browse(keyword: Optional[str] = None,
           sort_by: str = "price",
           order: str = "asc",
           page: int = 1,
           limit: int = 4):
    data = menu

    if keyword:
        data = [i for i in data if keyword.lower() in i["name"].lower()]

    reverse = order == "desc"
    data = sorted(data, key=lambda x: x[sort_by], reverse=reverse)

    start = (page - 1) * limit
    total = len(data)

    return {
        "total": total,
        "page": page,
        "items": data[start:start + limit]
    }


@app.get("/menu/{item_id}")
def get_item(item_id: int):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Item not found"}
    return item


# ------------------ ORDERS ------------------

@app.get("/orders")
def get_orders():
    return {"total": len(orders), "orders": orders}


@app.get("/orders/search")
def search_orders(customer_name: str):
    result = [o for o in orders if customer_name.lower() in o["customer_name"].lower()]
    return result


@app.get("/orders/sort")
def sort_orders(order: str = "asc"):
    return sorted(orders, key=lambda x: x["total_price"], reverse=(order == "desc"))


@app.post("/orders")
def create_order(order: OrderRequest):
    global order_counter

    item = find_menu_item(order.item_id)
    if not item:
        return {"error": "Item not found"}
    if not item["is_available"]:
        return {"error": "Item not available"}

    total = calculate_bill(item["price"], order.quantity, order.order_type)

    new_order = {
        "order_id": order_counter,
        "customer_name": order.customer_name,
        "total_price": total
    }

    orders.append(new_order)
    order_counter += 1

    return new_order


# ------------------ CRUD MENU ------------------

@app.post("/menu")
def add_item(item: NewMenuItem, response: Response):
    for i in menu:
        if i["name"].lower() == item.name.lower():
            return {"error": "Duplicate item"}

    new_id = len(menu) + 1
    new_item = item.dict()
    new_item["id"] = new_id

    menu.append(new_item)
    response.status_code = 201
    return new_item


@app.put("/menu/{item_id}")
def update_item(item_id: int, price: Optional[int] = None, is_available: Optional[bool] = None):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Not found"}

    if price is not None:
        item["price"] = price
    if is_available is not None:
        item["is_available"] = is_available

    return item


@app.delete("/menu/{item_id}")
def delete_item(item_id: int):
    item = find_menu_item(item_id)
    if not item:
        return {"error": "Not found"}

    menu.remove(item)
    return {"message": "Deleted", "item": item}


# ------------------ CART ------------------

@app.post("/cart/add")
def add_cart(item_id: int, quantity: int = 1):
    item = find_menu_item(item_id)
    if not item or not item["is_available"]:
        return {"error": "Unavailable"}

    for c in cart:
        if c["item_id"] == item_id:
            c["quantity"] += quantity
            return c

    cart.append({"item_id": item_id, "quantity": quantity})
    return {"message": "Added"}


@app.get("/cart")
def get_cart():
    total = 0
    result = []

    for c in cart:
        item = find_menu_item(c["item_id"])
        subtotal = item["price"] * c["quantity"]
        total += subtotal
        result.append({"item": item["name"], "subtotal": subtotal})

    return {"cart": result, "total": total}


@app.delete("/cart/{item_id}")
def remove_cart(item_id: int):
    for c in cart:
        if c["item_id"] == item_id:
            cart.remove(c)
            return {"message": "Removed"}
    return {"error": "Not in cart"}


@app.post("/cart/checkout")
def checkout(data: CheckoutRequest, response: Response):
    global order_counter

    if not cart:
        return {"error": "Cart empty"}

    total = 0
    new_orders = []

    for c in cart:
        item = find_menu_item(c["item_id"])
        price = item["price"] * c["quantity"]
        total += price

        new_order = {
            "order_id": order_counter,
            "customer_name": data.customer_name,
            "total_price": price
        }
        new_orders.append(new_order)
        orders.append(new_order)
        order_counter += 1

    cart.clear()
    response.status_code = 201

    return {"orders": new_orders, "grand_total": total}