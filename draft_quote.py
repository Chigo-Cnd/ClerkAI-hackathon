import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

def draft_quote(product_name: str, size: str, quantity: int) -> dict:
    """
    Looks up a product by name + size, checks stock, and returns a quote.
    Does not touch invoices, calendar, or Qwen — just pricing + availability.
    """
    query = supabase.table("products").select("*").eq("name", product_name)

    if size:
        query = query.eq("size", size)

    result = query.execute()

    if not result.data:
        return {
            "success": False,
            "reason": f"No product found matching '{product_name}' (size: {size})"
        }

    product = result.data[0]

    if product["stock_quantity"] < quantity:
        return {
            "success": False,
            "reason": f"Only {product['stock_quantity']} in stock, requested {quantity}"
        }

    total = float(product["price"]) * quantity

    return {
        "success": True,
        "product_name": product["name"],
        "size": product["size"],
        "quantity": quantity,
        "unit_price": float(product["price"]),
        "total_amount": total
    }


# --- Manual test, no AI involved ---
if __name__ == "__main__":
    quote = draft_quote(product_name="Red Sneakers", size="42", quantity=2)
    print(quote)