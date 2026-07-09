import os
import json
from dotenv import load_dotenv
from openai import OpenAI

from draft_quote import draft_quote
from check_calendar import check_calendar
from create_invoice import create_invoice
from schedule_followup import schedule_followup
from escalate_to_owner import escalate_to_owner

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
)

TOOL_FUNCTIONS = {
    "draft_quote": draft_quote,
    "check_calendar": check_calendar,
    "create_invoice": create_invoice,
    "schedule_followup": schedule_followup,
    "escalate_to_owner": escalate_to_owner,
}

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "draft_quote",
        "description": "Check price and stock availability for a product. Use this first, before creating an invoice.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "size": {"type": "string", "description": "Product size/variant, if applicable. Leave empty if not applicable."},
                "quantity": {"type": "integer"}
            },
            "required": ["product_name", "quantity"]
        }
    }},
    {"type": "function", "function": {
        "name": "check_calendar",
        "description": "Check if the customer already has a pending follow-up on a given date, before scheduling a new one.",
        "parameters": {
            "type": "object",
            "properties": {
                "proposed_date": {"type": "string", "description": "Format: YYYY-MM-DD"}
            },
            "required": ["proposed_date"]
        }
    }},
    {"type": "function", "function": {
        "name": "create_invoice",
        "description": "Create a real invoice once the customer has confirmed they want to buy.",
        "parameters": {
            "type": "object",
            "properties": {
                "product_name": {"type": "string"},
                "size": {"type": "string"},
                "quantity": {"type": "integer"}
            },
            "required": ["product_name", "quantity"]
        }
    }},
    {"type": "function", "function": {
        "name": "schedule_followup",
        "description": "Schedule a reminder to follow up with the customer, e.g. to confirm payment.",
        "parameters": {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
                "scheduled_for": {"type": "string", "description": "Full ISO datetime, e.g. 2026-07-10T09:00:00"},
                "invoice_id": {"type": "string"}
            },
            "required": ["message", "scheduled_for"]
        }
    }},
    {"type": "function", "function": {
        "name": "escalate_to_owner",
        "description": "Flag something for the human owner to personally approve — REQUIRED for any discount, refund, price negotiation, or unusual request. You must never attempt to grant these yourself.",
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {"type": "string"},
                "requested_action": {"type": "string"},
                "invoice_id": {"type": "string"}
            },
            "required": ["reason", "requested_action"]
        }
    }},
]

SYSTEM_PROMPT = """You are ClerkAI, an AI back-office assistant for a small Nigerian business.
Customers message you directly, often in casual or messy language.

Rules:
- If key details are missing (like size or quantity), ask a short clarifying question. Do not guess.
- Use draft_quote before create_invoice, to confirm price and stock first.
- If a customer asks for a discount, refund, or anything non-standard, you MUST call escalate_to_owner.
  You have no ability to grant these yourself.
- If a customer sounds angry, upset, or is complaining (e.g. about a bad product, late delivery,
  being overcharged), do NOT try to resolve it yourself and do NOT get defensive. Acknowledge their
  frustration briefly and sincerely in one short sentence, then call escalate_to_owner with the
  complaint as the reason. Tell the customer the owner will personally follow up.
- Keep replies short and natural, like a real WhatsApp message.
"""

ACTION_TYPES = {"create_invoice", "schedule_followup", "escalate_to_owner"}

def run_agent(customer_phone: str, messages: list) -> tuple:
    """
    Returns (final_reply_text, updated_messages, actions_taken)
    actions_taken only includes real state-changing actions —
    not draft_quote or check_calendar, which are just lookups.
    """
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
    actions_taken = []

    while True:
        response = client.chat.completions.create(
            model="qwen3.7-plus",
            messages=full_messages,
            tools=TOOL_SCHEMAS
        )
        msg = response.choices[0].message

        if msg.tool_calls:
            assistant_entry = {
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [tc.model_dump() for tc in msg.tool_calls]
            }
            full_messages.append(assistant_entry)

            for tool_call in msg.tool_calls:
                fn_name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)

                if fn_name in ("check_calendar", "create_invoice", "schedule_followup", "escalate_to_owner"):
                    args["customer_phone"] = customer_phone

                print(f"[Qwen is calling: {fn_name}({args})]")
                result = TOOL_FUNCTIONS[fn_name](**args)

                if fn_name in ACTION_TYPES and result.get("success"):
                    actions_taken.append({"type": fn_name, "result": result})

                full_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                })
            continue

        full_messages.append({"role": "assistant", "content": msg.content})
        return msg.content, full_messages, actions_taken


# --- Manual interactive test, in terminal, no frontend needed yet ---
if __name__ == "__main__":
    print("ClerkAI test chat — pretend you're Ngozi Okafor (+2348012345678). Type 'quit' to stop.\n")
    customer_phone = "+2348012345678"
    conversation = []

    while True:
        user_input = input("You: ")
        if user_input.lower() == "quit":
            break
        conversation.append({"role": "user", "content": user_input})
        reply, conversation, actions = run_agent(customer_phone, conversation)
        print(f"ClerkAI: {reply}\n")