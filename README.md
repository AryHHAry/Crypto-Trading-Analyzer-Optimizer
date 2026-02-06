## Crypto Trading Analyzer Optimizer

SaaS prototype / web app sederhana berbasis **Streamlit** untuk analisa trading kripto (BTC & ETH) secara komprehensif, mengintegrasikan siklus **Perencanaan – Eksekusi – Evaluasi** dalam satu dashboard.

Fokus utama:

- **Perencanaan**: strategy builder (RSI/MACD/EMA), backtesting sederhana, risk management calculator, on-chain flow dummy.
- **Eksekusi**: advanced charting (price + indikator), order management dummy (market/limit/trailing/OCO), real-time alert dummy (email/Slack), sentiment analysis dummy.
- **Evaluasi**: trading journal otomatis (dummy), performance analytics (kurva ekuitas, max drawdown, risk-to-reward), correlation matrix BTC/ETH/USD index, benchmarking vs IHSG +10%.
- **Optimasi**: simulasi skenario (what-if), optimasi sederhana dengan PuLP (risk <2%, win rate >50%), rekomendasi heuristik, estimasi karbon (dummy) untuk konteks ESG.

Semua data bersifat **dummy** dengan formula sederhana namun realistis (terinspirasi praktik umum TradingView / Glassnode / Coinglass 2023–2026). Aplikasi ini **tidak terhubung ke exchange mana pun** dan **bukan** alat trading live.

### Fitur Utama

- **Input umum**: nama user (default Anonymous), tanggal (default hari ini), modal awal (default Rp 10 juta), gaya trading (Scalping/Day/Swing/Position), timeframe (1m/1h/1d/1w), risiko per trade.
- **Perencanaan**:
  - Strategy builder RSI + EMA, mudah di-extend ke algoritma custom / AI.
  - Backtesting long-only sederhana atas data dummy BTC/ETH.
  - Perhitungan: win rate, profit factor, max drawdown, risk-to-reward, kurva ekuitas.
  - On-chain insights dan liquidity snapshot dummy (Glassnode/Binance/OKX/Bybit-style).
- **Eksekusi**:
  - Grafik harga dengan overlay EMA dan sub-plot RSI.
  - Simulasi order (limit/market/trailing stop/OCO) dengan risk-based position sizing.
  - Alert dummy via email / Slack (tidak mengirim apa pun, hanya preview).
  - Sentiment score dummy berbasis kombinasi news & social hype.
- **Evaluasi**:
  - Trading journal otomatis dari hasil backtest (entry/exit/size/PnL).
  - Performance analytics & distribusi win/loss.
  - Correlation matrix (BTC, ETH, USD index) dan visual heatmap.
  - Simulasi skenario (what-if) untuk risk/style/timeframe.
  - Optimasi sederhana dengan PuLP untuk rekomendasi risk per trade.
  - Ekspor **CSV, Excel, dan PDF** untuk laporan & analisa lanjutan.
- **Integrasi masa depan (hook)**:
  - Placeholder/hook untuk Binance/OKX/Bybit/Coingecko, TradingView, Glassnode, CryptoPanic, email/Slack, Zapier, dsb (file `api_hooks.py`).
  - Logging anonim sederhana (`logging_utils.py`) untuk agregasi insight penggunaan (misal tren win rate BTC Indonesia).

### Cara Menjalankan Secara Lokal

1. **Siapkan lingkungan Python**

   - Disarankan Python 3.10+.
   - (Opsional) Buat virtual environment:

     ```bash
     python -m venv .venv
     .venv\Scripts\activate  # di Windows
     ```

2. **Install dependency**

   Di direktori proyek:

   ```bash
   pip install -r requirements.txt
   ```

   Catatan:

   - Paket seperti `TA-Lib` dan `codecarbon` mungkin membutuhkan dependency sistem tambahan (C library / compiler). Jika instalasi sulit, Anda tetap bisa menjalankan aplikasi; kode sudah menyediakan fallback sederhana untuk indikator dan estimasi karbon.

3. **Jalankan aplikasi Streamlit**

   Di direktori proyek:

   ```bash
   streamlit run app.py
   ```

   Aplikasi akan terbuka di browser (biasanya `http://localhost:8501`).

### Struktur Proyek Singkat

- `app.py` – Entry point Streamlit, UI utama (Perencanaan/Eksekusi/Evaluasi), visualisasi, simulasi, ekspor.
- `analytics.py` – Modul analitik: dummy market data, indikator, backtest, risk calculator, correlation matrix, sentiment, on-chain flow, skenario, optimasi PuLP, ESG dummy.
- `export_utils.py` – Utilitas ekspor CSV/Excel/PDF untuk backtest, journal, dan metrik.
- `api_hooks.py` – Hook integrasi API eksternal (Binance/OKX/Coingecko/TradingView/Glassnode/CryptoPanic/email/Slack/Zapier) versi dummy.
- `logging_utils.py` – Logging anonim sederhana ke `usage_logs.csv`.

### Vision & Roadmap

Tools ini dirancang sebagai **micro SaaS Crypto Trading Analyzer untuk Indonesia**, dengan tujuan:

- Membantu trader individu, freelancer, dan small business mengoptimasi siklus trading BTC/ETH end-to-end.
- Menjadi fondasi untuk:
  - Edukasi trader (simulasi & cheat sheet strategi).
  - Optimasi campaign marketing dan konten edukasi berbasis data aggregate anonim.
  - Ekspansi ke **full trading platform** dengan:
    - AI prediksi tren,
    - automated order / copy-trading,
    - integrasi regulator & laporan kepatuhan (misal Bappebti),
    - dukungan multi-asset (lebih dari BTC/ETH).

Aplikasi ini bersifat **prototype non-open-source**:

- Tidak ada lisensi open-source yang melekat.
- Tidak ada mekanisme kontribusi publik atau governance komunitas.
- Seluruh hak pengembangan, branding, dan komersialisasi berada pada pemilik proyek.

### Catatan Legal

- Semua data di sini adalah **dummy** dan hanya untuk tujuan edukasi / prototyping.
- Bukan saran investasi, bukan rekomendasi jual/beli aset apa pun.
- Pengguna bertanggung jawab penuh atas keputusan trading masing-masing.

---

**Author**: Created by Ary HH (`aryhharyanto@proton.me`) – Untuk crypto trading analyzer optimizer Indonesia.  
Prototype ini dapat dikembangkan lebih lanjut menjadi produk SaaS komersial dengan branding dan model bisnis yang sesuai (misal subscription MRR ala Glassnode/Coinglass). 

