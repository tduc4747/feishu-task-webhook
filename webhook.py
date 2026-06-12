from flask import Flask, request, jsonify
import requests
import json
import os

app = Flask(__name__)

APP_ID = os.environ.get("APP_ID", "cli_aaa0cf1a963a9bc0")
APP_SECRET = os.environ.get("APP_SECRET", "")

FORM_URL_ENCODED = "https%3A%2F%2Fqcnkn5uzzdra.feishu.cn%2Fshare%2Fbase%2Fform%2FshrcnXkGppWliOBcM9TaNDXFqd"
OPEN_FORM_APPLINK = f"https://applink.feishu.cn/client/docs/open?url={FORM_URL_ENCODED}"


def get_token():
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": APP_ID, "app_secret": APP_SECRET},
        timeout=10,
    )
    return resp.json().get("tenant_access_token", "")


def send_card(open_id, token):
    card = {
        "config": {"wide_screen_mode": False},
        "header": {
            "template": "blue",
            "title": {"tag": "plain_text", "content": "📋 Thêm Task Mới"},
        },
        "elements": [
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "Mở Form Thêm Task"},
                        "type": "primary",
                        "url": OPEN_FORM_APPLINK,
                    }
                ],
            }
        ],
    }

    requests.post(
        "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=open_id",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "receive_id": open_id,
            "msg_type": "interactive",
            "content": json.dumps(card),
        },
        timeout=10,
    )


def extract_open_id(data):
    event = data.get("event", {})
    # Message shortcut: operator field
    op = event.get("operator", {})
    if op:
        oid = op.get("operator_id", {}).get("open_id")
        if oid:
            return oid
    # Fallback: sender field
    sender = event.get("sender", {})
    return sender.get("sender_id", {}).get("open_id")


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json or {}

    # URL verification (first-time setup)
    if data.get("type") == "url_verification":
        return jsonify({"challenge": data.get("challenge")})

    open_id = extract_open_id(data)
    if open_id:
        token = get_token()
        send_card(open_id, token)

    return jsonify({"code": 0})


@app.route("/", methods=["GET"])
def health():
    return "OK", 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
