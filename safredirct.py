import requests
import json
import base64
from datetime import datetime
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

# --- CONFIGURATION (Replace with your Daraja Sandbox Credentials) ---
CONSUMER_KEY = 'YOUR_CONSUMER_KEY'
CONSUMER_SECRET = 'YOUR_CONSUMER_SECRET'
BUSINESS_SHORTCODE = '174379'  # Default Sandbox Paybill
PASSKEY = 'bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919'  # Default Sandbox Passkey
# IMPORTANT: This URL must be live and accessible via the internet (Use Ngrok for local testing)
CALLBACK_URL = 'https://your-domain.com/callback'


def get_access_token():
    """Generates an OAuth Access Token from Safaricom"""
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    r = requests.get(api_url, auth=(CONSUMER_KEY, CONSUMER_SECRET))
    try:
        json_res = r.json()
        return json_res['access_token']
    except Exception as e:
        print(f"Error generating token: {e}")
        return None


def generate_password(formatted_time):
    """Generates the Base64 encoded password required for the request"""
    data_to_encode = BUSINESS_SHORTCODE + PASSKEY + formatted_time
    encoded_string = base64.b64encode(data_to_encode.encode())
    return encoded_string.decode('utf-8')


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/pay', methods=['POST'])
def initiate_stk_push():
    """Trigger the M-Pesa Prompt on the user's phone"""
    data = request.json
    phone_number = data.get('phone')  # Must be format 2547XXXXXXXX
    amount = data.get('amount')

    access_token = get_access_token()
    if not access_token:
        return jsonify({"error": "Failed to get access token"}), 500

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = generate_password(timestamp)

    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

    headers = {"Authorization": "Bearer %s" % access_token}

    payload = {
        "BusinessShortCode": BUSINESS_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone_number,
        "PartyB": BUSINESS_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": CALLBACK_URL,
        "AccountReference": "Order123",  # Can be Order ID
        "TransactionDesc": "Payment for Online Order"
    }

    try:
        response = requests.post(api_url, json=payload, headers=headers)
        return jsonify(response.json())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/callback', methods=['POST'])
def mpesa_callback():
    """Safaricom sends the result of the transaction here"""
    data = request.json
    # Log this data to your database to mark the order as 'Paid'
    print("CALLBACK RECEIVED:", data)
    return "OK"


if __name__ == '__main__':
    app.run(debug=True, port=5000)