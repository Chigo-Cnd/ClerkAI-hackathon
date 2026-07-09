import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

def check_calendar(customer_phone: str, proposed_date: str) -> dict:
    """
    Checks if the customer already has a pending follow-up on the proposed date.
    Only reads the followups table — never creates or changes anything.
    proposed_date format: 'YYYY-MM-DD'
    """
    customer_result = supabase.table("customers").select("id").eq("phone", customer_phone).execute()

    if not customer_result.data:
        return {"success": False, "reason": f"No customer found with phone {customer_phone}"}

    customer_id = customer_result.data[0]["id"]

    day_start = f"{proposed_date}T00:00:00"
    day_end = f"{proposed_date}T23:59:59"

    existing = (
        supabase.table("followups")
        .select("*")
        .eq("customer_id", customer_id)
        .eq("status", "pending")
        .gte("scheduled_for", day_start)
        .lte("scheduled_for", day_end)
        .execute()
    )

    if existing.data:
        return {
            "success": True,
            "available": False,
            "reason": "Customer already has a pending follow-up that day",
            "existing_followups": existing.data
        }

    return {
        "success": True,
        "available": True,
        "reason": "No conflicting follow-up found"
    }


# --- Manual test, no AI involved ---
if __name__ == "__main__":
    print("Checking 2026-07-07 — SHOULD conflict (real stored followup is here):")
    print(check_calendar(customer_phone="+2348012345678", proposed_date="2026-07-07"))

    print("\nChecking 2026-08-01 — SHOULD be free:")
    print(check_calendar(customer_phone="+2348012345678", proposed_date="2026-08-01"))