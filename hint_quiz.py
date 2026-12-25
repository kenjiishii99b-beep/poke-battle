import base64
import io
import json
import os
import random
from PIL import Image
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
    page_title="ポケモン ヒントクイズ",
    page_icon="🕵️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {
        height: 2.2rem !important;
        background: transparent !important;
    }
    .block-container {
        padding-top: 1.8rem !important;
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
    .level-bar {
        display: flex;
        justify-content: center;
        gap: 6px;
        margin-bottom: 8px;
    }
    .level-pill {
        font-size: 0.72rem;
        font-weight: 800;
        padding: 2px 9px;
        border-radius: 999px;
        background: #e2e8f0;
        color: #64748b;
    }
    .level-pill.active {
        background: linear-gradient(90deg, #6366f1, #8b5cf6);
        color: #ffffff;
        box-shadow: 0 2px 6px rgba(99, 102, 241, 0.35);
    }
    .level-pill.done {
        background: #cbd5e1;
        color: #334155;
    }
    .level-pill.clear {
        background: linear-gradient(90deg, #f59e0b, #ef4444);
        color: #ffffff;
    }
    .quiz-meta {
        font-size: 0.82rem;
        color: #475569;
        font-weight: bold;
        margin-bottom: 4px;
        min-height: 1.2rem;
    }
    .quiz-img {
        width: 100%;
        max-width: 200px;
        height: 200px;
        object-fit: contain;
        margin: 4px auto;
        display: block;
        image-rendering: pixelated;
        transition: filter 0.3s ease;
    }
    .quiz-img.silhouette {
        filter: brightness(0);
    }
    .quiz-img.normal {
        filter: none;
        image-rendering: auto;
        filter: drop-shadow(0 5px 8px rgba(0, 0, 0, 0.14));
    }
    .poke-badge {
        display: inline-block;
        color: #fff;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: bold;
        margin: 0 3px;
    }
    .hint-box {
        margin-top: 8px;
        padding: 10px 8px;
        border-radius: 10px;
        background: #f1f5f9;
        color: #334155;
        font-size: 0.92rem;
        font-weight: 800;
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
    /* 2つの操作ボタンをスマホでも横並び＋コンパクトな高さにする */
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
        height: 86px !important;
        padding: 6px 4px !important;
        font-size: 0.98rem !important;
        font-weight: 800 !important;
        border-radius: 14px !important;
        white-space: pre-line !important;
        line-height: 1.3 !important;
        box-sizing: border-box !important;
    }
    /* 正解表示中、「次のポケモン」ボタンを青系にする */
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
    @media (max-width: 480px) {
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 4.5rem !important;
        }
        .quiz-card {
            padding: 10px 8px !important;
            margin-bottom: 8px !important;
        }
        .quiz-img {
            max-width: 155px !important;
            height: 155px !important;
            margin: 2px auto !important;
        }
        .answer-name {
            font-size: 1.4rem !important;
        }
        div[data-testid="stHorizontalBlock"]:has(button[kind="primary"]) button {
            height: 74px !important;
            font-size: 0.94rem !important;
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
def get_processed_image_base64(poke_id: int, mosaic_size: int | None) -> str | None:
    """
    mosaic_size が None なら元画像、整数ならそのピクセル数まで縮小→拡大してモザイク化
    """
    path = os.path.join(IMAGE_DIR, f"{poke_id}.png")
    if not os.path.exists(path):
        return None
    with Image.open(path) as img:
        img = img.convert("RGBA")
        if mosaic_size is not None:
            w, h = img.size
            small = img.resize((mosaic_size, mosaic_size), resample=Image.NEAREST)
            img = small.resize((w, h), resample=Image.NEAREST)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")


@st.cache_data
def load_sound_bytes(sound_name: str) -> tuple[str, bytes] | None:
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


def get_genus_text(poke: dict) -> str:
    """pokemon_data.json に分類データがあればそれを返す"""
    for key in ("genus", "category", "species_ja", "classification"):
        val = poke.get(key)
        if val:
            return str(val)
    return ""


pokemon_db = load_local_data()
if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。")
    st.stop()

all_ids = list(pokemon_db.keys())
legendary_ids = [pid for pid in all_ids if pokemon_db[pid]["id"] in LEGENDARY_IDS]

# --- セッション状態の初期化 ---
if "hq_se_enabled" not in st.session_state:
    st.session_state.hq_se_enabled = True
if "hq_legendary_only" not in st.session_state:
    st.session_state.hq_legendary_only = False
# level: 1=黒シルエット+粗モザイク, 2=くっきり黒シルエット+タイプ, 3=カラー+モザイク+図鑑No./分類, 4=正解発表
if "hq_level" not in st.session_state:
    st.session_state.hq_level = 1
if "hq_pending_se" not in st.session_state:
    st.session_state.hq_pending_se = None
if "hq_se_seq" not in st.session_state:
    st.session_state.hq_se_seq = 0

pool = legendary_ids if (st.session_state.hq_legendary_only and legendary_ids) else all_ids

if "hq_id" not in st.session_state or st.session_state.hq_id not in pool:
    st.session_state.hq_id = random.choice(pool)

poke = pokemon_db[st.session_state.hq_id]
level = st.session_state.hq_level

# --- ヒントレベル別の画像・表示設定 ---
if level == 1:
    img_b64 = get_processed_image_base64(poke["id"], mosaic_size=14)
    img_cls = "quiz-img silhouette"
    meta_html = "シルエット ＆ 粗いモザイク"
    badges_html = ""
    box_html = '<div class="hint-box">Lv.1：このシルエットは だれだ？</div>'
    next_btn_label = "💡\nヒント Lv.2へ\n(くっきり+タイプ)"
elif level == 2:
    img_b64 = get_processed_image_base64(poke["id"], mosaic_size=None)
    img_cls = "quiz-img silhouette"
    meta_html = "くっきりシルエット ＋ タイプ公開"
    badges_html = "".join(
        f'<span class="poke-badge" style="background:{color};">{label}</span>'
        for label, color in poke["types"]
    )
    box_html = '<div class="hint-box">Lv.2：輪郭とタイプがわかったよ！</div>'
    next_btn_label = "🎨\nヒント Lv.3へ\n(カラー+図鑑No.)"
elif level == 3:
    img_b64 = get_processed_image_base64(poke["id"], mosaic_size=22)
    img_cls = "quiz-img"
    genus = get_genus_text(poke)
    meta_parts = [f'図鑑 No.{poke["id"]:04d}']
    if genus:
        meta_parts.append(genus)
    else:
        meta_parts.append(f'合計種族値：{poke["total_stats"]}')
    meta_html = " ｜ ".join(meta_parts)
    badges_html = "".join(
        f'<span class="poke-badge" style="background:{color};">{label}</span>'
        for label, color in poke["types"]
    )
    box_html = '<div class="hint-box">Lv.3：カラー表示！ もうすぐわかる？</div>'
    next_btn_label = "🎉\n正解を見る！"
else:
    img_b64 = get_processed_image_base64(poke["id"], mosaic_size=None)
    img_cls = "quiz-img normal"
    genus = get_genus_text(poke)
    meta_html = f'図鑑 No.{poke["id"]:04d}' + (f' ｜ {genus}' if genus else "")
    badges_html = "".join(
        f'<span class="poke-badge" style="background:{color};">{label}</span>'
        for label, color in poke["types"]
    )
    box_html = (
        f'<div class="answer-box">'
        f'<div class="answer-name">{poke["name_ja"]}</div>'
        f'<div class="answer-sub">合計種族値：{poke["total_stats"]}</div>'
        f'</div>'
    )
    next_btn_label = "✅\n正解表示中"

# --- 進行バー ---
pills = []
for lv, label in [(1, "Lv.1"), (2, "Lv.2"), (3, "Lv.3"), (4, "正解")]:
    if level == 4 and lv == 4:
        cls = "level-pill clear"
    elif lv == level:
        cls = "level-pill active"
    elif lv < level:
        cls = "level-pill done"
    else:
        cls = "level-pill"
    pills.append(f'<span class="{cls}">{label}</span>')
level_bar_html = f'<div class="level-bar">{"".join(pills)}</div>'

if img_b64:
    img_html = f'<img class="{img_cls}" src="data:image/png;base64,{img_b64}" alt="pokemon">'
else:
    img_html = '<div style="height:155px;display:flex;align-items:center;justify-content:center;">画像なし</div>'

# --- クイズカード表示 ---
st.markdown(
    f'<div class="quiz-card">'
    f'{level_bar_html}'
    f'<div class="quiz-meta">{meta_html}</div>'
    f'{img_html}'
    f'<div>{badges_html}</div>'
    f'{box_html}'
    f'</div>',
    unsafe_allow_html=True,
)

# --- 操作ボタン（横並び・コンパクト） ---
col1, col2 = st.columns(2)
with col1:
    if st.button(
        next_btn_label,
        type="primary",
        use_container_width=True,
        disabled=(level >= 4),
    ):
        st.session_state.hq_level += 1
        if st.session_state.hq_level == 4:
            st.session_state.hq_pending_se = ANSWER_SOUND_NAME
        st.rerun()
with col2:
    if st.button("🎲\n次のポケモン", use_container_width=True):
        st.session_state.hq_id = random.choice(pool)
        st.session_state.hq_level = 1
        st.rerun()

# --- 一番下の設定トグル（SE / 伝説のみモード） ---
t_col1, t_col2 = st.columns(2)
with t_col1:
    st.session_state.hq_se_enabled = st.toggle(
        "🔊 SE",
        value=st.session_state.hq_se_enabled,
    )
with t_col2:
    leg_toggle = st.toggle(
        "✨ 伝説のみモード",
        value=st.session_state.hq_legendary_only,
    )
    if leg_toggle != st.session_state.hq_legendary_only:
        st.session_state.hq_legendary_only = leg_toggle
        new_pool = legendary_ids if (leg_toggle and legendary_ids) else all_ids
        st.session_state.hq_id = random.choice(new_pool)
        st.session_state.hq_level = 1
        st.rerun()

# --- 効果音の再生（一番下で画面外に隠して再生） ---
if st.session_state.hq_pending_se:
    if st.session_state.hq_se_enabled:
        st.session_state.hq_se_seq += 1
        play_sound_se(st.session_state.hq_pending_se, st.session_state.hq_se_seq)
    st.session_state.hq_pending_se = None