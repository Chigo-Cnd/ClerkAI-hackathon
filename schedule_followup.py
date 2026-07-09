import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

def schedule_followup(customer_phone: str, message: str, scheduled_for: str, invoice_id: str = None) -> dict:
    """
    Writes a new follow-up reminder. Does NOT check for conflicts itself —
    that's check_calendar's job, called before this, by whatever orchestrates them.
    scheduled_for format: full ISO datetime, e.g. '2026-07-10T09:00:00'
    """
    customer_result = supabase.table("customers").select("id").eq("phone", customer_phone).execute()
    if not customer_result.data:
        return {"success": False, "reason": f"No customer found with phone {customer_phone}"}
    customer_id = customer_result.data[0]["id"]

    followup_result = supabase.table("followups").insert({
        "customer_id": customer_id,
        "invoice_id": invoice_id,
        "message": message,
        "scheduled_for": scheduled_for,
        "status": "pending"
    }).execute()

    return {
        "success": True,
        "followup": followup_result.data[0]
    }


# --- Manual test, no AI involved ---
if __name__ == "__main__":
    result = schedule_followup(
        customer_phone="+2348023456789",  # Tunde Bello
        message="Check if Tunde wants to confirm his Blue Sneakers order",
        scheduled_for="2026-07-12T10:00:00"
    )
    print(result)