from tools.product_api import(
    get_all_products,
    get_products_by_id
)

from tools.order_api import(
    get_all_orders,
    get_order_by_id
)

# PRODUCTS API TEST

print("\n===== PRODUCTS =====")

products = get_all_products()

print("total products :", len(products))

if products:
    print("first product :",products[0])

# ORDERS API TEST

print("\n===== ORDERS =====")

orders = get_all_orders()

print("total orders :",len(orders))

if orders:
    print("first order :",orders[0])

# PRODUCT SEARCH TEST

if products:
    product_id = products[0].get("id")

    result = get_products_by_id(product_id)

    print("\nproduct search result:")
    print(result)

# ORDER SEARCH TEST 

if orders:
    order_id = orders[0].get("id")

    result = get_order_by_id(order_id)

    print("\norders search result:")

    print(result)


