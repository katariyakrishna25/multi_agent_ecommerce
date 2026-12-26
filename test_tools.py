from tools.product_api import(
    search_product,
    search_by_product_name
)

from tools.order_api import(
    search_order,
    search_order_by_number
)

print("===== PRODUCT TOOL =====")

result = search_product.invoke({
    "category":"electronics"
})
print(result)

print("===== PRODUCT NAME TOOL =====")

result = search_by_product_name.invoke({
    "name":"samsung"
})
print(result)

print("\n===== ORDER TOOL =====")

result= search_order.invoke({
    "order_id":"1"
})
print(result)

print("\n===== ORDER NUMBER TOOL =====")

result = search_order_by_number.invoke({
    "order_number":"ORD20260001"
})

print(result)
