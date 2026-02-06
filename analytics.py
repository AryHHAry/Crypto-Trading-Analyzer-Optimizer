import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    # Optional: used for simple predictive / correlation utilities
    from sklearn.linear_model import LinearRegression
except ImportError:  # pragma: no cover - optional dependency
    LinearRegression = None

try:
    # Optional technical indicators; we provide fallbacks if not installed
    import talib
except ImportError:  # pragma: no cover - optional dependency
    talib = None

try:
    # Optional optimization engine
    from pulp import LpMaximize, LpProblem, LpStatus, LpVariable, value
except ImportError:  # pragma: no cover - optional dependency
    LpMaximize = LpProblem = LpStatus = LpVariable = value = None


ASSETS = ["BTC", "ETH"]


@dataclass
class BacktestResult:
    trades: pd.DataFrame
    equity_curve: pd.Series
    win_rate: float
    profit_factor: float
    max_drawdown: float
    risk_reward: float
    strategy_return_pct: float


def timeframe_to_pandas_freq(timeframe: str) -> str:
    mapping = {"1m": "1min", "1h": "1H", "1d": "1D", "1w": "1W"}
    return mapping.get(timeframe, "1H")


def generate_dummy_market_data(
    timeframe: str = "1h", periods: int = 300, seed: int = 42
) -> Dict[str, pd.DataFrame]:
    """
    Generate correlated dummy OHLCV data for BTC, ETH, and a macro asset (USD index).
    ETH is constructed to have high correlation (~0.8) with BTC.
    """
    np.random.seed(seed)
    freq = timeframe_to_pandas_freq(timeframe)
    idx = pd.date_range(end=pd.Timestamp.today(), periods=periods, freq=freq)

    btc_ret = np.random.normal(0.0005, 0.02, size=periods)
    eth_noise = np.random.normal(0, 0.01, size=periods)
    usd_ret = np.random.normal(0.0001, 0.005, size=periods)

    btc_price = 30000 * (1 + btc_ret).cumprod()
    eth_price = 1800 * (1 + 0.8 * btc_ret + 0.2 * eth_noise).cumprod()
    usd_index = 100 * (1 + usd_ret).cumprod()

    def _build_df(price: np.ndarray) -> pd.DataFrame:
        df = pd.DataFrame(index=idx)
        df["close"] = price
        df["open"] = df["close"].shift(1).fillna(df["close"])
        df["high"] = df[["open", "close"]].max(axis=1) * (1 + np.random.normal(0.001, 0.003, size=periods))
        df["low"] = df[["open", "close"]].min(axis=1) * (1 - np.random.normal(0.001, 0.003, size=periods))
        df["volume"] = np.random.lognormal(mean=10, sigma=0.3, size=periods)
        return df

    btc_df = _build_df(btc_price)
    eth_df = _build_df(eth_price)
    usd_df = _build_df(usd_index)

    return {"BTC": btc_df, "ETH": eth_df, "USD": usd_df}


def _rsi_fallback(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / (avg_loss + 1e-9)
    rsi = 100 - (100 / (1 + rs))
    return rsi


def _ema_fallback(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def compute_indicators(
    df: pd.DataFrame,
    rsi_period: int = 14,
    ema_fast: int = 12,
    ema_slow: int = 26,
    macd_fast: int = 12,
    macd_slow: int = 26,
    macd_signal: int = 9,
) -> pd.DataFrame:
    close = df["close"]

    if talib is not None:
        df["rsi"] = talib.RSI(close, timeperiod=rsi_period)
        df["ema_fast"] = talib.EMA(close, timeperiod=ema_fast)
        df["ema_slow"] = talib.EMA(close, timeperiod=ema_slow)
        macd, macd_sig, _ = talib.MACD(
            close,
            fastperiod=macd_fast,
            slowperiod=macd_slow,
            signalperiod=macd_signal,
        )
        df["macd"] = macd
        df["macd_signal"] = macd_sig
    else:
        df["rsi"] = _rsi_fallback(close, rsi_period)
        df["ema_fast"] = _ema_fallback(close, ema_fast)
        df["ema_slow"] = _ema_fallback(close, ema_slow)
        macd_line = _ema_fallback(close, macd_fast) - _ema_fallback(close, macd_slow)
        df["macd"] = macd_line
        df["macd_signal"] = _ema_fallback(macd_line, macd_signal)

    return df


def calculate_position_size(
    account_balance: float, risk_pct: float, entry_price: float, stop_loss_price: float
) -> float:
    stop_distance = max(entry_price - stop_loss_price, 1e-6)
    risk_amount = account_balance * risk_pct
    size = risk_amount / stop_distance
    return max(size, 0.0)


def run_rsi_ema_backtest(
    df: pd.DataFrame,
    initial_capital: float = 10_000_000,
    risk_pct: float = 0.01,
    style: str = "Swing",
    rsi_lower: int = 30,
    rsi_upper: int = 70,
    fee_pct: float = 0.0007,
) -> BacktestResult:
    """
    Simple long-only strategy:
    - Entry: RSI < lower band AND close > EMA slow
    - Exit: RSI > upper band OR close < EMA slow
    """
    df = df.copy().dropna().reset_index()

    capital = initial_capital
    position = 0.0
    entry_price = 0.0
    stop_loss_price = 0.0

    trades: List[Dict] = []
    equity_curve: List[float] = []

    style_factor = {"Scalping": 0.5, "Day": 0.8, "Swing": 1.0, "Position": 1.2}.get(style, 1.0)
    adj_risk_pct = min(max(risk_pct * style_factor, 0.002), 0.02)

    for _, row in df.iterrows():
        price = float(row["close"])
        rsi = float(row["rsi"])
        ema_slow = float(row["ema_slow"])

        if position == 0:
            if rsi < rsi_lower and price > ema_slow:
                stop_loss_price = price * 0.98
                size = calculate_position_size(capital, adj_risk_pct, price, stop_loss_price)
                if size > 0:
                    entry_price = price
                    position = size
                    fee = price * size * fee_pct
                    capital -= fee
        else:
            if rsi > rsi_upper or price < ema_slow or price <= stop_loss_price:
                exit_price = price
                gross_pnl = (exit_price - entry_price) * position
                fee = exit_price * position * fee_pct
                net_pnl = gross_pnl - fee
                capital += net_pnl
                trades.append(
                    {
                        "entry_price": entry_price,
                        "exit_price": exit_price,
                        "size": position,
                        "gross_pnl": gross_pnl,
                        "net_pnl": net_pnl,
                        "fee": fee * 2,
                        "entry_time": row["index"],
                        "exit_time": row["index"],
                        "reason": "Exit signal / Stop / EMA break",
                    }
                )
                position = 0.0
                entry_price = 0.0

        equity = capital + position * price
        equity_curve.append(equity)

    equity_series = pd.Series(equity_curve, index=df["index"])

    if trades:
        trades_df = pd.DataFrame(trades)
        wins = trades_df[trades_df["net_pnl"] > 0]
        losses = trades_df[trades_df["net_pnl"] < 0]
        win_rate = float(len(wins) / len(trades_df) * 100) if len(trades_df) > 0 else 0.0
        sum_win = wins["net_pnl"].sum()
        sum_loss = losses["net_pnl"].sum()
        profit_factor = float(sum_win / abs(sum_loss)) if sum_loss < 0 else math.inf
        running_max = equity_series.cummax()
        drawdown = (equity_series - running_max) / running_max
        max_dd = float(drawdown.min() * 100)
        avg_risk = initial_capital * adj_risk_pct
        avg_win = wins["net_pnl"].mean() if not wins.empty else 0.0
        risk_reward = float(avg_win / avg_risk) if avg_risk > 0 else 0.0
        strategy_return_pct = float((equity_series.iloc[-1] / initial_capital - 1) * 100)
    else:
        trades_df = pd.DataFrame(columns=["entry_price", "exit_price", "size", "gross_pnl", "net_pnl"])
        win_rate = 0.0
        profit_factor = 0.0
        max_dd = 0.0
        risk_reward = 0.0
        strategy_return_pct = 0.0

    return BacktestResult(
        trades=trades_df,
        equity_curve=equity_series,
        win_rate=win_rate,
        profit_factor=profit_factor,
        max_drawdown=max_dd,
        risk_reward=risk_reward,
        strategy_return_pct=strategy_return_pct,
    )


def calculate_correlation_matrix(
    btc_df: pd.DataFrame, eth_df: pd.DataFrame, usd_df: pd.DataFrame
) -> Tuple[pd.DataFrame, float]:
    prices = pd.DataFrame(
        {
            "BTC": btc_df["close"].reindex_like(btc_df).values,
            "ETH": eth_df["close"].reindex_like(btc_df).values,
            "USD": usd_df["close"].reindex_like(btc_df).values,
        }
    )
    corr = prices.corr()
    btc_eth_corr = float(corr.loc["BTC", "ETH"])
    return corr, btc_eth_corr


def simulate_onchain_flow(asset: str = "BTC") -> Dict[str, float]:
    inflow = float(np.random.uniform(1_000, 5_000))
    outflow = float(np.random.uniform(1_000, 5_000))
    net_flow = inflow - outflow
    pressure = "Buy" if net_flow > 0 else "Sell" if net_flow < 0 else "Neutral"
    return {
        "asset": asset,
        "inflow_kg": inflow,
        "outflow_kg": outflow,
        "net_flow_kg": net_flow,
        "pressure": pressure,
    }


def calculate_sentiment_score(positive_news: float, social_hype: float) -> float:
    score = (positive_news * 0.6 + social_hype * 0.4)
    return float(max(0.0, min(score, 100.0)))


def compute_confidence_interval(value: float, uncertainty: float = 0.10) -> Tuple[float, float]:
    delta = abs(value) * uncertainty
    return value - delta, value + delta


def scenario_simulation(
    base_win_rate: float,
    base_profit_factor: float,
    base_return_pct: float,
    new_risk_pct: float,
    base_risk_pct: float,
    style: str,
    timeframe: str,
) -> Dict[str, float]:
    risk_ratio = new_risk_pct / max(base_risk_pct, 1e-4)
    style_adj = {"Scalping": 1.1, "Day": 1.05, "Swing": 1.0, "Position": 0.95}.get(style, 1.0)
    tf_adj = {"1m": 0.95, "1h": 1.0, "1d": 1.05, "1w": 1.1}.get(timeframe, 1.0)

    simulated_win_rate = base_win_rate * (1 + (risk_ratio - 1) * 0.2) * style_adj * tf_adj
    simulated_win_rate = float(max(20.0, min(simulated_win_rate, 80.0)))

    simulated_profit_factor = base_profit_factor * (1 + (risk_ratio - 1) * 0.3)
    simulated_profit_factor = float(max(0.5, min(simulated_profit_factor, 3.0)))

    simulated_return_pct = base_return_pct * risk_ratio * style_adj * tf_adj

    return {
        "simulated_win_rate": simulated_win_rate,
        "simulated_profit_factor": simulated_profit_factor,
        "simulated_return_pct": simulated_return_pct,
    }


def optimize_position_sizing_with_pulp(
    base_win_rate: float, base_profit_factor: float
) -> Dict[str, Optional[float]]:
    if LpProblem is None:
        return {
            "available": False,
            "message": "PuLP tidak terinstal. Instal paket 'pulp' untuk fitur optimasi.",
            "optimal_risk_pct": None,
            "expected_relative_profit": None,
        }

    # Hanya jalankan optimasi jika win rate historis sudah > 50%
    if base_win_rate < 50.0:
        return {
            "available": False,
            "message": "Win rate historis < 50%. Optimasi PuLP hanya dijalankan untuk strategi dengan win rate > 50%.",
            "optimal_risk_pct": None,
            "expected_relative_profit": None,
        }

    prob = LpProblem("PositionSizingOptimization", LpMaximize)

    risk_pct = LpVariable("risk_pct", lowBound=0.005, upBound=0.02)

    # Edge sederhana: profit_factor > 1 berarti strategi punya edge positif
    edge = max(base_profit_factor - 1.0, 0.1)

    # Gunakan win rate historis sebagai konstanta (bukan variabel)
    win_rate_const = max(min(base_win_rate / 100.0, 0.9), 0.5)

    # Fungsi objektif linear: maksimalkan (risk_pct * win_rate_const * edge)
    prob += risk_pct * win_rate_const * edge

    prob.solve()

    status = LpStatus[prob.status]
    if status != "Optimal":
        return {
            "available": False,
            "message": f"Optimasi tidak optimal (status: {status}).",
            "optimal_risk_pct": None,
            "expected_relative_profit": None,
        }

    optimal_risk = float(value(risk_pct))
    expected_profit = float(value(prob.objective))

    return {
        "available": True,
        "message": "Optimasi berhasil dengan constraint risk <2% dan win rate >50%.",
        "optimal_risk_pct": optimal_risk,
        "expected_relative_profit": expected_profit,
    }


def benchmark_comparison(strategy_return_pct: float, benchmark_return_pct: float = 10.0) -> Dict[str, float]:
    diff = strategy_return_pct - benchmark_return_pct
    return {
        "strategy_return_pct": strategy_return_pct,
        "benchmark_return_pct": benchmark_return_pct,
        "outperformance_pct": diff,
    }


def generate_trading_journal(trades: pd.DataFrame, asset: str = "BTC") -> pd.DataFrame:
    if trades.empty:
        return pd.DataFrame(
            columns=[
                "Tanggal",
                "Aset",
                "Entry",
                "Exit",
                "Size",
                "PnL (Rp)",
                "Alasan",
                "Screenshot Chart (dummy)",
            ]
        )

    journal = pd.DataFrame(
        {
            "Tanggal": trades["entry_time"].dt.strftime("%Y-%m-%d %H:%M"),
            "Aset": asset,
            "Entry": trades["entry_price"],
            "Exit": trades["exit_price"],
            "Size": trades["size"],
            "PnL (Rp)": trades["net_pnl"].round(0),
            "Alasan": trades["reason"],
            "Screenshot Chart (dummy)": "screenshot_dummy.png",
        }
    )
    return journal


def estimate_carbon_impact_dummy(num_calculations: int) -> Dict[str, float]:
    grams_per_calc = 0.0001
    total_grams = num_calculations * grams_per_calc
    return {
        "estimated_grams_co2": total_grams,
        "estimated_kg_co2": total_grams / 1000.0,
    }

