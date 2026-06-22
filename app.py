import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px


st.set_page_config(
    page_title="해외 주식 10개 대시보드",
    page_icon="📈",
    layout="wide",
)


TICKERS = {
    "Apple": "AAPL",
    "Microsoft": "MSFT",
    "NVIDIA": "NVDA",
    "Amazon": "AMZN",
    "Alphabet": "GOOGL",
    "Meta": "META",
    "Tesla": "TSLA",
    "Broadcom": "AVGO",
    "Netflix": "NFLX",
    "JPMorgan": "JPM",
}


@st.cache_data(ttl=1800)
def load_data():
    rows = []
    price_frames = []

    for name, ticker in TICKERS.items():
        stock = yf.Ticker(ticker)
        history = pd.DataFrame()

        try:
            history = stock.history(period="3mo", auto_adjust=False)
        except Exception:
            history = pd.DataFrame()

        try:
            last_price = float(history["Close"].dropna().iloc[-1])
            prev_price = float(history["Close"].dropna().iloc[-2]) if len(history["Close"].dropna()) > 1 else last_price
            change_pct = ((last_price - prev_price) / prev_price) * 100 if prev_price else 0
            volume = float(history["Volume"].dropna().iloc[-1]) if "Volume" in history and not history["Volume"].dropna().empty else None
        except Exception:
            last_price = None
            change_pct = None
            volume = None

        rows.append(
            {
                "회사": name,
                "티커": ticker,
                "현재가(USD)": last_price,
                "변동률(1D %)": change_pct,
                "거래량": volume,
            }
        )

        if not history.empty:
            tmp = history.reset_index().copy()
            date_col = tmp.columns[0]
            tmp = tmp[[date_col, "Close"]].rename(columns={date_col: "Date"})
            tmp["회사"] = name
            price_frames.append(tmp)

    summary = pd.DataFrame(rows)
    prices = pd.concat(price_frames, ignore_index=True) if price_frames else pd.DataFrame()
    return summary, prices


def fmt_price(v):
    return "-" if pd.isna(v) or v is None else f"${v:,.2f}"


def fmt_pct(v):
    return "-" if pd.isna(v) or v is None else f"{v:+.2f}%"


def fmt_vol(v):
    return "-" if pd.isna(v) or v is None else f"{int(v):,}"


st.title("해외 주식 10개 데이터 대시보드")
st.caption("실시간 또는 최근 시세를 불러와 비교하는 Streamlit 웹페이지입니다.")

summary_df, price_df = load_data()

available = summary_df["회사"].tolist()
selected = st.multiselect("주식 선택", available, default=available[:3])

filtered = summary_df[summary_df["회사"].isin(selected)].copy()

col1, col2, col3 = st.columns(3)
col1.metric("선택 종목 수", len(filtered))
col2.metric("평균 현재가", fmt_price(filtered["현재가(USD)"].mean()))
col3.metric("평균 1일 변동률", fmt_pct(filtered["변동률(1D %)"].mean()))

st.subheader("요약 테이블")
display_df = filtered.copy()
display_df["현재가(USD)"] = display_df["현재가(USD)"].map(fmt_price)
display_df["변동률(1D %)"] = display_df["변동률(1D %)"].map(fmt_pct)
display_df["거래량"] = display_df["거래량"].map(fmt_vol)
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.subheader("주가 추이")
if not price_df.empty and selected:
    chart_df = price_df[price_df["회사"].isin(selected)].copy()
    fig = px.line(chart_df, x="Date", y="Close", color="회사", title="최근 3개월 종가 추이")
    fig.update_layout(legend_title_text="회사", height=520)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("차트를 표시할 데이터가 없습니다.")

st.subheader("데이터 설명")
st.markdown(
    """
    - 데이터 소스: `yfinance`
    - 대상: 미국 대표 해외 주식 10개
    - 갱신: 30분 캐시
    """
)
