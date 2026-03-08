import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import base64
from pathlib import Path
import json

# ─────────────────────────────────────
# 회사명 → 티커 변환
# ─────────────────────────────────────
KR_COMPANY_MAP = {
    "삼성전자": "005930", "sk하이닉스": "000660", "현대차": "005380",
    "현대자동차": "005380", "기아": "000270", "기아차": "000270",
    "lg에너지솔루션": "373220", "셀트리온": "068270", "삼성바이오로직스": "207940",
    "카카오": "035720", "네이버": "035420", "naver": "035420", "kakao": "035720",
    "포스코": "005490", "kb금융": "105560", "신한지주": "055550",
    "lg화학": "051910", "현대모비스": "012330", "삼성sdi": "006400",
    "sk이노베이션": "096770", "한국전력": "015760",
    "크래프톤": "259960", "엔씨소프트": "036570",
}
US_COMPANY_MAP = {
    "google": "GOOGL", "alphabet": "GOOGL", "구글": "GOOGL",
    "apple": "AAPL", "애플": "AAPL",
    "microsoft": "MSFT", "마이크로소프트": "MSFT",
    "nvidia": "NVDA", "엔비디아": "NVDA",
    "tesla": "TSLA", "테슬라": "TSLA",
    "amazon": "AMZN", "아마존": "AMZN",
    "meta": "META", "facebook": "META", "페이스북": "META",
    "netflix": "NFLX", "넷플릭스": "NFLX",
    "visa": "V", "비자": "V",
    "mastercard": "MA", "마스터카드": "MA",
    "jpmorgan": "JPM", "walmart": "WMT", "월마트": "WMT",
    "disney": "DIS", "디즈니": "DIS",
    "coca cola": "KO", "코카콜라": "KO",
    "johnson": "JNJ", "exxon": "XOM",
    "amd": "AMD", "intel": "INTC", "인텔": "INTC",
    "qualcomm": "QCOM", "퀄컴": "QCOM",
    "palantir": "PLTR", "팔란티어": "PLTR",
    "uber": "UBER", "airbnb": "ABNB",
    "spotify": "SPOT", "coinbase": "COIN",
}

@st.cache_data(ttl=86400)
def search_ticker(query):
    q = query.strip().lower()
    if q in KR_COMPANY_MAP:
        return KR_COMPANY_MAP[q] + ".KS"
    if query.strip().isdigit():
        return query.strip() + ".KS"
    if q in US_COMPANY_MAP:
        return US_COMPANY_MAP[q]
    upper = query.strip().upper()
    if upper.isalpha() and 1 <= len(upper) <= 5:
        return upper
    try:
        results = yf.Search(query, max_results=8)
        quotes  = results.quotes
        if quotes:
            for r in quotes:
                if r.get("exchange","") in ["NMS","NYQ","NGM","PCX","ASE"]:
                    return r.get("symbol", upper)
            return quotes[0].get("symbol", upper)
    except:
        pass
    return upper

SECTOR_PEERS = {
    "반도체": ["005930.KS","000660.KS","042700.KS","023590.KS","036570.KS"],
    "바이오": ["068270.KS","207940.KS","128940.KS","069620.KS","145020.KS"],
    "금융":   ["105560.KS","055550.KS","086790.KS","139130.KS","024110.KS"],
    "자동차": ["005380.KS","000270.KS","012330.KS","011210.KS","204320.KS"],
    "에너지": ["010950.KS","096770.KS","267250.KS","078930.KS","011070.KS"],
    "Technology":             ["AAPL","MSFT","NVDA","AMD","INTC","QCOM","AVGO","TXN","MU","AMAT"],
    "Healthcare":             ["JNJ","PFE","UNH","ABBV","MRK","TMO","ABT","DHR","BMY","AMGN"],
    "Financials":             ["JPM","BAC","WFC","GS","MS","C","BLK","AXP","V","MA"],
    "Consumer Discretionary": ["AMZN","TSLA","HD","MCD","NKE","SBUX","TGT","LOW","GM","F"],
    "Energy":                 ["XOM","CVX","COP","SLB","EOG","MPC","PSX","VLO","OXY","HAL"],
    "Communication Services": ["GOOGL","META","NFLX","DIS","CMCSA","T","VZ","TMUS","SNAP","PINS"],
    "Industrials":            ["BA","HON","UPS","CAT","LMT","RTX","DE","MMM","GE","FDX"],
    "Consumer Staples":       ["PG","KO","PEP","WMT","COST","PM","MO","CL","KHC","GIS"],
    "Real Estate":            ["AMT","PLD","CCI","EQIX","PSA","DLR","O","WELL","AVB","EQR"],
    "Utilities":              ["NEE","DUK","SO","D","AEP","EXC","SRE","PCG","ED","XEL"],
    "Materials":              ["LIN","APD","SHW","FCX","NEM","NUE","VMC","MLM","DOW","DD"],
}

# ─────────────────────────────────────
# 관심 종목 저장/불러오기 (로컬 파일)
# ─────────────────────────────────────
WATCHLIST_FILE = Path("watchlist.json")

def load_watchlist():
    if WATCHLIST_FILE.exists():
        try:
            return json.loads(WATCHLIST_FILE.read_text(encoding="utf-8"))
        except:
            return []
    return []

def save_watchlist(watchlist):
    WATCHLIST_FILE.write_text(
        json.dumps(watchlist, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

def add_to_watchlist(ticker, company, score, grade, opinion):
    wl = load_watchlist()
    # 중복 방지
    wl = [w for w in wl if w["ticker"] != ticker]
    wl.append({
        "ticker":  ticker,
        "company": company,
        "score":   score,
        "grade":   grade,
        "opinion": opinion,
    })
    save_watchlist(wl)

def remove_from_watchlist(ticker):
    wl = load_watchlist()
    wl = [w for w in wl if w["ticker"] != ticker]
    save_watchlist(wl)

# ─────────────────────────────────────
# 데이터 수집
# ─────────────────────────────────────
def safe_get(info, *keys):
    for key in keys:
        val = info.get(key)
        if val is not None:
            try:
                f = float(val)
                if not np.isnan(f) and f != 0:
                    return f
            except:
                continue
    return None

@st.cache_data(ttl=3600)
def get_stock_info(ticker_symbol):
    ticker = yf.Ticker(ticker_symbol)
    info   = ticker.info
    hist   = ticker.history(period="3y")
    if not hist.empty:
        try:
            hist.index = hist.index.tz_convert(None)
        except:
            hist.index = hist.index.tz_localize(None)
    enriched = dict(info)
    if not safe_get(info, "trailingPE", "forwardPE"):
        try:
            price = info.get("currentPrice") or info.get("regularMarketPrice")
            eps   = info.get("trailingEps") or info.get("forwardEps")
            if price and eps and float(eps) > 0:
                enriched["_calcPE"] = float(price) / float(eps)
        except:
            pass
    if not safe_get(info, "priceToBook"):
        try:
            price = info.get("currentPrice") or info.get("regularMarketPrice")
            bvps  = info.get("bookValue")
            if price and bvps and float(bvps) > 0:
                enriched["_calcPB"] = float(price) / float(bvps)
        except:
            pass
    if not safe_get(info, "returnOnEquity"):
        try:
            ni = info.get("netIncomeToCommon")
            eq = info.get("totalStockholderEquity") or info.get("stockholdersEquity")
            if ni and eq and float(eq) > 0:
                enriched["_calcROE"] = float(ni) / float(eq)
        except:
            pass
    return enriched, hist

@st.cache_data(ttl=3600)
def get_peers_data(sector, exclude_ticker):
    peers = SECTOR_PEERS.get(sector, [])
    data  = []
    for p in peers:
        if p == exclude_ticker:
            continue
        try:
            info = yf.Ticker(p).info
            per  = safe_get(info, "trailingPE", "forwardPE")
            pbr  = safe_get(info, "priceToBook")
            roe  = safe_get(info, "returnOnEquity")
            data.append({
                "PER":    per,
                "PBR":    pbr,
                "ROE":    roe,
                "Debt":   safe_get(info, "debtToEquity"),
                "OpMgn":  safe_get(info, "operatingMargins", "grossMargins"),
                "RevGrw": safe_get(info, "revenueGrowth", "earningsGrowth"),
                "EpsGrw": safe_get(info, "earningsGrowth", "revenueGrowth"),
                "CurrRt": safe_get(info, "currentRatio", "quickRatio"),
            })
        except:
            continue
    return pd.DataFrame(data)

# ─────────────────────────────────────
# 점수 계산
# ─────────────────────────────────────
def relative_score(value, peer_values, higher_is_better=True, max_pts=10):
    vals = []
    for v in peer_values:
        try:
            f = float(v)
            if not np.isnan(f):
                vals.append(f)
        except:
            continue
    if value is None:
        return max_pts // 2
    try:
        value = float(value)
        if np.isnan(value):
            return max_pts // 2
    except:
        return max_pts // 2
    vals.append(value)
    vals  = sorted(vals, reverse=higher_is_better)
    rank  = vals.index(value) + 1
    score = round((1 - (rank - 1) / len(vals)) * max_pts)
    return max(1, min(score, max_pts))

def calc_financial_score(info, peers_df):
    per    = safe_get(info, "trailingPE",  "forwardPE",    "_calcPE")
    pbr    = safe_get(info, "priceToBook", "_calcPB")
    roe    = safe_get(info, "returnOnEquity", "_calcROE")
    debt   = safe_get(info, "debtToEquity")
    opmgn  = safe_get(info, "operatingMargins", "grossMargins", "ebitdaMargins")
    revgrw = safe_get(info, "revenueGrowth",  "earningsGrowth")
    epsgrw = safe_get(info, "earningsGrowth", "revenueGrowth")
    currrt = safe_get(info, "currentRatio",   "quickRatio")

    def peer(col):
        return peers_df[col].dropna().tolist() if (peers_df is not None and col in peers_df) else []

    scores = {
        "PER":      relative_score(per,    peer("PER"),    False, 10),
        "PBR":      relative_score(pbr,    peer("PBR"),    False, 10),
        "ROE":      relative_score(roe,    peer("ROE"),    True,  10),
        "부채비율":  relative_score(debt,   peer("Debt"),   False, 10),
        "영업이익률": relative_score(opmgn,  peer("OpMgn"), True,  10),
        "매출성장률": relative_score(revgrw, peer("RevGrw"), True,  10),
        "EPS성장률": relative_score(epsgrw, peer("EpsGrw"), True,  10),
        "유동비율":  relative_score(currrt, peer("CurrRt"), True,  10),
    }
    raw = {
        "PER": per, "PBR": pbr, "ROE": roe, "부채비율": debt,
        "영업이익률": opmgn, "매출성장률": revgrw,
        "EPS성장률": epsgrw, "유동비율": currrt,
    }
    source = {
        "PER":  "예상PER"  if not safe_get(info,"trailingPE") and safe_get(info,"forwardPE","_calcPE") else "PER",
        "PBR":  "계산PBR"  if not safe_get(info,"priceToBook") and safe_get(info,"_calcPB") else "PBR",
        "ROE":  "계산ROE"  if not safe_get(info,"returnOnEquity") and safe_get(info,"_calcROE") else "ROE",
        "영업이익률": "총이익률" if not safe_get(info,"operatingMargins") else "영업이익률",
    }
    return sum(scores.values()), scores, raw, source

def calc_ai_score(scores, raw):
    score = 0
    if scores["ROE"] >= 7 and scores["영업이익률"] >= 7:   score += 8
    elif scores["ROE"] >= 5 or scores["영업이익률"] >= 5:  score += 5
    else:                                                    score += 2
    if scores["매출성장률"] >= 7 and scores["EPS성장률"] >= 7:  score += 7
    elif scores["매출성장률"] >= 5 or scores["EPS성장률"] >= 5: score += 4
    else:                                                         score += 1
    if scores["부채비율"] >= 7 and scores["유동비율"] >= 7:   score += 5
    elif scores["부채비율"] >= 5 or scores["유동비율"] >= 5:  score += 3
    else:                                                       score += 1
    return max(0, min(score, 20))

def get_grade_opinion(score):
    if score >= 85:
        return "S","🏆","#C9A84C","강력 매수","🟢","섹터 내 최상위 재무 수준입니다. 적극적인 매수를 고려할 만합니다."
    if score >= 70:
        return "A","⭐","#C9A84C","매수","🟢","재무 지표가 섹터 평균을 상회합니다. 분할 매수 전략이 유효합니다."
    if score >= 55:
        return "B","✅","#A0A0A0","중립 / 소량 매수","🟡","평균 수준의 재무 건전성입니다. 리스크 관리하며 소량 접근을 추천합니다."
    if score >= 40:
        return "C","⚠️","#A0A0A0","관망","🟡","섹터 대비 재무 지표가 다소 약합니다. 개선 신호 확인 후 진입을 권장합니다."
    return "D","❌","#8B2222","매도 / 투자 주의","🔴","재무 지표가 섹터 하위권입니다. 보유 중이라면 손절 기준을 재점검하세요."

# ─────────────────────────────────────
# 차트
# ─────────────────────────────────────
PERIOD_LABELS = ["1주","1개월","3개월","6개월","1년","3년"]
PERIOD_DAYS   = {"1주":7,"1개월":30,"3개월":90,"6개월":180,"1년":365,"3년":1095}

def draw_chart(hist, company_name, period_label):
    if hist is None or hist.empty:
        return None
    days     = PERIOD_DAYS[period_label]
    cutoff   = hist.index[-1] - pd.Timedelta(days=days)
    filtered = hist[hist.index >= cutoff]
    if filtered.empty or len(filtered) < 2:
        return None
    close = filtered["Close"]
    ma20  = close.rolling(min(20, len(close))).mean()
    ma60  = close.rolling(min(60, len(close))).mean()
    fig   = make_subplots(rows=2, cols=1, shared_xaxes=True,
                          row_heights=[0.72,0.28], vertical_spacing=0.04)
    fig.add_trace(go.Candlestick(
        x=filtered.index, open=filtered["Open"], high=filtered["High"],
        low=filtered["Low"], close=close, name="주가",
        increasing_line_color="#C9A84C", decreasing_line_color="#4B7BFF"
    ), row=1, col=1)
    fig.add_trace(go.Scatter(x=filtered.index, y=ma20, name="MA20",
        line=dict(color="#E8D5A3", width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=filtered.index, y=ma60, name="MA60",
        line=dict(color="#8B6914", width=1.5)), row=1, col=1)
    colors = ["#C9A84C" if c >= o else "#4B7BFF"
              for c, o in zip(filtered["Close"], filtered["Open"])]
    fig.add_trace(go.Bar(x=filtered.index, y=filtered["Volume"],
        name="거래량", marker_color=colors, opacity=0.6), row=2, col=1)
    fig.update_layout(
        title=dict(text=f"{company_name} — {period_label}", font=dict(color="#C9A84C")),
        xaxis_rangeslider_visible=False,
        paper_bgcolor="#0A0A0A", plot_bgcolor="#111111",
        font=dict(color="#E8D5A3"), height=440,
        margin=dict(l=0,r=0,t=40,b=0),
        legend=dict(orientation="h", y=1.06, font=dict(color="#C9A84C")),
    )
    fig.update_xaxes(gridcolor="#222222")
    fig.update_yaxes(gridcolor="#222222")
    return fig

def draw_radar(scores):
    labels = list(scores.keys())
    values = list(scores.values()) + [list(scores.values())[0]]
    fig = go.Figure(go.Scatterpolar(
        r=values, theta=labels+[labels[0]], fill="toself",
        line=dict(color="#C9A84C", width=2),
        fillcolor="rgba(201,168,76,0.15)"
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0,10],
                tickfont=dict(size=9, color="#888"), gridcolor="#333"),
            angularaxis=dict(tickfont=dict(size=11, color="#C9A84C"), gridcolor="#333"),
            bgcolor="#111111"
        ),
        paper_bgcolor="#0A0A0A", height=330,
        margin=dict(l=40,r=40,t=20,b=20), showlegend=False
    )
    return fig

# ─────────────────────────────────────
# 로고
# ─────────────────────────────────────
def img_to_base64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

logo_path = Path("logo.png")
logo_html = (
    f"<img src='data:image/png;base64,{img_to_base64(logo_path)}' "
    f"style='width:72px;height:72px;border-radius:16px;margin-bottom:12px'>"
    if logo_path.exists() else "<div style='font-size:48px'>📊</div>"
)

# ─────────────────────────────────────
# 메인 UI
# ─────────────────────────────────────
st.set_page_config(page_title="Stock Scorecard", page_icon="📊", layout="wide")
st.markdown("""
<style>
.stApp { background-color: #0A0A0A; }
.main .block-container { padding-top: 2rem; }
hr { border-color: #2A2200 !important; }
.score-box {
    background: linear-gradient(145deg, #111111, #1A1400);
    border-radius: 16px; padding: 28px; text-align: center;
    border: 1px solid #C9A84C;
    box-shadow: 0 0 24px rgba(201,168,76,0.15);
}
.opinion-box { border-radius:14px; padding:22px; text-align:center; margin-top:8px; }
.metric-card {
    background:#111111; border-radius:12px; padding:14px;
    border:1px solid #2A2200; margin-bottom:8px;
}
.watchlist-card {
    background: linear-gradient(145deg, #111111, #1A1400);
    border-radius: 12px; padding: 14px 18px;
    border: 1px solid #2A2200;
    cursor: pointer;
    transition: border-color 0.2s, box-shadow 0.2s;
    text-align: center;
}
.watchlist-card:hover { border-color: #C9A84C; box-shadow: 0 0 12px rgba(201,168,76,0.2); }
.stTextInput input {
    background:#111111 !important; border:1px solid #C9A84C !important;
    color:#E8D5A3 !important; border-radius:8px !important;
}
.stButton button {
    background: linear-gradient(135deg,#C9A84C,#8B6914) !important;
    color:#000 !important; font-weight:700 !important;
    border:none !important; border-radius:8px !important;
}
.stButton button:hover { background: linear-gradient(135deg,#E8D5A3,#C9A84C) !important; }
.stRadio label { color:#C9A84C !important; }
h1,h2,h3,h4 { color:#C9A84C !important; }
p, li, span, div { color:#E8D5A3; }
.stCaption { color:#888 !important; }
.stProgress > div > div {
    background: linear-gradient(90deg,#8B6914,#C9A84C) !important;
    border-radius:10px;
}
.streamlit-expanderHeader { color:#C9A84C !important; }
</style>
""", unsafe_allow_html=True)

# ── 헤더 ──
st.markdown(f"""
<div style='text-align:center; padding:10px 0 20px 0;'>
    {logo_html}
    <div style='font-size:13px;letter-spacing:4px;color:#8B6914;margin-bottom:6px'>
        PREMIUM STOCK ANALYSIS
    </div>
    <div style='font-size:36px;font-weight:900;color:#C9A84C;letter-spacing:2px'>
        STOCK SCORECARD
    </div>
    <div style='font-size:13px;color:#666;margin-top:6px;letter-spacing:2px'>
        SECTOR-RELATIVE FINANCIAL ANALYSIS
    </div>
</div>
<hr style='border:1px solid #2A2200;margin-bottom:24px'>
""", unsafe_allow_html=True)

# ── session_state 초기화 ──
for key in ["result","hist","period"]:
    if key not in st.session_state:
        st.session_state[key] = None
if st.session_state.period is None:
    st.session_state.period = "6개월"
if "query_input" not in st.session_state:
    st.session_state.query_input = ""

# ─────────────────────────────────────
# ⭐ 관심 종목 패널
# ─────────────────────────────────────
watchlist = load_watchlist()

if watchlist:
    st.markdown("<div style='color:#C9A84C;font-weight:700;letter-spacing:2px;"
                "font-size:12px;margin-bottom:10px'>⭐ 관심 종목</div>",
                unsafe_allow_html=True)

    cols = st.columns(min(len(watchlist), 6))
    for i, item in enumerate(watchlist):
        with cols[i % 6]:
            grade_color = "#C9A84C" if item["grade"] in ["S","A"] else \
                          "#A0A0A0" if item["grade"] in ["B","C"] else "#8B2222"

            # 클릭하면 해당 종목 바로 분석
            if st.button(
                f"{'⭐' if item['grade'] in ['S','A'] else '📊'} {item['company'][:8]}\n"
                f"{item['score']}점  {item['grade']}등급",
                key=f"wl_{item['ticker']}",
                use_container_width=True
            ):
                st.session_state.query_input = item["ticker"]
                st.rerun()

    st.markdown("<hr style='border:1px solid #1A1400;margin:8px 0 16px 0'>",
                unsafe_allow_html=True)

# ── 검색창 ──
col_input, col_btn = st.columns([3,1])
with col_input:
    query = st.text_input("종목 검색",
        value=st.session_state.query_input,
        placeholder="예) 삼성전자  /  Apple  /  google  /  TSLA  /  005930",
        label_visibility="collapsed",
        key="search_box")
with col_btn:
    analyze = st.button("🔍 분석 시작", use_container_width=True)

with st.expander("💡 검색 방법 안내"):
    st.markdown("""
| 입력 | 결과 |
|------|------|
| `삼성전자` 또는 `005930` | 삼성전자 |
| `google` 또는 `GOOGL` | 알파벳(구글) |
| `Apple` 또는 `AAPL` | 애플 |
| `Visa` 또는 `V` | 비자 |
    """)

# ── 관심 종목 버튼으로 자동 분석 트리거 ──
if st.session_state.query_input and not analyze:
    query   = st.session_state.query_input
    analyze = True
    st.session_state.query_input = ""

# ── 분석 실행 ──
if analyze and query:
    with st.spinner("🔍 종목 검색 중..."):
        ticker_symbol = search_ticker(query)
    st.info(f"🔎 검색된 티커: **{ticker_symbol}**")

    with st.spinner("📡 데이터 수집 중... (약 15~25초 소요)"):
        try:
            info, hist    = get_stock_info(ticker_symbol)
            company_name  = info.get("longName") or info.get("shortName") or ticker_symbol
            sector        = info.get("sector", "Technology")
            peers_df      = get_peers_data(sector, ticker_symbol)

            fin_total, scores, raw, source = calc_financial_score(info, peers_df)
            ai_score    = calc_ai_score(scores, raw)
            total_score = fin_total + ai_score
            grade, g_icon, g_color, opinion, op_dot, op_desc = get_grade_opinion(total_score)

            st.session_state.result = {
                "ticker": ticker_symbol, "company": company_name,
                "sector": sector, "fin_total": fin_total,
                "scores": scores, "raw": raw, "source": source,
                "ai_score": ai_score, "total_score": total_score,
                "grade": grade, "g_icon": g_icon, "g_color": g_color,
                "opinion": opinion, "op_dot": op_dot, "op_desc": op_desc,
            }
            st.session_state.hist   = hist
            st.session_state.period = "6개월"

        except Exception as e:
            st.error(f"데이터를 불러오지 못했어요: {e}")

# ── 결과 표시 ──
if st.session_state.result:
    r = st.session_state.result
    st.markdown("<hr style='border:1px solid #2A2200'>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns([2,1,2])

    with c1:
        st.markdown(f"<div style='font-size:24px;font-weight:900;color:#C9A84C'>"
                    f"{r['company']}</div>", unsafe_allow_html=True)
        st.markdown(f"<div style='font-size:12px;color:#666;letter-spacing:2px'>"
                    f"TICKER: {r['ticker']}  &nbsp;|&nbsp;  SECTOR: {r['sector']}</div>",
                    unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

        op_bg = {
            "강력 매수":        "rgba(201,168,76,0.12)",
            "매수":             "rgba(201,168,76,0.08)",
            "중립 / 소량 매수": "rgba(160,160,160,0.08)",
            "관망":             "rgba(160,160,160,0.06)",
            "매도 / 투자 주의": "rgba(139,0,0,0.12)",
        }.get(r['opinion'], "rgba(255,255,255,0.04)")

        st.markdown(f"""
        <div class='opinion-box' style='background:{op_bg};border:1px solid {r["g_color"]}'>
            <div style='font-size:28px'>{r["op_dot"]}</div>
            <div style='font-size:24px;font-weight:900;color:{r["g_color"]};
                letter-spacing:2px;margin:8px 0'>{r["opinion"]}</div>
            <div style='font-size:12px;color:#aaa;line-height:1.7'>{r["op_desc"]}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── 관심 종목 추가/제거 버튼 ──
        wl      = load_watchlist()
        in_wl   = any(w["ticker"] == r["ticker"] for w in wl)
        wl_cols = st.columns([1,1])

        with wl_cols[0]:
            if not in_wl:
                if st.button("⭐ 관심 종목 추가", use_container_width=True, key="add_wl"):
                    add_to_watchlist(
                        r["ticker"], r["company"],
                        r["total_score"], r["grade"], r["opinion"]
                    )
                    st.success(f"✅ {r['company']} 관심 종목에 추가됐어요!")
                    st.rerun()
            else:
                if st.button("🗑️ 관심 종목 제거", use_container_width=True, key="del_wl"):
                    remove_from_watchlist(r["ticker"])
                    st.info(f"🗑️ {r['company']} 관심 종목에서 제거됐어요.")
                    st.rerun()

        with wl_cols[1]:
            if in_wl:
                st.markdown(
                    "<div style='color:#C9A84C;font-size:12px;padding:8px;text-align:center'>"
                    "⭐ 관심 종목 등록됨</div>",
                    unsafe_allow_html=True
                )

    with c2:
        st.markdown(f"""
        <div class='score-box'>
            <div style='font-size:11px;letter-spacing:3px;color:#8B6914;margin-bottom:8px'>
                TOTAL SCORE</div>
            <div style='font-size:36px'>{r["g_icon"]}</div>
            <div style='font-size:58px;font-weight:900;color:{r["g_color"]};line-height:1.1'>
                {r["total_score"]}</div>
            <div style='font-size:14px;color:#555'>/ 100</div>
            <div style='font-size:13px;letter-spacing:4px;color:{r["g_color"]};
                margin-top:8px;font-weight:700'>GRADE &nbsp; {r["grade"]}</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("<div style='color:#C9A84C;font-weight:700;letter-spacing:2px;font-size:12px'>"
                    "SCORE BREAKDOWN</div>", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div style='color:#888;font-size:12px'>📊 재무점수</div>",
                    unsafe_allow_html=True)
        st.markdown(f"<div style='color:#C9A84C;font-size:22px;font-weight:700'>"
                    f"{r['fin_total']} <span style='color:#555;font-size:14px'>/ 80</span></div>",
                    unsafe_allow_html=True)
        st.progress(r['fin_total'] / 80)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div style='color:#888;font-size:12px'>🤖 AI점수</div>",
                    unsafe_allow_html=True)
        st.markdown(f"<div style='color:#C9A84C;font-size:22px;font-weight:700'>"
                    f"{r['ai_score']} <span style='color:#555;font-size:14px'>/ 20</span></div>",
                    unsafe_allow_html=True)
        st.progress(r['ai_score'] / 20)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:11px;color:#555;line-height:1.6'>"
                    "📌 AI점수: 수익성·성장성·안전성 복합 패턴 분석</div>",
                    unsafe_allow_html=True)

    st.markdown("<hr style='border:1px solid #2A2200'>", unsafe_allow_html=True)
    left, mid, right = st.columns([1.2, 1, 1.8])

    with left:
        st.markdown("<div style='color:#C9A84C;font-weight:700;letter-spacing:2px;"
                    "font-size:12px;margin-bottom:12px'>FINANCIAL INDICATORS</div>",
                    unsafe_allow_html=True)
        descs    = {
            "PER":"낮을수록 저평가", "PBR":"낮을수록 저평가",
            "ROE":"높을수록 수익성↑", "부채비율":"낮을수록 안전",
            "영업이익률":"높을수록 수익성↑", "매출성장률":"높을수록 성장성↑",
            "EPS성장률":"높을수록 성장성↑", "유동비율":"높을수록 안전",
        }
        pct_keys = {"ROE","영업이익률","매출성장률","EPS성장률"}

        for key, desc in descs.items():
            s   = r['scores'][key]
            v   = r['raw'][key]
            bar = "#C9A84C" if s>=7 else "#888888" if s>=4 else "#8B2222"
            display_key = r['source'].get(key, key)

            if v is None:
                val_str, val_color, note = "—", "#333", "데이터 없음"
            else:
                try:
                    val_str   = f"{float(v)*100:.1f}%" if key in pct_keys else f"{float(v):.2f}"
                    val_color = "#E8D5A3"
                    note      = f"{desc} (섹터 상대)"
                except:
                    val_str, val_color, note = "—", "#333", "데이터 없음"

            st.markdown(f"""
            <div class='metric-card'>
                <div style='display:flex;justify-content:space-between;align-items:center'>
                    <span style='font-weight:700;font-size:12px;color:#888;
                        letter-spacing:1px'>{display_key}</span>
                    <span style='color:{bar};font-weight:700;font-size:14px'>{s}/10</span>
                </div>
                <div style='color:{val_color};font-size:20px;
                    font-weight:700;margin:4px 0'>{val_str}</div>
                <div style='color:#444;font-size:11px'>{note}</div>
            </div>
            """, unsafe_allow_html=True)

    with mid:
        st.markdown("<div style='color:#C9A84C;font-weight:700;letter-spacing:2px;"
                    "font-size:12px;margin-bottom:12px'>RADAR ANALYSIS</div>",
                    unsafe_allow_html=True)
        st.plotly_chart(draw_radar(r['scores']), use_container_width=True)

    with right:
        st.markdown("<div style='color:#C9A84C;font-weight:700;letter-spacing:2px;"
                    "font-size:12px;margin-bottom:8px'>PRICE CHART</div>",
                    unsafe_allow_html=True)
        selected = st.radio("기간", PERIOD_LABELS,
            index=PERIOD_LABELS.index(st.session_state.period),
            horizontal=True, label_visibility="collapsed")
        st.session_state.period = selected

        hist = st.session_state.hist
        if hist is not None and not hist.empty:
            fig = draw_chart(hist, r['company'], st.session_state.period)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("선택한 기간의 데이터가 부족합니다.")
        else:
            st.warning("차트 데이터를 불러올 수 없어요.")

elif not analyze:
    st.markdown("""
    <div style='text-align:center;padding:60px 0;'>
        <div style='font-size:48px'>📊</div>
        <div style='font-size:18px;color:#C9A84C;margin-top:16px;letter-spacing:2px'>
            종목을 검색해 분석을 시작하세요</div>
        <div style='font-size:13px;color:#444;margin-top:8px'>한국 · 미국 주식 모두 지원</div>
    </div>
    """, unsafe_allow_html=True)