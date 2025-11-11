#!/usr/bin/env python3
"""
simplified_futures_bot.py

A simple Binance Futures (USDT-M) testnet bot:
 - place MARKET and LIMIT orders (BUY/SELL)
 - optional stop-limit stub
 - CLI input validation
 - logging for requests, responses, errors
"""

import argparse
import logging
import sys
from decimal import Decimal, InvalidOperation

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

# ---------------------------
# Logging setup
# ---------------------------
logger = logging.getLogger("FuturesBot")
logger.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

# Console handler
ch = logging.StreamHandler(sys.stdout)
ch.setLevel(logging.INFO)
ch.setFormatter(formatter)
logger.addHandler(ch)

# File handler
fh = logging.FileHandler("futures_bot.log")
fh.setLevel(logging.DEBUG)
fh.setFormatter(formatter)
logger.addHandler(fh)

# ---------------------------
# Utility functions
# ---------------------------
def safe_decimal(value_str):
    try:
        return Decimal(value_str)
    except (InvalidOperation, TypeError):
        raise argparse.ArgumentTypeError(f"Invalid decimal value: {value_str}")

def validate_side(side: str):
    s = side.upper()
    if s not in ("BUY", "SELL"):
        raise argparse.ArgumentTypeError("side must be BUY or SELL")
    return s

def validate_order_type(order_type: str):
    t = order_type.upper()
    if t not in ("MARKET", "LIMIT"):
        raise argparse.ArgumentTypeError("order-type must be MARKET or LIMIT")
    return t

# ---------------------------
# BasicBot class
# ---------------------------
class BasicBot:
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True, base_url: str = "https://testnet.binancefuture.com"):
        logger.debug("Initializing Binance Client...")
        self.client = Client(api_key, api_secret, testnet=testnet)
        # Override API URL for testnet futures
        self.client.API_URL = base_url
        logger.info("Client initialized. API_URL=%s", self.client.API_URL)

    def place_market_order(self, symbol: str, side: str, quantity: Decimal, reduce_only=False, positionSide=None):
        params = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": "MARKET",
            "quantity": float(quantity),
            "reduceOnly": reduce_only
        }
        if positionSide:
            params["positionSide"] = positionSide.upper()
        logger.info("Placing MARKET order: %s", params)
        try:
            resp = self.client.futures_create_order(**params)
            logger.info("Order response: %s", resp)
            return resp
        except (BinanceAPIException, BinanceRequestException) as e:
            logger.error("Error placing market order: %s", e)
            raise
        except Exception as e:
            logger.exception("Unexpected error")
            raise

    def place_limit_order(self, symbol: str, side: str, quantity: Decimal, price: Decimal, timeInForce="GTC", reduce_only=False, positionSide=None):
        params = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": "LIMIT",
            "quantity": float(quantity),
            "price": float(price),
            "timeInForce": timeInForce,
            "reduceOnly": reduce_only
        }
        if positionSide:
            params["positionSide"] = positionSide.upper()
        logger.info("Placing LIMIT order: %s", params)
        try:
            resp = self.client.futures_create_order(**params)
            logger.info("Order response: %s", resp)
            return resp
        except (BinanceAPIException, BinanceRequestException) as e:
            logger.error("Error placing limit order: %s", e)
            raise
        except Exception as e:
            logger.exception("Unexpected error")
            raise

    # Optional stop-limit example stub
    def place_stop_limit_order(self, symbol: str, side: str, quantity: Decimal, stopPrice: Decimal, price: Decimal, timeInForce="GTC"):
        params = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": "STOP",
            "quantity": float(quantity),
            "stopPrice": float(stopPrice),
            "price": float(price),
            "timeInForce": timeInForce
        }
        logger.info("Placing STOP-LIMIT order: %s", params)
        try:
            resp = self.client.futures_create_order(**params)
            logger.info("Order response: %s", resp)
            return resp
        except Exception:
            logger.exception("Error placing stop-limit order")
            raise

# ---------------------------
# CLI parser
# ---------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="Binance Futures Testnet Bot")
    parser.add_argument("--api-key", required=True, help="Testnet API key")
    parser.add_argument("--api-secret", required=True, help="Testnet API secret")
    parser.add_argument("--symbol", required=True, help="Trading pair symbol, e.g., BTCUSDT")
    parser.add_argument("--side", required=True, type=validate_side, help="BUY or SELL")
    parser.add_argument("--order-type", required=True, type=validate_order_type, help="MARKET or LIMIT")
    parser.add_argument("--quantity", required=True, type=safe_decimal, help="Order quantity")
    parser.add_argument("--price", type=safe_decimal, help="Price (required for LIMIT order)")
    parser.add_argument("--reduce-only", action="store_true", help="Reduce only flag")
    parser.add_argument("--position-side", choices=["BOTH", "LONG", "SHORT"], help="Position side (hedge mode)")
    parser.add_argument("--testnet-url", default="https://testnet.binancefuture.com", help="Testnet base URL")
    return parser.parse_args()

# ---------------------------
# Main function
# ---------------------------
def main():
    args = parse_args()

    if args.order_type == "LIMIT" and args.price is None:
        logger.error("LIMIT order requires --price")
        sys.exit(1)

    bot = BasicBot(api_key=args.api_key, api_secret=args.api_secret, testnet=True, base_url=args.testnet_url)

    try:
        if args.order_type == "MARKET":
            resp = bot.place_market_order(args.symbol, args.side, args.quantity, reduce_only=args.reduce_only, positionSide=args.position_side)
        else:  # LIMIT
            resp = bot.place_limit_order(args.symbol, args.side, args.quantity, args.price, reduce_only=args.reduce_only, positionSide=args.position_side)

        # Display concise execution summary
        print("\n=== Order Executed ===")
        print(f"Symbol: {args.symbol}")
        print(f"Side: {args.side}")
        print(f"Type: {args.order_type}")
        print(f"Quantity: {args.quantity}")
        if args.price:
            print(f"Price: {args.price}")
        print(f"Order ID: {resp.get('orderId','N/A')}")
        print(f"Status: {resp.get('status','N/A')}")
        print("=====================\n")

    except Exception as e:
        logger.error("Failed to execute order: %s", e)
        print("Error:", e)

if __name__ == "__main__":
    main()
