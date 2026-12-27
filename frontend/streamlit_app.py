import base64
import json
import sqlite3
import uuid
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

BACKEND_URL = "http://localhost:8000"
ASSISTANT_AVATAR = "🧧"

# 本项目的 ChromaDB 数据库文件（integrated_project/frontend -> integrated_project/chroma_db）
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_FILE = PROJECT_ROOT / "chroma_db" / "chroma.sqlite3"

st.set_page_config(
    page_title="小秋秋 · 智能客服 · 新春版",
    page_icon="🧧",
    layout="centered",
)


def check_backend() -> bool:
    try:
        r = requests.get(f"{BACKEND_URL}/health", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


# ---------- 全局样式 ----------
st.html("""
<style>
:root {
  --ink: #101828;
  --paper: #f4f6fb;
  --surface: #ffffff;
  --cobalt: #2748d8;
  --cobalt-deep: #1e36a8;
  --amber: #ee7d1b;
  --amber-soft: #fff2e3;
  --muted: #667085;
  --border: #e6eaf2;
  --success: #12a150;
  --danger: #e5484d;
  --font-ui: "Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  --font-mono: "Cascadia Code", "JetBrains Mono", Consolas, monospace;
}

.stApp, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(900px 420px at 88% -8%, rgba(238,125,27,.10), transparent 60%),
    radial-gradient(760px 420px at -12% 112%, rgba(39,72,216,.10), transparent 60%),
    var(--paper);
  font-family: var(--font-ui);
  color: var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"] { display: none; }
[data-testid="stMainBlockContainer"] { max-width: 860px; padding-top: 4.4rem; }

/* ---------- 顶部工单卡 ---------- */
.ticket {
  position: relative;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 18px;
  box-shadow: 0 10px 30px rgba(16,24,40,.07);
  padding: 1.1rem 1.25rem .85rem 1.45rem;
  overflow: hidden;
}
.ticket::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 5px;
  background: linear-gradient(180deg, var(--amber), #f5b25a);
}
.ticket.cobalt::before { background: linear-gradient(180deg, var(--cobalt), #6d8cff); }
.ticket-top { display: flex; align-items: center; gap: .85rem; }
.t-mark {
  flex: none;
  width: 3rem; height: 3rem;
  border-radius: 14px;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.45rem; font-weight: 800; color: #fff;
  background: linear-gradient(135deg, #f59a3c, var(--amber));
  box-shadow: 0 6px 16px rgba(238,125,27,.35);
}
.ticket.cobalt .t-mark {
  background: linear-gradient(135deg, #4466ea, var(--cobalt-deep));
  box-shadow: 0 6px 16px rgba(39,72,216,.32);
}
.t-heading { flex: 1; min-width: 0; }
.t-title {
  font-size: 1.32rem; font-weight: 800;
  letter-spacing: .01em; line-height: 1.25; color: var(--ink);
}
.t-sub { font-size: .82rem; color: var(--muted); margin-top: .15rem; }
.t-status {
  display: inline-flex; align-items: center; gap: .4rem;
  font-size: .78rem; font-weight: 600;
  padding: .3rem .7rem; border-radius: 999px;
  white-space: nowrap;
}
.t-status .dot { width: .5rem; height: .5rem; border-radius: 50%; display: inline-block; }
.t-status.ok { background: #e9f9f0; color: var(--success); }
.t-status.ok .dot { background: var(--success); animation: pulse 1.8s infinite; }
.t-status.off { background: #fdecec; color: var(--danger); }
.t-status.off .dot { background: var(--danger); }
.t-status.info { background: #eef1ff; color: var(--cobalt); }
.t-perf { border-top: 2px dashed #d9e0ee; margin: .95rem 0 .7rem; }
.ticket-bottom { display: flex; align-items: center; justify-content: space-between; gap: .5rem; }
.t-no {
  font-family: var(--font-mono);
  font-size: .8rem; font-weight: 600;
  color: var(--cobalt); letter-spacing: .02em;
}
.t-tip { font-size: .75rem; color: var(--muted); }

@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

/* ---------- 统计小卡 ---------- */
.stat-row { display: flex; gap: .8rem; margin-top: 1rem; }
.stat-card {
  flex: 1;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: .85rem 1rem;
  box-shadow: 0 1px 2px rgba(16,24,40,.04);
}
.stat-card .stat-label { font-size: .72rem; letter-spacing: .08em; color: var(--muted); font-weight: 700; }
.stat-card .stat-value { font-size: 1.5rem; font-weight: 800; color: var(--ink); line-height: 1.2; margin-top: .15rem; }
.stat-card .stat-value small { font-size: .8rem; font-weight: 600; color: var(--muted); }

/* ---------- 侧边栏（深色） ---------- */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0e1a2c 0%, #12213a 100%);
  border-right: 1px solid rgba(255,255,255,.06);
}
[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { padding-bottom: 0; }
[data-testid="stSidebarCollapseButton"] button svg { fill: #cbd5e1; }
[data-testid="stSidebarCollapseButton"] button { color: #cbd5e1; }
.side { color: #dbe4f3; }
.side-label {
  font-size: .70rem; letter-spacing: .14em; text-transform: uppercase;
  color: #7f93b5; font-weight: 700; margin: 1.1rem 0 .5rem;
}
.side-label:first-child { margin-top: .15rem; }
.side-ticket {
  display: flex; align-items: center; gap: .7rem;
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.12);
  border-radius: 14px; padding: .7rem .8rem;
}
.side-ticket-icon { font-size: 1.4rem; }
.side-ticket-name { font-size: .78rem; color: #9fb2d0; }
.side-ticket-code { font-family: var(--font-mono); font-size: 1rem; color: #fff; font-weight: 600; }
.side-path {
  font-family: var(--font-mono);
  font-size: .74rem;
  line-height: 1.5;
  color: #9fb2d0;
  word-break: break-all;
  background: rgba(255,255,255,.05);
  border: 1px solid rgba(255,255,255,.1);
  border-radius: 10px;
  padding: .55rem .7rem;
}
.side-status {
  display: flex; align-items: center; gap: .5rem;
  font-size: .86rem; font-weight: 600;
  padding: .55rem .75rem; border-radius: 12px;
}
.side-status .dot { width: .5rem; height: .5rem; border-radius: 50%; flex: none; animation: pulse 1.8s infinite; }
.side-status.ok { background: rgba(18,161,80,.14); color: #59d99b; }
.side-status.ok .dot { background: #2fd080; }
.side-status.off { background: rgba(229,72,77,.14); color: #ff8d92; }
.side-status.off .dot { background: #ff6b70; }
.side-tips { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: .5rem; }
.side-tips li { position: relative; padding-left: 1.1rem; font-size: .86rem; color: #c3d0e6; line-height: 1.45; }
.side-tips li::before {
  content: ""; position: absolute; left: 0; top: .55em;
  width: .38rem; height: .38rem; background: var(--amber); border-radius: 50%;
}

/* 侧边栏按钮 */
[data-testid="stSidebar"] [data-testid="stButton"] > button {
  width: 100%;
  background: rgba(255,255,255,.08);
  border: 1px solid rgba(255,255,255,.22);
  color: #eaf1ff; font-weight: 600;
  border-radius: 12px; padding: .55rem .8rem;
  transition: all .15s ease;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {
  background: rgba(255,255,255,.16);
  border-color: rgba(255,255,255,.4);
  color: #fff;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button:focus-visible {
  outline: 2px solid var(--amber); outline-offset: 2px;
}

/* ---------- 快捷提问 chips（主区域按钮） ---------- */
[data-testid="stMainBlockContainer"] [data-testid="stButton"] > button {
  width: 100%;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: #fff;
  color: var(--ink);
  font-weight: 600; font-size: .9rem;
  padding: .55rem .9rem;
  box-shadow: 0 1px 2px rgba(16,24,40,.04);
  transition: all .15s ease;
}
[data-testid="stMainBlockContainer"] [data-testid="stButton"] > button:hover {
  border-color: var(--cobalt);
  color: var(--cobalt);
  transform: translateY(-1px);
  box-shadow: 0 8px 18px rgba(39,72,216,.14);
  background: #fff;
}
[data-testid="stMainBlockContainer"] [data-testid="stButton"] > button:focus-visible {
  outline: 2px solid var(--cobalt); outline-offset: 2px;
}
.sugg-label {
  font-size: .72rem; letter-spacing: .14em; text-transform: uppercase;
  color: var(--muted); font-weight: 700; margin: 1.1rem 0 .2rem;
}

/* ---------- 聊天气泡 ---------- */
[data-testid="stChatMessage"] {
  background: transparent;
  padding: .15rem 0;
  margin: .35rem 0;
  gap: .7rem;
  animation: rise .25s ease-out;
}
[data-testid="stChatMessage"] > div:first-child {
  border-radius: 12px;
  width: 2.5rem; height: 2.5rem;
  flex: none;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.3rem;
  margin-top: 2px;
}
[data-testid="stChatMessage"] > div:first-child:not([data-testid]) {
  background: var(--amber-soft);
  border: 1px solid #fbe0c2;
  box-shadow: 0 3px 10px rgba(238,125,27,.22);
}
[data-testid="stChatMessageAvatarUser"] {
  background: #e8ecff;
  border: 1px solid #d5ddff;
}
[data-testid="stChatMessageContent"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px 16px 16px 4px;
  padding: .7rem 1rem;
  box-shadow: 0 1px 2px rgba(16,24,40,.05);
  flex: 0 1 auto;
  width: fit-content;
  max-width: 84%;
}
[data-testid="stChatMessageContent"] p { margin: .2rem 0; }
[data-testid="stChatMessageContent"] ul,
[data-testid="stChatMessageContent"] ol { margin: .25rem 0; padding-left: 1.15rem; }

/* 用户消息：右对齐 + 钴蓝气泡 */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  flex-direction: row-reverse;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
  background: linear-gradient(135deg, var(--cobalt) 0%, var(--cobalt-deep) 100%);
  border: none;
  color: #fff;
  border-radius: 16px 16px 4px 16px;
  box-shadow: 0 8px 20px rgba(39,72,216,.24);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * {
  color: #fff;
}

/* ---------- 底部输入框 ---------- */
[data-testid="stBottom"] {
  background: linear-gradient(180deg, rgba(244,246,251,0) 0%, var(--paper) 55%);
}
[data-testid="stBottom"] > div { background: transparent; }
[data-testid="stBottomBlockContainer"] { max-width: 860px; padding-bottom: 1rem; }
[data-testid="stChatInput"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 18px;
  box-shadow: 0 10px 30px rgba(16,24,40,.10);
  padding: 2px 4px;
}
[data-testid="stChatInput"] textarea {
  font-family: var(--font-ui);
  font-size: .95rem;
}

/* ---------- 顶部页面导航（segmented control） ---------- */
[data-testid="stButtonGroup"] { background: transparent !important; border: none !important; }
[data-testid="stButtonGroup"] > div[role="radiogroup"] {
  background: transparent !important;
  border: none !important;
  padding: 0 !important;
  gap: .45rem !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {
  border-radius: 999px !important;
  border: 1px solid var(--border) !important;
  background: #fff !important;
  color: var(--ink) !important;
  font-weight: 700 !important;
  padding: .42rem 1.05rem !important;
  box-shadow: 0 1px 2px rgba(16,24,40,.04);
  transition: all .15s ease;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover {
  border-color: var(--cobalt) !important;
  color: var(--cobalt) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"] {
  background: linear-gradient(135deg, var(--cobalt), var(--cobalt-deep)) !important;
  border-color: transparent !important;
  color: #fff !important;
  box-shadow: 0 6px 16px rgba(39,72,216,.26);
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"] p {
  color: #fff !important;
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
""")

# ---------- 春节主题覆盖层（红色基调 + 半透明鞭炮/春联背景） ----------
_BG_SVG = Path(__file__).resolve().parent / "static" / "spring_bg.svg"
if _BG_SVG.exists():
    _SPRING_BG_URL = (
        'url("data:image/svg+xml;base64,'
        + base64.b64encode(_BG_SVG.read_bytes()).decode("ascii")
        + '")'
    )
else:
    _SPRING_BG_URL = "none"

_SPRING_CSS = """
<style>
/* ============ 春节主题覆盖 ============ */
:root {
  --ink: #3b0a0a;
  --paper: #6e0b12;
  --surface: #fff8ec;
  --red: #c1121f;
  --red-deep: #8b0f17;
  --red-dark: #5c070d;
  --gold: #f0c05a;
  --gold-light: #ffe4a3;
  --gold-deep: #c8952e;
  --cobalt: #c1121f;
  --cobalt-deep: #8b0f17;
  --amber: #f0c05a;
  --amber-soft: #fff1d6;
  --muted: #8b6a4f;
  --border: #ecd8b0;
  --success: #2f9e44;
  --danger: #d9480f;
}

/* 顶部透明工具栏不要拦截导航胶囊的点击 */
[data-testid="stHeader"], [data-testid="stToolbar"] { pointer-events: none; }
[data-testid="stToolbarActions"], [data-testid="stToolbarActions"] * { pointer-events: auto; }

/* 页面背景：红色基调 + 半透明春联/鞭炮插画 */
.stApp, [data-testid="stAppViewContainer"] {
  background:
    linear-gradient(180deg, rgba(72,5,10,.30) 0%, rgba(46,3,7,.66) 100%),
    __SPRING_BG__ center top / cover no-repeat fixed,
    #5c070d !important;
  color: #ffe9be;
}

/* 红底上的普通文字改为浅金色 */
[data-testid="stCaptionContainer"] { color: rgba(255,236,196,.82) !important; }
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label { color: #ffe9be !important; }
.sugg-label { color: #ffd98a !important; }

/* 工单卡：米黄纸张 + 金边 + 红印章 */
.ticket {
  background: linear-gradient(180deg, #fffaf0 0%, #fff2d9 100%);
  border: 1px solid var(--border);
  box-shadow: 0 14px 34px rgba(40,3,7,.40);
  color: var(--ink);
}
.ticket::before { background: linear-gradient(180deg, var(--red), var(--gold)); }
.ticket.cobalt::before { background: linear-gradient(180deg, var(--gold-deep), var(--red)); }
.t-mark {
  background: linear-gradient(135deg, #e03131, #96101a);
  border: 2px solid var(--gold);
  box-shadow: 0 6px 16px rgba(90,6,10,.4);
  color: #ffe4a3;
}
.ticket.cobalt .t-mark {
  background: linear-gradient(135deg, #f3c95e, #b57a16);
  border: 2px solid #fff3d0;
  box-shadow: 0 6px 16px rgba(120,80,10,.35);
  color: #5c070d;
}
.t-perf { border-top-color: #e6cd97; }
.t-no { color: var(--red-deep); }
.t-status.info { background: #fbefd2; color: #9a6a1a; }
.t-status.ok { background: #e7f7e9; color: #2f9e44; }
.t-status.ok .dot { background: #2f9e44; }

/* 侧边栏：深红渐层 */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #48050a 0%, #6e0b12 100%);
  border-right: 1px solid rgba(240,192,90,.28);
}
[data-testid="stSidebarCollapseButton"] button svg { fill: #f0c05a; }
[data-testid="stSidebarCollapseButton"] button { color: #f0c05a; }
.side { color: #ffeecb; }
.side-label { color: #e8b45a; }
.side-ticket {
  background: rgba(255,228,163,.08);
  border-color: rgba(240,192,90,.30);
}
.side-ticket-name { color: #e9cf9f; }
.side-path {
  color: #e9cf9f;
  background: rgba(255,228,163,.06);
  border-color: rgba(240,192,90,.22);
}
.side-tips { padding: 0 !important; margin: 0 !important; }
.side-tips li { color: #ffe6bd; }
.side-tips li::before { background: var(--gold); }
.side-status.ok { background: rgba(47,158,68,.18); color: #8ee6a5; }
.side-status.ok .dot { background: #4cd137; }
.side-status.off { background: rgba(217,72,15,.22); color: #ffb08a; }
[data-testid="stSidebar"] [data-testid="stButton"] > button {
  background: rgba(255,228,163,.10);
  border-color: rgba(240,192,90,.38);
  color: #ffe9c2;
}
[data-testid="stSidebar"] [data-testid="stButton"] > button:hover {
  background: rgba(255,228,163,.20);
  border-color: rgba(240,192,90,.7);
  color: #fff6e0;
}

/* 顶部导航胶囊 */
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {
  background: var(--surface) !important;
  border-color: var(--border) !important;
  color: var(--ink) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover {
  border-color: var(--red) !important;
  color: var(--red) !important;
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"] {
  background: linear-gradient(135deg, #d62b2b, #8b0f17) !important;
  border-color: #f0c05a !important;
  color: #ffe4a3 !important;
  box-shadow: 0 6px 16px rgba(60,4,8,.45);
}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][data-selected="true"] p {
  color: #ffe4a3 !important;
}

/* 快捷提问 chips */
[data-testid="stMainBlockContainer"] [data-testid="stButton"] > button {
  background: var(--surface);
  border-color: var(--border);
  color: var(--ink);
  box-shadow: 0 2px 6px rgba(40,3,7,.18);
}
[data-testid="stMainBlockContainer"] [data-testid="stButton"] > button:hover {
  border-color: var(--red);
  color: var(--red);
  box-shadow: 0 8px 18px rgba(90,6,10,.3);
  background: #fffaf0;
}

/* 聊天气泡 */
[data-testid="stChatMessage"] > div:first-child:not([data-testid]) {
  background: #fff1d6;
  border-color: #f0c05a;
  box-shadow: 0 3px 10px rgba(120,80,10,.25);
}
[data-testid="stChatMessageAvatarUser"] {
  background: #ffe4a3;
  border-color: #e6c06a;
}
[data-testid="stChatMessageContent"] {
  color: var(--ink);
  background: var(--surface);
  border-color: var(--border);
  box-shadow: 0 2px 8px rgba(40,3,7,.16);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
  background: linear-gradient(135deg, #c1121f 0%, #8b0f17 100%);
  box-shadow: 0 8px 20px rgba(60,4,8,.45);
}

/* 底部输入框 */
[data-testid="stBottom"] {
  background: linear-gradient(180deg, rgba(46,3,7,0) 0%, rgba(46,3,7,.72) 60%);
}
[data-testid="stChatInput"] {
  background: var(--surface);
  border-color: var(--border);
  box-shadow: 0 10px 30px rgba(30,2,5,.5);
}
[data-testid="stChatInput"] textarea { color: var(--ink); }
[data-testid="stChatInputSubmitButton"] { color: var(--red); }

/* 数据页：统计卡 / 输入 / 表格 / 折叠面板 */
.stat-card {
  background: var(--surface);
  border-color: var(--border);
  box-shadow: 0 4px 12px rgba(40,3,7,.22);
}
.stat-card .stat-value { color: var(--red-deep); }
[data-testid="stTextInput"] input,
[data-baseweb="input"] {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border-color: var(--border) !important;
}
[data-baseweb="select"] > div {
  background: var(--surface) !important;
  color: var(--ink) !important;
  border-color: var(--border) !important;
}
[data-testid="stDataFrame"] {
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 6px 18px rgba(40,3,7,.25);
}
[data-testid="stExpander"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  color: var(--ink);
}
[data-testid="stExpander"] summary p { color: var(--ink) !important; }
[data-testid="stExpander"] [data-testid="stCaptionContainer"],
[data-testid="stExpander"] [data-testid="stMarkdownContainer"] {
  color: var(--ink) !important;
}
</style>
"""
st.html(_SPRING_CSS.replace("__SPRING_BG__", _SPRING_BG_URL))

# ---------- 顶部页面导航 ----------
nav = st.segmented_control(
    "页面",
    ["💬 智能客服", "🗂 数据查看"],
    default="💬 智能客服",
    label_visibility="collapsed",
    key="nav_page",
)
page = nav or "💬 智能客服"


# ============================================================
# 页面 1：智能客服
# ============================================================
def render_chat_page():
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "🧧 新春快乐！我是智能客服**小秋秋**，很高兴为您服务。\n\n可以问我退换货、会员权益、发货物流等问题。",
            }
        ]
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None

    backend_ok = check_backend()

    # ---------- 顶部工单卡 ----------
    status_html = (
        '<span class="t-status ok"><span class="dot"></span>在线</span>'
        if backend_ok
        else '<span class="t-status off"><span class="dot"></span>离线</span>'
    )
    st.html(f"""
    <div class="ticket">
      <div class="ticket-top">
        <div class="t-mark">秋</div>
        <div class="t-heading">
          <div class="t-title">小秋秋 · 智能客服</div>
          <div class="t-sub">DeepSeek × LangChain 驱动 · 新春 7×24 小时在线</div>
        </div>
        {status_html}
      </div>
      <div class="t-perf"></div>
      <div class="ticket-bottom">
        <span class="t-no">工单 #{st.session_state.session_id}</span>
        <span class="t-tip">回答由 AI 生成，仅供参考</span>
      </div>
    </div>
    """)

    # ---------- 侧边栏 ----------
    with st.sidebar:
        side_status = (
            '<div class="side-status ok"><span class="dot"></span>后端服务正常</div>'
            if backend_ok
            else '<div class="side-status off"><span class="dot"></span>后端服务未启动</div>'
        )
        st.html(f"""
        <div class="side">
          <div class="side-label">当前会话</div>
          <div class="side-ticket">
            <span class="side-ticket-icon">🎫</span>
            <div>
              <div class="side-ticket-name">会话工单</div>
              <div class="side-ticket-code">#{st.session_state.session_id}</div>
            </div>
          </div>
          <div class="side-label">系统状态</div>
          {side_status}
          <div class="side-label">你可以这样问</div>
          <ul class="side-tips">
            <li>退换货怎么办理？</li>
            <li>会员有哪些权益？</li>
            <li>发货和物流要多久？</li>
          </ul>
        </div>
        """)

        def _reset():
            try:
                requests.post(
                    f"{BACKEND_URL}/api/chat/reset",
                    params={"session_id": st.session_state.session_id},
                    timeout=5,
                )
            except Exception:
                pass
            st.session_state.messages = [
                {"role": "assistant", "content": "👋 对话已重置，有什么可以帮您的？"}
            ]

        st.button("↻ 重置这段对话", key="reset_btn", width="stretch", on_click=_reset)

    # ---------- 渲染历史消息 ----------
    for msg in st.session_state.messages:
        if msg["role"] == "assistant":
            with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
                st.markdown(msg["content"])
        else:
            with st.chat_message("user"):
                st.markdown(msg["content"])

    # ---------- 空状态：快捷提问 ----------
    if len(st.session_state.messages) == 1 and not st.session_state.pending_prompt:
        st.html('<div class="sugg-label">试试这样问</div>')
        quick_prompts = [
            "退换货怎么办理？",
            "会员有哪些权益？",
            "发货和物流要多久？",
            "怎么联系客服？",
        ]

        def _set_prompt(text: str):
            st.session_state.pending_prompt = text

        cols = st.columns(2, gap="small")
        for i, q in enumerate(quick_prompts):
            with cols[i % 2]:
                st.button(q, key=f"quick_{i}", width="stretch", on_click=_set_prompt, args=(q,))

    # ---------- 输入 & 流式回复 ----------
    typed = st.chat_input("请输入您的问题…")
    prompt = st.session_state.pending_prompt or typed
    st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            placeholder = st.empty()
            placeholder.markdown("▌")
            full_response = ""

            try:
                response = requests.post(
                    f"{BACKEND_URL}/api/chat/stream",
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id,
                        "temperature": 0.7,
                    },
                    stream=True,
                    timeout=60,
                )

                if response.status_code == 200:
                    for line in response.iter_lines():
                        if not line:
                            continue
                        line_str = line.decode("utf-8")
                        if line_str.startswith("data: "):
                            try:
                                data = json.loads(line_str[6:])
                            except json.JSONDecodeError:
                                continue
                            content = data.get("content", "")
                            if content == "[DONE]":
                                break
                            full_response += content
                            placeholder.markdown(full_response + "▌")
                    if not full_response:
                        full_response = "（未收到响应，请稍后再试）"
                    placeholder.markdown(full_response)
                else:
                    full_response = f"请求失败：HTTP {response.status_code}"
                    placeholder.markdown(full_response)

            except Exception as e:
                full_response = f"连接失败：{e}"
                placeholder.markdown(full_response)

            st.session_state.messages.append({"role": "assistant", "content": full_response})
            st.rerun()


# ============================================================
# 页面 2：数据查看（ChromaDB embedding_metadata）
# ============================================================
PIVOT_SQL = """
SELECT
    em.id AS row_id,
    e.embedding_id AS doc_id,
    MAX(CASE WHEN em.key = 'chroma:document' THEN em.string_value END) AS document,
    MAX(CASE WHEN em.key = 'source' THEN em.string_value END) AS source,
    MAX(CASE WHEN em.key = 'type' THEN em.string_value END) AS type
FROM embedding_metadata em
JOIN embeddings e ON e.id = em.id
GROUP BY em.id
ORDER BY em.id
"""


@st.cache_data(show_spinner=False)
def load_chroma_data(db_file_str: str):
    con = sqlite3.connect(db_file_str)
    docs = pd.read_sql_query(PIVOT_SQL, con)
    raw = pd.read_sql_query(
        "SELECT id, key, string_value, int_value, float_value, bool_value "
        "FROM embedding_metadata ORDER BY id, key",
        con,
    )
    con.close()
    return docs, raw


def render_data_page():
    db_file = DEFAULT_DB_FILE

    # ---------- 侧边栏 ----------
    with st.sidebar:
        st.html(f"""
        <div class="side">
          <div class="side-label">数据源</div>
          <div class="side-ticket">
            <span class="side-ticket-icon">🗄️</span>
            <div>
              <div class="side-ticket-name">ChromaDB</div>
              <div class="side-ticket-code">chroma.sqlite3</div>
            </div>
          </div>
          <div class="side-label">数据库路径</div>
          <div class="side-path">{db_file}</div>
          <div class="side-label">说明</div>
          <ul class="side-tips">
            <li>embedding_metadata 是长表结构</li>
            <li>已按 id 行转列并关联 embeddings</li>
            <li>正文在 chroma:document 字段</li>
          </ul>
        </div>
        """)
        if st.button("↻ 刷新数据", key="refresh_data", width="stretch"):
            load_chroma_data.clear()
            st.rerun()

    # ---------- 顶部工单卡 ----------
    st.html(f"""
    <div class="ticket cobalt">
      <div class="ticket-top">
        <div class="t-mark">查</div>
        <div class="t-heading">
          <div class="t-title">知识库数据 · embedding_metadata</div>
          <div class="t-sub">ChromaDB 中存储的文档正文与元数据</div>
        </div>
        <span class="t-status info"><span class="dot"></span>只读</span>
      </div>
      <div class="t-perf"></div>
      <div class="ticket-bottom">
        <span class="t-no">day6 / chroma.sqlite3</span>
        <span class="t-tip">数据实时来自 SQLite</span>
      </div>
    </div>
    """)

    if not db_file.exists():
        st.warning(f"未找到数据库文件：{db_file}")
        return

    docs, raw = load_chroma_data(str(db_file))

    # ---------- 统计卡 ----------
    st.html(f"""
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-label">文档数</div>
        <div class="stat-value">{len(docs)} <small>条</small></div>
      </div>
      <div class="stat-card">
        <div class="stat-label">metadata 行数</div>
        <div class="stat-value">{len(raw)} <small>行</small></div>
      </div>
      <div class="stat-card">
        <div class="stat-label">字段数</div>
        <div class="stat-value">{raw['key'].nunique()} <small>个</small></div>
      </div>
    </div>
    """)

    # ---------- 筛选 ----------
    st.html('<div class="sugg-label">文档列表</div>')
    c1, c2 = st.columns([2, 1])
    with c1:
        keyword = st.text_input("关键词", placeholder="输入关键词过滤 document…", key="meta_keyword")
    with c2:
        sources = sorted(docs["source"].dropna().unique().tolist()) if "source" in docs else []
        source_sel = st.selectbox("source", ["全部"] + sources, key="meta_source")

    view = docs.copy()
    if keyword:
        view = view[view["document"].fillna("").str.contains(keyword, case=False, na=False)]
    if source_sel != "全部":
        view = view[view["source"] == source_sel]

    view = view.rename(
        columns={"doc_id": "文档ID", "document": "文档内容", "source": "来源", "type": "类型"}
    )
    st.caption(f"共 {len(view)} 条（点击表头可排序）")
    st.dataframe(
        view[["文档ID", "文档内容", "来源", "类型"]],
        width="stretch",
        height=420,
        hide_index=True,
    )

    # ---------- 原始长表 ----------
    with st.expander("查看原始 embedding_metadata（长表结构）"):
        st.caption("每行一个字段：id + key + 对应类型的值列")
        raw_view = raw.rename(
            columns={
                "id": "id",
                "key": "key",
                "string_value": "string_value",
                "int_value": "int_value",
                "float_value": "float_value",
                "bool_value": "bool_value",
            }
        )
        st.dataframe(raw_view.head(30), width="stretch", hide_index=True)


# ============================================================
# 路由
# ============================================================
if page == "🗂 数据查看":
    render_data_page()
else:
    render_chat_page()
