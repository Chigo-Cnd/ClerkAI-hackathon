import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

def escalate_to_owner(customer_phone: str, reason: str, requested_action: str, invoice_id: str = None) -> dict:
    """
    Writes a new escalation — something only the human owner can decide.
    Does not approve/reject anything itself, just flags it and stops.
    """
    customer_result = supabase.table("customers").select("id").eq("phone", customer_phone).execute()
    if not customer_result.data:
        return {"success": False, "reason": f"No customer found with phone {customer_phone}"}
    customer_id = customer_result.data[0]["id"]

    escalation_result = supabase.table("escalations").insert({
        "customer_id": customer_id,
        "invoice_id": invoice_id,
        "reason": reason,
        "requested_action": requested_action,
        "status": "pending"
    }).execute()

    return {
        "success": True,
        "escalation": escalation_result.data[0]
    }


# --- Manual test, no AI involved ---
if __name__ == "__main__":
    result = escalate_to_owner(
        customer_phone="+2348023456789",  # Tunde Bello
        reason="Customer asked for 15% discount on Blue Sneakers",
        requested_action="apply_discount"
    )
    print(result)