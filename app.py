import io
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="국내 주식 대시보드", page_icon="📈", layout="wide")

STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "POSCO홀딩스": "005490.KS",
    "카카오": "035720.KS",
    "NAVER": "035420.KS",
    "기아": "000270.KS",
    "셀트리온": "068270.KS",
}


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=True, encoding="utf-8-sig").encode("utf-8-sig")


def to_excel(data: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, df in data.items():
            df.to_excel(writer, sheet_name=name[:31])
    return buf.getvalue()


def fig_to_png(fig) -> bytes:
    return fig.to_image(format="png", width=1200, height=500, scale=2)


st.title("📈 국내 주식 대시보드")
st.markdown("---")

# 사이드바
with st.sidebar:
    st.header("⚙️ 설정")
    period_options = {"1개월": "1mo", "3개월": "3mo", "6개월": "6mo", "1년": "1y", "2년": "2y"}
    selected_period_label = st.selectbox("조회 기간", list(period_options.keys()), index=2)
    selected_period = period_options[selected_period_label]

    selected_stocks = st.multiselect(
        "종목 선택",
        list(STOCKS.keys()),
        default=list(STOCKS.keys())[:5],
    )

    chart_type = st.radio("차트 유형", ["캔들차트", "라인차트"])

    st.markdown("---")
    st.caption("데이터 출처: Yahoo Finance")


@st.cache_data(ttl=300)
def load_stock_data(tickers: dict, period: str):
    data = {}
    for name, ticker in tickers.items():
        try:
            df = yf.download(ticker, period=period, progress=False, auto_adjust=True)
            if not df.empty:
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                data[name] = df
        except Exception:
            pass
    return data


@st.cache_data(ttl=300)
def load_current_prices(tickers: dict):
    rows = []
    for name, ticker in tickers.items():
        try:
            t = yf.Ticker(ticker)
            info = t.fast_info
            price = info.last_price
            prev_close = info.previous_close
            if price and prev_close:
                change = price - prev_close
                change_pct = (change / prev_close) * 100
                rows.append({
                    "종목명": name,
                    "현재가": price,
                    "전일대비": change,
                    "등락률(%)": change_pct,
                    "52주 최고": info.year_high,
                    "52주 최저": info.year_low,
                })
        except Exception:
            pass
    return pd.DataFrame(rows)


# ── 현재가 테이블 ──────────────────────────────────────────
st.subheader("📊 주요 종목 현황")
with st.spinner("데이터 불러오는 중..."):
    price_df = load_current_prices(STOCKS)

if not price_df.empty:
    def color_change(val):
        if isinstance(val, float):
            color = "red" if val > 0 else ("blue" if val < 0 else "black")
            return f"color: {color}"
        return ""

    styled = (
        price_df.style
        .format({
            "현재가": "{:,.0f}",
            "전일대비": "{:+,.0f}",
            "등락률(%)": "{:+.2f}%",
            "52주 최고": "{:,.0f}",
            "52주 최저": "{:,.0f}",
        })
        .applymap(color_change, subset=["전일대비", "등락률(%)"])
    )
    st.dataframe(styled, use_container_width=True, height=420)

    # 현재가 테이블 다운로드
    col_csv, col_xlsx, _ = st.columns([1, 1, 5])
    with col_csv:
        st.download_button(
            label="⬇ CSV 다운로드",
            data=to_csv(price_df),
            file_name="주요종목현황.csv",
            mime="text/csv",
        )
    with col_xlsx:
        st.download_button(
            label="⬇ Excel 다운로드",
            data=to_excel({"주요종목현황": price_df}),
            file_name="주요종목현황.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
else:
    st.warning("현재가 데이터를 불러오지 못했습니다.")

st.markdown("---")

# ── 등락률 막대 차트 ──────────────────────────────────────
if not price_df.empty:
    st.subheader("📉 등락률 비교")
    fig_bar = px.bar(
        price_df.sort_values("등락률(%)"),
        x="등락률(%)",
        y="종목명",
        orientation="h",
        color="등락률(%)",
        color_continuous_scale=["#1a6bff", "#cccccc", "#ff3333"],
        color_continuous_midpoint=0,
        text="등락률(%)",
    )
    fig_bar.update_traces(texttemplate="%{text:+.2f}%", textposition="outside")
    fig_bar.update_layout(height=400, showlegend=False, coloraxis_showscale=False)
    st.plotly_chart(fig_bar, use_container_width=True)

    st.download_button(
        label="⬇ 등락률 차트 PNG 저장",
        data=fig_to_png(fig_bar),
        file_name="등락률비교.png",
        mime="image/png",
    )

st.markdown("---")

# ── 개별 종목 차트 ────────────────────────────────────────
hist_data = {}
if selected_stocks:
    st.subheader(f"📈 종목별 주가 차트 ({selected_period_label})")
    selected_tickers = {k: STOCKS[k] for k in selected_stocks}

    with st.spinner("차트 데이터 불러오는 중..."):
        hist_data = load_stock_data(selected_tickers, selected_period)

    tabs = st.tabs(list(selected_stocks))
    for i, name in enumerate(selected_stocks):
        with tabs[i]:
            if name not in hist_data:
                st.error(f"{name} 데이터를 불러오지 못했습니다.")
                continue
            df = hist_data[name]

            if chart_type == "캔들차트":
                fig = go.Figure(data=[
                    go.Candlestick(
                        x=df.index,
                        open=df["Open"],
                        high=df["High"],
                        low=df["Low"],
                        close=df["Close"],
                        name=name,
                        increasing_line_color="#ff3333",
                        decreasing_line_color="#1a6bff",
                    )
                ])
            else:
                fig = go.Figure(data=[
                    go.Scatter(
                        x=df.index,
                        y=df["Close"],
                        mode="lines",
                        name=name,
                        line=dict(color="#ff6600", width=2),
                    )
                ])

            fig.update_layout(
                title=f"{name} 주가",
                xaxis_title="날짜",
                yaxis_title="가격 (원)",
                height=450,
                xaxis_rangeslider_visible=False,
            )
            st.plotly_chart(fig, use_container_width=True)

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("시작가", f"{df['Close'].iloc[0]:,.0f}원")
            col2.metric("최근 종가", f"{df['Close'].iloc[-1]:,.0f}원")
            col3.metric("기간 최고", f"{df['High'].max():,.0f}원")
            col4.metric("기간 최저", f"{df['Low'].min():,.0f}원")

            # 개별 종목 다운로드
            st.markdown("**데이터 다운로드**")
            dl1, dl2, dl3, *_ = st.columns([1, 1, 1, 4])
            with dl1:
                st.download_button(
                    label="⬇ CSV",
                    data=to_csv(df),
                    file_name=f"{name}_{selected_period_label}.csv",
                    mime="text/csv",
                    key=f"csv_{name}",
                )
            with dl2:
                st.download_button(
                    label="⬇ Excel",
                    data=to_excel({name: df}),
                    file_name=f"{name}_{selected_period_label}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"xlsx_{name}",
                )
            with dl3:
                st.download_button(
                    label="⬇ PNG",
                    data=fig_to_png(fig),
                    file_name=f"{name}_{selected_period_label}.png",
                    mime="image/png",
                    key=f"png_{name}",
                )

st.markdown("---")

# ── 정규화 비교 차트 ──────────────────────────────────────
if selected_stocks and hist_data:
    st.subheader("📊 종가 정규화 비교 (기간 시작=100)")
    fig_norm = go.Figure()
    for name in selected_stocks:
        if name in hist_data:
            close = hist_data[name]["Close"]
            norm = close / close.iloc[0] * 100
            fig_norm.add_trace(go.Scatter(x=norm.index, y=norm, mode="lines", name=name))
    fig_norm.update_layout(
        xaxis_title="날짜",
        yaxis_title="정규화 지수",
        height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    st.plotly_chart(fig_norm, use_container_width=True)

    # 정규화 차트 + 전체 데이터 통합 다운로드
    col_png, col_all_csv, col_all_xlsx, _ = st.columns([1, 1, 1, 4])
    with col_png:
        st.download_button(
            label="⬇ 차트 PNG",
            data=fig_to_png(fig_norm),
            file_name=f"정규화비교_{selected_period_label}.png",
            mime="image/png",
        )

    # 전체 종목 데이터를 하나의 파일로 합치기
    combined_df = pd.concat(
        {name: hist_data[name]["Close"] for name in selected_stocks if name in hist_data},
        axis=1,
    )
    combined_df.columns.name = None
    with col_all_csv:
        st.download_button(
            label="⬇ 전체 CSV",
            data=to_csv(combined_df),
            file_name=f"전체종목_{selected_period_label}.csv",
            mime="text/csv",
        )
    with col_all_xlsx:
        st.download_button(
            label="⬇ 전체 Excel",
            data=to_excel({name: hist_data[name] for name in selected_stocks if name in hist_data}),
            file_name=f"전체종목_{selected_period_label}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
