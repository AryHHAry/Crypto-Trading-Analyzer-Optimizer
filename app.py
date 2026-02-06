import datetime
from typing import Dict

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from analytics import (
    ASSETS,
    BacktestResult,
    benchmark_comparison,
    calculate_correlation_matrix,
    calculate_position_size,
    compute_confidence_interval,
    compute_indicators,
    estimate_carbon_impact_dummy,
    generate_dummy_market_data,
    generate_trading_journal,
    optimize_position_sizing_with_pulp,
    run_rsi_ema_backtest,
    scenario_simulation,
    simulate_onchain_flow,
)
from api_hooks import (
    fetch_liquidity_snapshot_dummy,
    fetch_onchain_dummy,
    fetch_realtime_price_dummy,
    fetch_sentiment_dummy,
    send_alert_email_dummy,
    send_alert_slack_dummy,
)
from export_utils import (
    build_backtest_summary_dataframe,
    create_pdf_report_bytes,
    dataframe_to_csv_bytes,
    dataframes_to_excel_bytes,
)
from logging_utils import log_usage


st.set_page_config(
    page_title="Crypto Trading Analyzer Optimizer",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def load_market_data(timeframe: str) -> Dict[str, pd.DataFrame]:
    return generate_dummy_market_data(timeframe=timeframe)


def local_text(key: str, lang: str) -> str:
    id_dict = {
        "app_title": "Crypto Trading Analyzer Optimizer",
        "vision_title": "Vision",
        "vision_body": (
            "Tools ini bertujuan membangun micro SaaS Crypto Trading Analyzer untuk Indonesia, "
            "membantu trader mengoptimasi siklus trading BTC/ETH (Perencanaan–Eksekusi–Evaluasi) "
            "dengan analitik, automasi, dan fondasi AI strategi untuk tren 2026. "
            "Produk ini dirancang agar siap di-scale menjadi full trading platform dan mudah "
            "didemokan ke calon user, partner, atau investor (MRR-style seperti Glassnode/Coinglass)."
        ),
        "disclaimer_title": "Disclaimer Penting",
        "disclaimer_body": (
            "Semua hasil di aplikasi ini adalah **estimasi kasar dan data dummy**. "
            "Bukan saran finansial, bukan rekomendasi investasi, dan tidak menjamin hasil apa pun. "
            "Trading aset kripto berisiko tinggi, termasuk potensi kehilangan seluruh modal. "
            "Selalu lakukan riset sendiri dan konsultasi dengan penasihat keuangan profesional."
        ),
        "planning": "Perencanaan",
        "execution": "Eksekusi",
        "evaluation": "Evaluasi",
        "user_name": "Nama User/Trader",
        "date": "Tanggal",
        "initial_capital": "Modal Awal (Rp)",
        "style": "Gaya Trading",
        "timeframe": "Timeframe",
        "risk_per_trade": "Risiko per trade (%)",
        "asset": "Aset",
        "run_backtest": "Jalankan Backtest & Analisa",
        "order_simulation": "Simulasi Order (dummy)",
        "exports": "Ekspor & Laporan",
        "footer": "Created by Ary HH (aryhharyanto@proton.me) – Untuk crypto trading analyzer optimizer Indonesia",
    }

    en_dict = {
        "app_title": "Crypto Trading Analyzer Optimizer",
        "vision_title": "Vision",
        "vision_body": (
            "This tool aims to build a micro SaaS Crypto Trading Analyzer for Indonesia, helping traders "
            "optimize the BTC/ETH trading cycle (Planning–Execution–Evaluation) with analytics, automation, "
            "and AI-ready strategy foundations for 2026, scalable into a full trading platform."
        ),
        "disclaimer_title": "Important Disclaimer",
        "disclaimer_body": (
            "All outputs in this app are **rough estimates and dummy data**. "
            "They are not financial advice or investment recommendations and do not guarantee any outcome. "
            "Crypto trading carries high risk, including the possibility of losing all capital. "
            "Always do your own research and consult professional financial advisors."
        ),
        "planning": "Planning",
        "execution": "Execution",
        "evaluation": "Evaluation",
        "user_name": "User/Trader Name",
        "date": "Date",
        "initial_capital": "Initial Capital (IDR)",
        "style": "Trading Style",
        "timeframe": "Timeframe",
        "risk_per_trade": "Risk per trade (%)",
        "asset": "Asset",
        "run_backtest": "Run Backtest & Analysis",
        "order_simulation": "Order Simulation (dummy)",
        "exports": "Exports & Report",
        "footer": "Created by Ary HH (aryhharyanto@proton.me) – For Indonesia crypto trading analyzer optimizer",
    }

    table = id_dict if lang == "ID" else en_dict
    return table.get(key, key)


def render_global_header(lang: str) -> None:
    st.title(local_text("app_title", lang))

    st.markdown(f"### {local_text('vision_title', lang)}")
    st.markdown(local_text("vision_body", lang))

    st.warning(
        f"**{local_text('disclaimer_title', lang)}**\n\n"
        f"{local_text('disclaimer_body', lang)}"
    )

    with st.expander("Security / ESG / Compliance (dummy)"):
        st.markdown(
            "- **Keamanan data**: konsep enkripsi data sensitif di storage dan in-transit (HTTPS/TLS), "
            "2FA untuk akses akun, dan pembatasan role-based.\n"
            "- **Kepatuhan Bappebti**: placeholder untuk menambahkan modul pengecekan regulasi, "
            "whitelist exchange berizin, dan catatan audit.\n"
            "- **ESG & Carbon**: estimasi kasar jejak karbon komputasi sebagai edukasi dampak energi "
            "dari aktivitas analitik dan backtesting."
        )

    with st.expander("Cara cepat demo ke calon user / investor"):
        st.markdown(
            "- **Step 1**: Isi profil singkat (nama, modal awal, gaya trading) di bagian atas.\n"
            "- **Step 2**: Di tab *Perencanaan*, pilih preset strategi (mis. Swing BTC) dan jalankan backtest "
            "untuk menampilkan win rate, profit factor, dan kurva ekuitas.\n"
            "- **Step 3**: Tunjukkan bagaimana tab *Eksekusi* dan *Evaluasi* menyatu sebagai satu siklus trading "
            "(strategy → order simulation → journal & performance), lalu highlight ekspor PDF/Excel untuk kebutuhan laporan."
        )


def render_global_inputs(lang: str):
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        user_name = st.text_input(
            local_text("user_name", lang),
            value="Anonymous",
        )
    with col2:
        today = datetime.date.today()
        trade_date = st.date_input(local_text("date", lang), value=today)
    with col3:
        initial_capital = st.number_input(
            local_text("initial_capital", lang),
            min_value=1_000_000.0,
            max_value=1_000_000_000_000.0,
            value=10_000_000.0,
            step=1_000_000.0,
        )
    with col4:
        style = st.selectbox(
            local_text("style", lang),
            options=["Scalping", "Day", "Swing", "Position"],
            index=2,
        )

    col5, col6 = st.columns(2)
    with col5:
        timeframe = st.selectbox(
            local_text("timeframe", lang),
            options=["1m", "1h", "1d", "1w"],
            index=1,
        )
    with col6:
        risk_pct = st.slider(
            local_text("risk_per_trade", lang),
            min_value=0.5,
            max_value=2.0,
            value=1.0,
            step=0.25,
        )

    return {
        "user_name": user_name,
        "trade_date": trade_date,
        "initial_capital": initial_capital,
        "style": style,
        "timeframe": timeframe,
        "risk_pct": risk_pct / 100.0,
    }


def render_planning_tab(
    lang: str,
    global_cfg: Dict,
    market_data: Dict[str, pd.DataFrame],
) -> Dict:
    st.subheader(local_text("planning", lang))

    # Preset strategi untuk demo cepat (scalping, swing, position)
    presets = {
        "Custom / Manual": {
            "asset": "BTC",
            "rsi_period": 14,
            "rsi_lower": 30,
            "rsi_upper": 70,
            "ema_fast": 12,
            "ema_slow": 26,
        },
        "Scalping BTC – RSI 7 / EMA 9–21": {
            "asset": "BTC",
            "rsi_period": 7,
            "rsi_lower": 25,
            "rsi_upper": 75,
            "ema_fast": 9,
            "ema_slow": 21,
        },
        "Swing BTC – RSI 14 / EMA 12–26": {
            "asset": "BTC",
            "rsi_period": 14,
            "rsi_lower": 30,
            "rsi_upper": 70,
            "ema_fast": 12,
            "ema_slow": 26,
        },
        "Position ETH – RSI 21 / EMA 20–50": {
            "asset": "ETH",
            "rsi_period": 21,
            "rsi_lower": 35,
            "rsi_upper": 65,
            "ema_fast": 20,
            "ema_slow": 50,
        },
    }

    preset_name = st.selectbox(
        "Preset Strategi (untuk demo cepat)",
        options=list(presets.keys()),
        index=2,
        help="Pilih preset untuk mengisi default RSI/EMA, lalu sesuaikan manual jika perlu.",
    )
    preset_cfg = presets[preset_name]

    col1, col2, col3 = st.columns(3)
    with col1:
        asset = st.selectbox(
            local_text("asset", lang),
            options=ASSETS,
            index=ASSETS.index(preset_cfg["asset"]),
            key="plan_asset",
        )
    with col2:
        rsi_period = st.slider("RSI period", 7, 21, preset_cfg["rsi_period"], step=1)
        rsi_lower = st.slider("RSI Oversold", 10, 40, preset_cfg["rsi_lower"], step=1)
    with col3:
        rsi_upper = st.slider("RSI Overbought", 60, 90, preset_cfg["rsi_upper"], step=1)

    col4, col5 = st.columns(2)
    with col4:
        ema_fast = st.slider("EMA Cepat / Fast", 5, 30, preset_cfg["ema_fast"], step=1)
    with col5:
        ema_slow = st.slider("EMA Lambat / Slow", 20, 80, preset_cfg["ema_slow"], step=1)

    st.markdown(
        "_Strategy Builder_: kombinasi RSI + EMA untuk sinyal long. "
        "Algoritma custom (AI, narasi, dsb.) dapat ditambahkan di masa depan."
    )

    backtest_result: BacktestResult | None = None
    metrics: Dict[str, float] = {}
    journal_df: pd.DataFrame | None = None
    corr_matrix: pd.DataFrame | None = None
    btc_eth_corr: float | None = None

    if st.button(local_text("run_backtest", lang), type="primary"):
        df_asset = market_data[asset].copy()
        df_asset = compute_indicators(
            df_asset,
            rsi_period=rsi_period,
            ema_fast=ema_fast,
            ema_slow=ema_slow,
        )
        backtest_result = run_full_backtest_pipeline(
            df_asset,
            asset=asset,
            global_cfg=global_cfg,
            rsi_lower=rsi_lower,
            rsi_upper=rsi_upper,
        )

        corr_matrix, btc_eth_corr = calculate_correlation_matrix(
            market_data["BTC"], market_data["ETH"], market_data["USD"]
        )

        journal_df = generate_trading_journal(backtest_result.trades, asset=asset)

        metrics = {
            "Win Rate (%)": round(backtest_result.win_rate, 2),
            "Profit Factor": round(backtest_result.profit_factor, 2)
            if np.isfinite(backtest_result.profit_factor)
            else float("inf"),
            "Max Drawdown (%)": round(backtest_result.max_drawdown, 2),
            "Risk-to-Reward": round(backtest_result.risk_reward, 2),
            "Return Strategy (%)": round(backtest_result.strategy_return_pct, 2),
            "BTC-ETH Correlation": round(btc_eth_corr, 3) if btc_eth_corr is not None else np.nan,
        }

        log_usage(
            {
                "user_id": global_cfg["user_name"],
                "asset": asset,
                "timeframe": global_cfg["timeframe"],
                "style": global_cfg["style"],
                "win_rate": backtest_result.win_rate,
                "profit_factor": backtest_result.profit_factor,
                "strategy_return_pct": backtest_result.strategy_return_pct,
            }
        )

        st.success("Backtest selesai (dummy data, perhitungan realistis sederhana).")

    return {
        "asset": asset,
        "backtest_result": backtest_result,
        "metrics": metrics,
        "journal_df": journal_df,
        "corr_matrix": corr_matrix,
        "btc_eth_corr": btc_eth_corr,
    }


def run_full_backtest_pipeline(
    df_asset: pd.DataFrame,
    asset: str,
    global_cfg: Dict,
    rsi_lower: int,
    rsi_upper: int,
) -> BacktestResult:
    backtest_result = run_rsi_ema_backtest(
        df_asset,
        initial_capital=global_cfg["initial_capital"],
        risk_pct=global_cfg["risk_pct"],
        style=global_cfg["style"],
        rsi_lower=rsi_lower,
        rsi_upper=rsi_upper,
    )

    base_win = backtest_result.win_rate
    base_pf = backtest_result.profit_factor
    base_ret = backtest_result.strategy_return_pct

    scenario = scenario_simulation(
        base_win_rate=base_win,
        base_profit_factor=base_pf,
        base_return_pct=base_ret,
        new_risk_pct=global_cfg["risk_pct"],
        base_risk_pct=0.01,
        style=global_cfg["style"],
        timeframe=global_cfg["timeframe"],
    )

    st.markdown("#### Ringkasan Backtest & Simulasi")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Win rate (%)", f"{backtest_result.win_rate:.2f}")
        ci_low, ci_high = compute_confidence_interval(backtest_result.win_rate)
        st.caption(f"CI ±10%: {ci_low:.1f}% – {ci_high:.1f}%")
    with col2:
        pf_display = (
            f"{backtest_result.profit_factor:.2f}"
            if np.isfinite(backtest_result.profit_factor)
            else "∞"
        )
        st.metric("Profit Factor", pf_display)
        pf_ci_low, pf_ci_high = compute_confidence_interval(
            backtest_result.profit_factor if np.isfinite(backtest_result.profit_factor) else 2.0
        )
        st.caption(f"CI ±10%: {pf_ci_low:.2f} – {pf_ci_high:.2f}")
    with col3:
        st.metric("Max Drawdown (%)", f"{backtest_result.max_drawdown:.2f}")
        st.metric("Return Strategi (%)", f"{backtest_result.strategy_return_pct:.2f}")

    col4, col5 = st.columns(2)
    with col4:
        st.metric(
            "Simulasi Win Rate (what-if)",
            f"{scenario['simulated_win_rate']:.2f}%",
        )
    with col5:
        st.metric(
            "Simulasi Profit Factor (what-if)",
            f"{scenario['simulated_profit_factor']:.2f}",
        )

    bt_bm = benchmark_comparison(backtest_result.strategy_return_pct, benchmark_return_pct=10.0)
    st.info(
        f"Perbandingan terhadap benchmark IHSG +10%: "
        f"strategi Anda {bt_bm['outperformance_pct']:+.2f}% vs IHSG."
    )

    if backtest_result.max_drawdown < -20:
        st.error("Peringatan: drawdown > 20%. Pertimbangkan menurunkan risiko per trade dan mengetatkan stop loss.")

    st.markdown("#### Kurva Ekuitas (Equity Curve)")
    fig, ax = plt.subplots(figsize=(8, 3))
    backtest_result.equity_curve.plot(ax=ax)
    ax.set_title(f"Equity Curve {asset} (dummy data)")
    ax.set_ylabel("Equity (Rp)")
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)

    return backtest_result


def render_execution_tab(
    lang: str,
    global_cfg: Dict,
    market_data: Dict[str, pd.DataFrame],
    planning_state: Dict,
) -> None:
    st.subheader(local_text("execution", lang))

    asset = planning_state.get("asset", "BTC")
    df_asset = market_data[asset].copy()
    df_asset = compute_indicators(df_asset)

    st.markdown("#### Advanced Charting (dummy TradingView-style)")
    col_chart, col_info = st.columns([3, 1])
    with col_chart:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
        ax1.plot(df_asset.index, df_asset["close"], label="Close", color="white")
        ax1.plot(df_asset.index, df_asset["ema_fast"], label="EMA Fast", alpha=0.7)
        ax1.plot(df_asset.index, df_asset["ema_slow"], label="EMA Slow", alpha=0.7)
        ax1.set_ylabel("Price (USD, dummy)")
        ax1.legend(loc="upper left")
        ax1.grid(True, alpha=0.2)

        ax2.plot(df_asset.index, df_asset["rsi"], label="RSI", color="orange")
        ax2.axhline(30, color="green", linestyle="--", alpha=0.5)
        ax2.axhline(70, color="red", linestyle="--", alpha=0.5)
        ax2.set_ylabel("RSI")
        ax2.grid(True, alpha=0.2)
        fig.tight_layout()
        st.pyplot(fig)

    with col_info:
        st.caption("Integrasi TradingView / charting library nyata dapat ditambahkan lewat iframe atau API di masa depan.")
        rt_price = fetch_realtime_price_dummy(asset)
        st.metric("Harga Terakhir (dummy)", f"{rt_price['last']:.2f} USD")
        st.metric("Spread (dummy)", f"{rt_price['ask'] - rt_price['bid']:.2f} USD")

    st.markdown("#### Order Management (dummy)")
    col_o1, col_o2, col_o3, col_o4 = st.columns(4)
    with col_o1:
        order_type = st.selectbox(
            "Tipe Order",
            ["Market", "Limit", "Trailing Stop", "OCO"],
        )
    with col_o2:
        entry_price = st.number_input("Entry Price (USD, dummy)", value=float(rt_price["last"]), step=1.0)
    with col_o3:
        stop_loss_price = st.number_input("Stop Loss (USD, dummy)", value=float(rt_price["last"] * 0.98), step=1.0)
    with col_o4:
        target_price = st.number_input("Target Profit (USD, dummy)", value=float(rt_price["last"] * 1.02), step=1.0)

    if st.button(local_text("order_simulation", lang)):
        position_size = calculate_position_size(
            account_balance=global_cfg["initial_capital"],
            risk_pct=global_cfg["risk_pct"],
            entry_price=entry_price,
            stop_loss_price=stop_loss_price,
        )
        rr_ratio = (target_price - entry_price) / max(entry_price - stop_loss_price, 1e-6)
        st.info(
            f"Perkiraan size posisi: **{position_size:.4f} {asset}** "
            f"(risk {global_cfg['risk_pct']*100:.2f}% per trade, R:R ≈ {rr_ratio:.2f}).\n\n"
            "_Order ini hanya simulasi (dummy), tidak terkoneksi ke exchange mana pun._"
        )

    st.markdown("#### Real-Time Alerts (dummy email / Slack)")
    col_a1, col_a2, col_a3 = st.columns(3)
    with col_a1:
        alert_email = st.text_input("Email untuk alert (dummy)", value="")
    with col_a2:
        alert_slack = st.text_input("Slack channel / webhook (dummy)", value="")
    with col_a3:
        alert_price = st.number_input("Alert harga (USD, dummy)", value=float(rt_price["last"]), step=1.0)

    if st.button("Set Alert (dummy)"):
        msg = f"[Dummy Alert] {asset} menyentuh {alert_price} USD (simulasi)."
        responses = []
        if alert_email:
            responses.append(send_alert_email_dummy(alert_email, msg))
        if alert_slack:
            responses.append(send_alert_slack_dummy(alert_slack, msg))
        if responses:
            st.success("Alert dummy tersimpan (tidak ada email/Slack sungguhan yang dikirim).")
        else:
            st.info("Isi email atau Slack untuk menyimpan alert (dummy).")

    st.markdown("#### Sentiment Analysis (CryptoPanic / sosial media dummy)")
    sent_raw = fetch_sentiment_dummy(asset)
    sentiment_score = sent_raw["news_positive"] * 0.6 + sent_raw["social_hype"] * 0.4
    st.write(f"Sentiment Score (0–100, dummy): **{sentiment_score:.1f}**")
    st.progress(min(int(sentiment_score), 100))
    if sentiment_score < 50:
        st.warning("Sentiment < 50: pasar relatif lemah / risk-off. Pertimbangkan mengurangi size posisi.")

    st.markdown("#### Likuiditas & On-Chain (dummy)")
    liq = fetch_liquidity_snapshot_dummy(asset)
    onchain_glassnode = fetch_onchain_dummy(asset)
    onchain_local = simulate_onchain_flow(asset)

    col_l1, col_l2 = st.columns(2)
    with col_l1:
        st.write("Likuiditas dummy per exchange")
        st.bar_chart(
            {
                "Binance": [liq["binance_liquidity"]],
                "OKX": [liq["okx_liquidity"]],
                "Bybit": [liq["bybit_liquidity"]],
            }
        )
    with col_l2:
        st.write("On-chain Flow (kg, dummy)")
        st.metric("Inflow (Glassnode dummy)", f"{onchain_glassnode['exchange_inflow']:.1f} kg")
        st.metric("Outflow (Glassnode dummy)", f"{onchain_glassnode['exchange_outflow']:.1f} kg")
        st.metric("Net Flow (local dummy)", f"{onchain_local['net_flow_kg']:.1f} kg")
        st.caption(f"Tekanan pasar: {onchain_local['pressure']}")


def render_evaluation_tab(
    lang: str,
    global_cfg: Dict,
    market_data: Dict[str, pd.DataFrame],
    planning_state: Dict,
) -> None:
    st.subheader(local_text("evaluation", lang))

    backtest_result: BacktestResult | None = planning_state.get("backtest_result")
    asset = planning_state.get("asset", "BTC")
    corr_matrix = planning_state.get("corr_matrix")
    journal_df = planning_state.get("journal_df")
    metrics = planning_state.get("metrics", {})

    if backtest_result is None:
        st.info("Jalankan backtest di tab Perencanaan terlebih dahulu untuk melihat evaluasi.")
        return

    st.markdown("#### Trading Journal Otomatis (dummy)")
    st.dataframe(journal_df, use_container_width=True, height=240)

    st.markdown("#### Performance Analytics")
    col_p1, col_p2, col_p3 = st.columns(3)
    col_p1.metric("Win Rate (%)", f"{backtest_result.win_rate:.2f}")
    col_p2.metric(
        "Profit Factor",
        f"{backtest_result.profit_factor:.2f}"
        if np.isfinite(backtest_result.profit_factor)
        else "∞",
    )
    col_p3.metric("Max Drawdown (%)", f"{backtest_result.max_drawdown:.2f}")

    col_p4, col_p5 = st.columns(2)
    with col_p4:
        if not backtest_result.trades.empty:
            wins = backtest_result.trades[backtest_result.trades["net_pnl"] > 0]
            losses = backtest_result.trades[backtest_result.trades["net_pnl"] < 0]
            st.write("Distribusi Win/Loss (jumlah trade)")
            st.bar_chart(
                {
                    "Menang": [len(wins)],
                    "Kalah": [len(losses)],
                }
            )
    with col_p5:
        st.write("Kurva Ekuitas (ringkas)")
        fig, ax = plt.subplots(figsize=(5, 2.5))
        backtest_result.equity_curve.plot(ax=ax, color="cyan")
        ax.grid(True, alpha=0.3)
        st.pyplot(fig)

    st.markdown("#### Correlation Matrix (BTC / ETH / USD index)")
    if corr_matrix is None:
        corr_matrix, _ = calculate_correlation_matrix(
            market_data["BTC"], market_data["ETH"], market_data["USD"]
        )
    fig, ax = plt.subplots(figsize=(4, 3))
    cax = ax.imshow(corr_matrix.values, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(len(corr_matrix.columns)))
    ax.set_yticks(range(len(corr_matrix.index)))
    ax.set_xticklabels(corr_matrix.columns)
    ax.set_yticklabels(corr_matrix.index)
    fig.colorbar(cax)
    st.pyplot(fig)

    st.markdown("#### Decision Support & Optimization")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        new_risk = st.slider(
            "Simulasi risiko baru (%)",
            min_value=0.25,
            max_value=3.0,
            value=global_cfg["risk_pct"] * 100,
            step=0.25,
        )
        new_style = st.selectbox(
            "Simulasi gaya trading",
            ["Scalping", "Day", "Swing", "Position"],
            index=["Scalping", "Day", "Swing", "Position"].index(global_cfg["style"]),
        )
        new_tf = st.selectbox(
            "Simulasi timeframe",
            ["1m", "1h", "1d", "1w"],
            index=["1m", "1h", "1d", "1w"].index(global_cfg["timeframe"]),
        )
    with col_s2:
        scenario = scenario_simulation(
            base_win_rate=backtest_result.win_rate,
            base_profit_factor=backtest_result.profit_factor,
            base_return_pct=backtest_result.strategy_return_pct,
            new_risk_pct=new_risk / 100.0,
            base_risk_pct=global_cfg["risk_pct"],
            style=new_style,
            timeframe=new_tf,
        )
        st.write("Hasil simulasi (what-if):")
        st.metric("Win rate simulasi", f"{scenario['simulated_win_rate']:.2f}%")
        st.metric("Profit factor simulasi", f"{scenario['simulated_profit_factor']:.2f}")
        st.metric("Return simulasi (%)", f"{scenario['simulated_return_pct']:.2f}")

    opt = optimize_position_sizing_with_pulp(
        base_win_rate=backtest_result.win_rate,
        base_profit_factor=backtest_result.profit_factor,
    )
    if opt["available"]:
        st.success(
            f"Optimasi PuLP: rekomendasi risk per trade sekitar **{opt['optimal_risk_pct']*100:.2f}%** "
            f"dengan expected relative profit {opt['expected_relative_profit']:.4f} (skala relatif)."
        )
    else:
        st.info(opt["message"])

    st.markdown("#### Rekomendasi Actionable (heuristik)")
    recos = []
    if backtest_result.win_rate < 50:
        recos.append(
            "Win rate di bawah 50%. Pertimbangkan menambah konfirmasi seperti sentimen > 60 "
            "atau filter trend menggunakan EMA yang lebih lambat."
        )
    else:
        recos.append(
            "Win rate di atas 50%. Fokus pada konsistensi eksekusi dan pengurangan biaya (fee) "
            "untuk mengoptimalkan profit factor."
        )
    if backtest_result.max_drawdown < -20:
        recos.append(
            "Drawdown cukup dalam (>20%). Kurangi size posisi 10–20% dan perketat stop loss "
            "untuk menjaga risiko portofolio."
        )
    if backtest_result.profit_factor < 1.2:
        recos.append(
            "Profit factor rendah. Evaluasi ulang rasio take profit vs stop loss, "
            "dan hindari entry saat volatilitas ekstrem tanpa kompensasi reward."
        )

    for r in recos:
        st.write(f"- {r}")

    carbon = estimate_carbon_impact_dummy(num_calculations=2000)
    st.caption(
        f"Perkiraan jejak karbon komputasi (dummy): ~{carbon['estimated_grams_co2']:.2f} g CO₂ "
        f"per sesi analitik."
    )

    st.markdown(f"### {local_text('exports', lang)}")
    metrics_df = build_backtest_summary_dataframe(metrics)
    trades_df = backtest_result.trades
    sheets = {
        "metrics": metrics_df,
        "trades": trades_df,
        "journal": journal_df,
        "correlation": corr_matrix,
    }

    col_e1, col_e2, col_e3 = st.columns(3)
    with col_e1:
        csv_bytes = dataframe_to_csv_bytes(trades_df if not trades_df.empty else metrics_df)
        st.download_button(
            "Download CSV (trades / metrics)",
            data=csv_bytes,
            file_name=f"crypto_trading_analyzer_{asset}_backtest.csv",
            mime="text/csv",
        )
    with col_e2:
        excel_bytes = dataframes_to_excel_bytes(sheets)
        st.download_button(
            "Download Excel (semua sheet)",
            data=excel_bytes,
            file_name=f"crypto_trading_analyzer_{asset}_backtest.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    with col_e3:
        pdf_bytes = create_pdf_report_bytes(
            title=f"Crypto Trading Analyzer – {asset} Backtest Report",
            author="Ary HH",
            metrics={k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))},
            language="ID" if lang == "ID" else "EN",
        )
        st.download_button(
            "Download PDF Report",
            data=pdf_bytes,
            file_name=f"crypto_trading_analyzer_{asset}_report.pdf",
            mime="application/pdf",
        )


def main():
    lang = st.sidebar.selectbox("Bahasa / Language", options=["ID", "EN"], index=0)
    render_global_header(lang)
    global_cfg = render_global_inputs(lang)

    market_data = load_market_data(global_cfg["timeframe"])

    tab_plan, tab_exec, tab_eval = st.tabs(
        [
            f"1. {local_text('planning', lang)}",
            f"2. {local_text('execution', lang)}",
            f"3. {local_text('evaluation', lang)}",
        ]
    )

    with tab_plan:
        planning_state = render_planning_tab(lang, global_cfg, market_data)
    with tab_exec:
        render_execution_tab(lang, global_cfg, market_data, planning_state)
    with tab_eval:
        render_evaluation_tab(lang, global_cfg, market_data, planning_state)

    st.markdown("---")
    st.markdown(f"<footer aria-label='Footer credit'>{local_text('footer', lang)}</footer>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()

