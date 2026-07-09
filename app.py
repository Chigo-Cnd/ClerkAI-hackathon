import os
from flask import Flask, request, jsonify, session, send_from_directory
from dotenv import load_dotenv
from qwen_agent import run_agent

load_dotenv()

app = Flask(__name__, static_folder="static")
app.secret_key = os.getenv("FLASK_SECRET_KEY")

# In-memory conversation store — demo only, resets when the server restarts
conversations = {}

@app.route("/")
def serve_chat():
    return send_from_directory("static", "index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    phone = data.get("customer_phone", "+2348012345678")
    message = data.get("message")

    history = conversations.get(phone, [])
    history.append({"role": "user", "content": message})

    reply, updated_history, actions = run_agent(phone, history)
    conversations[phone] = updated_history

    return jsonify({"reply": reply, "actions": actions})

from functools import wraps
from supabase import create_client

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_KEY"))

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return jsonify({"error": "unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper

@app.route("/dashboard")
def serve_dashboard():
    return send_from_directory("static", "dashboard.html")

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    if data.get("password") == os.getenv("DASHBOARD_PASSWORD"):
        session["logged_in"] = True
        return jsonify({"success": True})
    return jsonify({"success": False}), 401

@app.route("/api/invoices")
@login_required
def get_invoices():
    result = supabase.table("invoices").select("*, customers(name), products(name, size)").order("created_at", desc=True).execute()
    return jsonify(result.data)

@app.route("/api/followups")
@login_required
def get_followups():
    result = supabase.table("followups").select("*, customers(name)").order("scheduled_for").execute()
    return jsonify(result.data)

@app.route("/api/escalations")
@login_required
def get_escalations():
    result = supabase.table("escalations").select("*, customers(name)").order("created_at", desc=True).execute()
    return jsonify(result.data)

if __name__ == "__main__":
    app.run(debug=True, port=5000)