import base64
import json
import os
import random
import streamlit as st

DATA_FILE = "pokemon_data.json"
IMAGE_DIR = "images"
SOUND_DIR = "sounds"
ANSWER_SOUND_NAME = "push"  # sounds/push.mp3 または push.wav を再生

LEGENDARY_IDS = {
    144, 145, 146, 150,
    243, 244, 245, 249, 250,
    377, 378, 379, 380, 381, 382, 383, 384,
    480, 481, 482, 483, 484, 485, 486, 487, 488,
    638, 639, 640, 641, 642, 643, 644, 645, 646,
    716, 717, 718,
    772, 773, 785, 786, 787, 788, 789, 790, 791, 792, 800,
    888, 889, 890, 891, 892, 894, 895, 896, 897, 898, 905,
    1001, 1002, 1003, 1004, 1007, 1008, 1014, 1015, 1016, 1017, 1024,
}

st.set_page_config(
    page_title="ポケモン名前当てクイズ",
    page_icon="❓",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    /* 上部のStreamlitヘッダー余白をなるべく詰める */
    header[data-testid="stHeader"] {
        height: 2.2rem !important;
        background: transparent !important;
    }
    .block-container {
        padding-top: 2.0rem !important;
        padding-bottom: 4.5rem !important;
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
        max-width: 520px !important;
        overflow-x: hidden !important;
    }
    /* st.audio プレイヤーを画面外に隠して非表示にする（自動再生は維持） */
    div[data-testid="stAudio"],
    div[data-testid="stElementContainer"]:has(div[data-testid="stAudio"]),
    div[data-testid="stElementContainer"]:has(audio),
    audio {
        position: fixed !important;
        top: -9999px !important;
        left: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0 !important;
        pointer-events: none !important;
        overflow: hidden !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    .quiz-card {
        background: #ffffff;
        border: 2px solid #dfe3e8;
        border-radius: 14px;
        padding: 12px 10px;
        text-align: center;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.08);
        margin-bottom: 10px;
    }
    .quiz-no {
        font-size: 0.8rem;
        color: #64748b;
        font-weight: bold;
        margin-bottom: 2px;
    }
    .quiz-img {
        width: 100%;
        max-width: 200px;
        height: 200px;
        object-fit: contain;
        margin: 4px auto;
        display: block;
        filter: drop-shadow(0 5px 8px rgba(0, 0, 0, 0.14));
    }
    .poke-badge {
        display: inline-block;
        color: #fff;
        padding: 1px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: bold;
        margin: 0 3px;
    }
    .answer-box {
        margin-top: 8px;
        padding: 8px 10px;
        border-radius: 10px;
        background: linear-gradient(135deg, #f59e0b 0%, #ef4444 100%);
        color: #ffffff;
    }
    .answer-name {
        font-size: 1.55rem;
        font-weight: 900;
        line-height: 1.15;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.25);
    }
    .answer-sub {
        font-size: 0.78rem;
        font-weight: bold;
        margin-top: 2px;
        opacity: 0.95;
    }
    .hidden-box {
        margin-top: 8px;
        padding: 14px 10px;
        border-radius: 10px;
        background: #f1f5f9;
        color: #475569;
        font-size: 1.05rem;
        font-weight: 800;
    }
    /* 2つの操作ボタンをスマホでもはみ出さず横並び＋コンパクトな高さにする */
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        gap: 8px !important;
        width: 100% !important;
        max-width: 100% !important;
        box-sizing: border-box !important;
        margin-bottom: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) > div[data-testid="stColumn"] {
        flex: 1 1 0% !important;
        width: 0% !important;
        min-width: 0 !important;
        box-sizing: border-box !important;
    }
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) button {
        width: 100% !important;
        height: 92px !important;
        padding: 6px 4px !important;
        font-size: 1.0rem !important;
        font-weight: 800 !important;
        border-radius: 14px !important;
        white-space: pre-line !important;
        line-height: 1.3 !important;
        box-sizing: border-box !important;
    }
    /* 答えを押した後（「答えを見る」がdisabled時）、「次のポケモン」ボタンを青系にする */
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]:disabled) > div[data-testid="column"]:nth-child(2) button,
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]:disabled) > div[data-testid="stColumn"]:nth-child(2) button {
        background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%) !important;
        color: #ffffff !important;
        border: 2px solid #1d4ed8 !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35) !important;
    }
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]:disabled) > div[data-testid="column"]:nth-child(2) button p,
    div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]:disabled) > div[data-testid="stColumn"]:nth-child(2) button p {
        color: #ffffff !important;
    }
    /* スマホ画面向けに全体を1画面へ収める調整 */
    @media (max-width: 480px) {
        .block-container {
            padding-top: 1.6rem !important;
            padding-bottom: 4.5rem !important;
        }
        .quiz-card {
            padding: 10px 8px !important;
            margin-bottom: 8px !important;
        }
        .quiz-img {
            max-width: 150px !important;
            height: 150px !important;
            margin: 2px auto !important;
        }
        .answer-box {
            padding: 7px 8px !important;
        }
        .answer-name {
            font-size: 1.4rem !important;
        }
        .hidden-box {
            padding: 12px 8px !important;
            font-size: 1.0rem !important;
        }
        div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) button {
            height: 72px !important;
            font-size: 0.95rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_local_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def get_image_base64(poke_id: int) -> str | None:
    path = os.path.join(IMAGE_DIR, f"{poke_id}.png")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


@st.cache_data
def load_sound_bytes(sound_name: str) -> tuple[str, bytes] | None:
    """soundsフォルダから mp3 または wav を読み込んで (mime_type, bytes) を返す"""
    candidates = [
        (os.path.join(SOUND_DIR, f"{sound_name}.mp3"), "audio/mpeg"),
        (os.path.join(SOUND_DIR, f"{sound_name}.wav"), "audio/wav"),
    ]
    for path, mime in candidates:
        if os.path.exists(path):
            with open(path, "rb") as f:
                return mime, f.read()
    return None


def play_sound_se(sound_name: str, se_seq: int):
    """連続再生でも鳴るように毎回新しい枠で st.audio(autoplay=True) を出力する"""
    sound_data = load_sound_bytes(sound_name)
    if not sound_data:
        return
    mime, raw_bytes = sound_data
    slot = st.empty()
    with slot.container():
        if se_seq % 2 == 0:
            st.audio(raw_bytes, format=mime, autoplay=True)
        else:
            with st.container():
                st.audio(raw_bytes, format=mime, autoplay=True)


pokemon_db = load_local_data()
if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。")
    st.stop()

all_ids = list(pokemon_db.keys())
legendary_ids = [pid for pid in all_ids if pokemon_db[pid]["id"] in LEGENDARY_IDS]

# --- セッション状態の初期化 ---
if "quiz_se_enabled" not in st.session_state:
    st.session_state.quiz_se_enabled = True
if "quiz_legendary_only" not in st.session_state:
    st.session_state.quiz_legendary_only = False
if "quiz_show_answer" not in st.session_state:
    st.session_state.quiz_show_answer = False
if "quiz_pending_se" not in st.session_state:
    st.session_state.quiz_pending_se = None
if "quiz_se_seq" not in st.session_state:
    st.session_state.quiz_se_seq = 0

pool = legendary_ids if (st.session_state.quiz_legendary_only and legendary_ids) else all_ids

if "quiz_id" not in st.session_state or st.session_state.quiz_id not in pool:
    st.session_state.quiz_id = random.choice(pool)

# --- クイズカード ---
poke = pokemon_db[st.session_state.quiz_id]
img_b64 = get_image_base64(poke["id"])
badges = "".join(
    f'<span class="poke-badge" style="background:{color};">{label}</span>'
    for label, color in poke["types"]
)

if img_b64:
    img_html = f'<img class="quiz-img" src="data:image/png;base64,{img_b64}" alt="pokemon">'
else:
    img_html = '<div style="height:150px;display:flex;align-items:center;justify-content:center;">画像なし</div>'

if st.session_state.quiz_show_answer:
    answer_html = (
        f'<div class="answer-box">'
        f'<div class="answer-name">{poke["name_ja"]}</div>'
        f'<div class="answer-sub">合計種族値：{poke["total_stats"]}</div>'
        f'</div>'
    )
else:
    answer_html = '<div class="hidden-box">このポケモンの名前は？</div>'

st.markdown(
    f'<div class="quiz-card">'
    f'<div class="quiz-no">図鑑 No.{poke["id"]:04d}</div>'
    f'{img_html}'
    f'<div>{badges}</div>'
    f'{answer_html}'
    f'</div>',
    unsafe_allow_html=True,
)

# --- 操作ボタン（横並び・スマホで1画面に収まる高さ） ---
col1, col2 = st.columns(2)
with col1:
    if st.button(
        "💡\n答えを見る",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.quiz_show_answer,
    ):
        st.session_state.quiz_show_answer = True
        st.session_state.quiz_pending_se = ANSWER_SOUND_NAME
        st.rerun()
with col2:
    if st.button("🎲\n次のポケモン", use_container_width=True):
        st.session_state.quiz_id = random.choice(pool)
        st.session_state.quiz_show_answer = False
        st.rerun()

# --- 一番下の設定トグル（SE / 伝説のみモード） ---
t_col1, t_col2 = st.columns(2)
with t_col1:
    st.session_state.quiz_se_enabled = st.toggle(
        "🔊 SE",
        value=st.session_state.quiz_se_enabled,
    )
with t_col2:
    leg_toggle = st.toggle(
        "✨ 伝説のみモード",
        value=st.session_state.quiz_legendary_only,
    )
    if leg_toggle != st.session_state.quiz_legendary_only:
        st.session_state.quiz_legendary_only = leg_toggle
        new_pool = legendary_ids if (leg_toggle and legendary_ids) else all_ids
        st.session_state.quiz_id = random.choice(new_pool)
        st.session_state.quiz_show_answer = False
        st.rerun()

# --- 効果音の再生（一番下で画面外に隠して再生） ---
if st.session_state.quiz_pending_se:
    if st.session_state.quiz_se_enabled:
        st.session_state.quiz_se_seq += 1
        play_sound_se(st.session_state.quiz_pending_se, st.session_state.quiz_se_seq)
    st.session_state.quiz_pending_se = None