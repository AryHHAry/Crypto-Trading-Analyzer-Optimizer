"""
Hook / stub integrasi API eksternal (Binance, OKX, Coingecko, TradingView,
Glassnode, CryptoPanic, email/Slack, Zapier, dsb).

Saat ini semua fungsi mengembalikan data dummy tanpa pemanggilan API sungguhan.
Di masa depan, endpoint di sini dapat dipanggil dari aplikasi eksternal (misalnya
melalui Flask/FastAPI) atau langsung dari Streamlit.
"""

from typing import Dict


def fetch_realtime_price_dummy(asset: str = "BTC") -> Dict[str, float]:
    base_price = 30000 if asset.upper() == "BTC" else 1800
    spread = 50 if asset.upper() == "BTC" else 5
    return {
        "asset": asset.upper(),
        "bid": base_price - spread,
        "ask": base_price + spread,
        "last": base_price,
        "exchange": "Binance/OKX/Bybit (dummy)",
    }


def fetch_liquidity_snapshot_dummy(asset: str = "BTC") -> Dict[str, float]:
    return {
        "asset": asset.upper(),
        "binance_liquidity": 0.5,
        "okx_liquidity": 0.3,
        "bybit_liquidity": 0.2,
        "note": "Data likuiditas dummy untuk simulasi depth market.",
    }


def fetch_onchain_dummy(asset: str = "BTC") -> Dict[str, float]:
    return {
        "asset": asset.upper(),
        "exchange_inflow": 2500.0,
        "exchange_outflow": 2200.0,
        "note": "Glassnode-style on-chain metrics (dummy).",
    }


def fetch_sentiment_dummy(asset: str = "BTC") -> Dict[str, float]:
    return {
        "asset": asset.upper(),
        "news_positive": 65.0,
        "social_hype": 70.0,
        "source": "CryptoPanic / sosial media (dummy).",
    }


def send_alert_email_dummy(target: str, message: str) -> Dict[str, str]:
    return {
        "status": "queued",
        "channel": "email",
        "target": target,
        "message_preview": message[:80],
    }


def send_alert_slack_dummy(target: str, message: str) -> Dict[str, str]:
    return {
        "status": "queued",
        "channel": "slack",
        "target": target,
        "message_preview": message[:80],
    }


def push_signal_to_zapier_dummy(payload: Dict) -> Dict[str, str]:
    return {
        "status": "queued",
        "target": "Zapier (dummy)",
        "note": "Sinyal akan diteruskan ke broker/trading bot di masa depan.",
    }

