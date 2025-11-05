# app.py
from flask import Flask, request, jsonify
import requests, json, openai, os

app = Flask(__name__)

# Load environment variables (you can set these in your host dashboard)
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "my-verify-token")
PAGE_ACCESS_TOKEN = os.getenv("PAGE_ACCESS_TOKEN", "your-page-access-token")
openai.api_key = os.getenv("OPENAI_API_KEY", "your-openai-key")

# Load FAQ data
with open("faqs.json", "r", encoding="utf-8") as f:
    faq_data = json.load(f)

# === Meta Webhook Verification ===
@app.route('/webhook', methods=['GET'])
def verify():
    if request.args.get('hub.verify_token') == VERIFY_TOKEN:
        return request.args.get('hub.challenge')
    return "Invalid verification token", 403

# === Handle Messages ===
@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.get_json()
    if data and "entry" in data:
        for entry in data["entry"]:
            messaging = entry.get("messaging", [])
            for message_event in messaging:
                if "message" in message_event:
                    sender_id = message_event["sender"]["id"]
                    message_text = message_event["message"].get("text", "")
                    if message_text:
                        reply = get_bot_reply(message_text)
                        send_message(sender_id, reply)
    return "ok", 200

# === LLM-Powered FAQ Matching ===
def get_bot_reply(message):
    faq_prompt = "\n".join(
        [f"Q: {f['question']}\nA: {f['answer']}" for f in faq_data]
    )

    prompt = f"""
You are a polite and helpful assistant for a pottery studio.
You must answer based on the following FAQs:
{faq_prompt}

User asked: "{message}"
If no FAQ fits, say: "Thanks for your message! A team member will get back to you shortly."
    """

    try:
        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=200
        )
        return completion.choices[0].message["content"].strip()
    except Exception as e:
        print("Error:", e)
        return "Sorry, something went wrong. Please try again later."

# === Send Reply Back to User ===
def send_message(recipient_id, text):
    url = f"https://graph.facebook.com/v19.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text}
    }
    requests.post(url, json=payload)

if __name__ == "__main__":
    app.run(port=5000)
