from flask import Flask, request, jsonify
import os
import sys

# Ensure bot package can be imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.client import BinanceClient, BinanceAPIError
from bot.validators import validate_order, ValidationError
from bot.orders import place_order

app = Flask(__name__)

def get_client():
    api_key = os.getenv("BINANCE_API_KEY", "")
    api_secret = os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        raise ValueError("API credentials not found in environment variables.")
    return BinanceClient(api_key, api_secret)

@app.route('/')
def serve_index():
    # Read index.html from the parent directory
    html_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html')
    try:
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return "UI File Not Found", 404

@app.route('/api/ping', methods=['GET'])
def ping():
    try:
        client = get_client()
        if client.ping():
            return jsonify({"status": "success", "message": "API is reachable"})
        return jsonify({"status": "error", "message": "API is not reachable"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/account', methods=['GET'])
def account():
    try:
        client = get_client()
        info = client.get_account_info()
        assets = [a for a in info.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
        return jsonify({"status": "success", "assets": assets})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/order', methods=['POST'])
def order():
    try:
        data = request.json
        params = validate_order(
            symbol=data.get('symbol', ''),
            side=data.get('side', ''),
            order_type=data.get('type', ''),
            quantity=float(data.get('quantity', 0)),
            price=float(data.get('price')) if data.get('price') else None,
            stop_price=float(data.get('stop_price')) if data.get('stop_price') else None,
        )
        client = get_client()
        res = place_order(client, params)
        return jsonify({"status": "success", "data": res})
    except ValidationError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except BinanceAPIError as e:
        return jsonify({"status": "error", "message": f"{e.message} (Code: {e.code})"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=3000)
