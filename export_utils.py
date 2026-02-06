from io import BytesIO
from typing import Dict, Tuple

import pandas as pd
from fpdf import FPDF


def build_backtest_summary_dataframe(metrics: Dict[str, float]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Metric": list(metrics.keys()),
            "Value": list(metrics.values()),
        }
    )


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def dataframes_to_excel_bytes(sheets: Dict[str, pd.DataFrame]) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, index=False, sheet_name=name[:31])
    buffer.seek(0)
    return buffer.read()


def _to_latin1_safe(text: str) -> str:
    """
    FPDF default core fonts hanya mendukung Latin-1.
    Fungsi ini menghapus / mengganti karakter di luar Latin-1
    agar tidak memicu FPDFUnicodeEncodingException.
    """
    return text.encode("latin-1", "replace").decode("latin-1")


def create_pdf_report_bytes(
    title: str,
    author: str,
    metrics: Dict[str, float],
    language: str = "ID",
) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, _to_latin1_safe(title), ln=True)

    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 8, _to_latin1_safe(f"Author: {author}"), ln=True)
    pdf.ln(4)

    if language == "ID":
        pdf.multi_cell(
            0,
            5,
            _to_latin1_safe(
                "Ringkasan strategi dan performa backtest (estimasi, bukan saran trading)."
            ),
        )
    else:
        pdf.multi_cell(
            0,
            5,
            _to_latin1_safe(
                "Strategy and backtest performance summary (estimates, not trading advice)."
            ),
        )

    pdf.ln(6)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, "Metrix / Metrics", ln=True)
    pdf.set_font("Arial", "", 10)

    for k, v in metrics.items():
        pdf.cell(60, 6, _to_latin1_safe(str(k)), border=0)
        pdf.cell(0, 6, _to_latin1_safe(str(v)), ln=True)

    buffer = BytesIO()
    pdf.output(buffer)
    buffer.seek(0)
    return buffer.read()

