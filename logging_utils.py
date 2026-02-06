import csv
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict


LOG_PATH = Path("usage_logs.csv")


def anonymize_user_id(raw_id: str) -> str:
    if not raw_id:
        raw_id = "anonymous"
    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:10]


def log_usage(event: Dict) -> None:
    """
    Menyimpan log penggunaan dasar secara anonim (lokal).
    Tidak ada data sensitif yang disimpan, hanya agregat high-level.
    """
    try:
        is_new = not LOG_PATH.exists()
        with LOG_PATH.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "timestamp",
                    "user_id",
                    "asset",
                    "timeframe",
                    "style",
                    "win_rate",
                    "profit_factor",
                    "strategy_return_pct",
                ],
            )
            if is_new:
                writer.writeheader()
            row = {
                "timestamp": datetime.utcnow().isoformat(),
                "user_id": anonymize_user_id(str(event.get("user_id", "anonymous"))),
                "asset": event.get("asset", "BTC"),
                "timeframe": event.get("timeframe", "1h"),
                "style": event.get("style", "Swing"),
                "win_rate": event.get("win_rate", 0.0),
                "profit_factor": event.get("profit_factor", 0.0),
                "strategy_return_pct": event.get("strategy_return_pct", 0.0),
            }
            writer.writerow(row)
    except Exception:
        # Silent fail: logging tidak boleh mem-block aplikasi utama
        return

