import base64
import json
import os
import random
import time
import streamlit as st

DATA_FILE = "pokemon_data.json"
IMAGE_DIR = "images"
SOUND_DIR = "sounds"
BATTLE_DELAY_SEC = 3.0  # バトル開始音が鳴ってから結果が出るまでの待ち時間（秒）

# 伝説のポケモンの図鑑番号リスト（必要に応じて追加・調整可能）
LEGENDARY_IDS = {
    144, 145, 146, 150,  # 第1世代：三鳥・ミュウツー
    243, 244, 245, 249, 250,  # 第2世代：三犬・ルギア・ホウオウ
    377, 378, 379, 380, 381, 382, 383, 384,  # 第3世代
    480, 481, 482, 483, 484, 485, 486, 487, 488,  # 第4世代
    638, 639, 640, 641, 642, 643, 644, 645, 646,  # 第5世代
    716, 717, 718,  # 第6世代
    772, 773, 785, 786, 787, 788, 789, 790, 791, 792, 800,  # 第7世代
    888, 889, 890, 891, 892, 894, 895, 896, 897, 898, 905,  # 第8世代
    1001, 1002, 1003, 1004, 1007, 1008, 1014, 1015, 1016, 1017, 1024,  # 第9世代
}

st.set_page_config(
    page_title="ポケモン種族値バトル",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# スマホで1画面に収めやすくするCSS ＋ リッチなバトル演出CSS
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.0rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 0.7rem !important;
        padding-right: 0.7rem !important;
        max-width: 600px !important;
    }
    h1 {
        font-size: 1.35rem !important;
        margin-bottom: 0.25rem !important;
        padding-top: 0 !important;
    }
    /* st.audio プレイヤーを非表示にする */
    div[data-testid="stAudio"] {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* スコアバー（常に横並び） */
    .score-bar {
        display: flex;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 10px;
    }
    .score-box {
        flex: 1;
        background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%);
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 6px 4px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(15, 23, 42, 0.05);
    }
    .score-label {
        font-size: 0.7rem;
        color: #64748b;
        font-weight: bold;
    }
    .score-val {
        font-size: 1.25rem;
        font-weight: 900;
        color: #0f172a;
        line-height: 1.2;
    }

    /* アニメーション定義 */
    @keyframes battleShakeLeft {
        0%, 100% { transform: translateX(0) rotate(0deg); }
        20% { transform: translateX(6px) rotate(1.5deg); }
        40% { transform: translateX(-4px) rotate(-1deg); }
        60% { transform: translateX(5px) rotate(1deg); }
        80% { transform: translateX(-2px) rotate(-0.5deg); }
    }
    @keyframes battleShakeRight {
        0%, 100% { transform: translateX(0) rotate(0deg); }
        20% { transform: translateX(-6px) rotate(-1.5deg); }
        40% { transform: translateX(4px) rotate(1deg); }
        60% { transform: translateX(-5px) rotate(-1deg); }
        80% { transform: translateX(2px) rotate(0.5deg); }
    }
    @keyframes cardReveal {
        0% { transform: scale(0.92); opacity: 0.7; }
        70% { transform: scale(1.03); opacity: 1; }
        100% { transform: scale(1); opacity: 1; }
    }
    @keyframes winGlow {
        0%, 100% { box-shadow: 0 0 10px rgba(245, 158, 11, 0.45), 0 4px 14px rgba(245, 158, 11, 0.3); }
        50% { box-shadow: 0 0 22px rgba(245, 158, 11, 0.85), 0 6px 20px rgba(239, 68, 68, 0.35); }
    }
    @keyframes crownBounce {
        0%, 100% { transform: translateY(0); }
        50% { transform: translateY(-3px); }
    }
    @keyframes pulseBanner {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.02); }
    }
    @keyframes popIn {
        0% { transform: scale(0.82); opacity: 0; }
        70% { transform: scale(1.04); opacity: 1; }
        100% { transform: scale(1); opacity: 1; }
    }

    /* 対戦エリア（スマホでも常に横並び） */
    .battle-grid {
        display: flex;
        gap: 8px;
        margin-top: 8px;
        margin-bottom: 12px;
        perspective: 800px;
    }
    .poke-card {
        flex: 1;
        min-width: 0;
        background: #ffffff;
        border: 2px solid #dfe3e8;
        border-radius: 14px;
        padding: 10px 6px;
        text-align: center;
        position: relative;
        transition: all 0.25s ease;
        box-shadow: 0 3px 8px rgba(15, 23, 42, 0.06);
    }
    .poke-card.battling-left {
        border: 2px solid #ef4444;
        animation: battleShakeLeft 0.55s ease-in-out infinite;
    }
    .poke-card.battling-right {
        border: 2px solid #3b82f6;
        animation: battleShakeRight 0.55s ease-in-out infinite;
    }
    .poke-card.revealed {
        animation: cardReveal 0.35s ease-out;
    }
    .poke-card.winner {
        border: 3px solid #f59e0b;
        background: linear-gradient(180deg, #fffbeb 0%, #fef3c7 100%);
        animation: winGlow 1.6s ease-in-out infinite;
    }
    .poke-card.loser {
        opacity: 0.65;
        transform: scale(0.96);
        filter: grayscale(25%);
    }
    .poke-card.draw {
        border: 3px solid #3b82f6;
        background: linear-gradient(180deg, #eff6ff 0%, #dbeafe 100%);
    }
    .win-crown {
        display: inline-block;
        background: linear-gradient(90deg, #f59e0b, #ef4444);
        color: #fff;
        font-size: 0.72rem;
        font-weight: 900;
        padding: 2px 10px;
        border-radius: 999px;
        margin-bottom: 4px;
        animation: crownBounce 1s ease-in-out infinite;
        box-shadow: 0 2px 6px rgba(245, 158, 11, 0.4);
    }
    .poke-role {
        font-size: 0.7rem;
        color: #64748b;
        margin-bottom: 2px;
        font-weight: 600;
    }
    .poke-name {
        font-size: 1.0rem;
        font-weight: 900;
        margin: 2px 0 4px 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        color: #0f172a;
    }
    .poke-img {
        width: 100%;
        max-width: 120px;
        height: 120px;
        object-fit: contain;
        margin: 4px auto;
        display: block;
        filter: drop-shadow(0 4px 6px rgba(0, 0, 0, 0.14));
    }
    .poke-mystery {
        width: 100%;
        max-width: 120px;
        height: 120px;
        margin: 4px auto;
        display: flex;
        align-items: center;
        justify-content: center;
        background: #f0f2f6;
        border-radius: 12px;
        font-size: 1.0rem;
        color: #64748b;
        font-weight: bold;
    }
    .poke-badge {
        display: inline-block;
        color: #fff;
        padding: 1px 8px;
        border-radius: 999px;
        font-size: 0.68rem;
        font-weight: bold;
        margin: 0 2px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.12);
    }
    .poke-stat-box {
        margin-top: 6px;
        padding-top: 6px;
        border-top: 1px dashed #cbd5e1;
    }
    .poke-stat-label {
        font-size: 0.68rem;
        color: #64748b;
        font-weight: 600;
    }
    .poke-stat-val {
        font-size: 1.3rem;
        font-weight: 900;
        color: #0f172a;
    }

    /* バトル中バナー */
    .battling-banner {
        border-radius: 14px;
        padding: 12px 10px;
        text-align: center;
        background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
        color: #1e293b;
        font-weight: 900;
        font-size: 1.15rem;
        margin-bottom: 10px;
        animation: pulseBanner 0.7s ease-in-out infinite;
        box-shadow: 0 4px 12px rgba(245, 158, 11, 0.35);
    }

    /* 勝敗結果バナー（大きく目立つデザイン） */
    .result-banner {
        border-radius: 14px;
        padding: 14px 10px;
        text-align: center;
        color: #ffffff;
        margin-bottom: 10px;
        animation: popIn 0.35s ease-out;
        box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
    }
    .result-win {
        background: linear-gradient(135deg, #f59e0b 0%, #ef4444 100%);
    }
    .result-lose {
        background: linear-gradient(135deg, #475569 0%, #0f172a 100%);
    }
    .result-draw {
        background: linear-gradient(135deg, #2563eb 0%, #06b6d4 100%);
    }
    .result-title {
        font-size: 1.6rem;
        font-weight: 900;
        letter-spacing: 0.06em;
        line-height: 1.2;
        text-shadow: 0 2px 5px rgba(0, 0, 0, 0.3);
    }
    .result-sub {
        font-size: 0.92rem;
        font-weight: bold;
        margin-top: 4px;
        opacity: 0.95;
    }

    /* エキスパンダー（「手持ち10匹を変える」）を目立つボタン風にする */
    div[data-testid="stExpander"] details {
        border: 2px solid #6366f1 !important;
        border-radius: 12px !important;
        background: #ffffff !important;
        box-shadow: 0 3px 10px rgba(99, 102, 241, 0.15) !important;
        overflow: hidden !important;
    }
    div[data-testid="stExpander"] summary {
        background: linear-gradient(90deg, #eef2ff 0%, #e0e7ff 100%) !important;
        padding: 12px 14px !important;
        font-weight: 800 !important;
        color: #1e1b4b !important;
        border-radius: 10px !important;
    }
    div[data-testid="stExpander"] summary:hover {
        background: linear-gradient(90deg, #e0e7ff 0%, #c7d2fe 100%) !important;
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


def get_image_path(poke_id: int) -> str | None:
    path = os.path.join(IMAGE_DIR, f"{poke_id}.png")
    if os.path.exists(path):
        return path
    return None


@st.cache_data
def get_image_base64(poke_id: int) -> str | None:
    path = get_image_path(poke_id)
    if not path:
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
    """連続再生でも確実に鳴るように毎回新しい枠で st.audio(autoplay=True) を出力する"""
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


def pick_cpu_with_win_rate(
    my_total: int,
    all_ids: list,
    pokemon_db: dict,
    win_rate: float = 0.6,
    draw_rate: float = 0.2,
) -> str:
    weaker_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] < my_total]
    same_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] == my_total]
    stronger_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] > my_total]

    r = random.random()
    # 引き分け（20%＝5回に1回）
    if r < draw_rate and same_ids:
        return random.choice(same_ids)
    # 勝ち（60%）
    if r < draw_rate + win_rate and weaker_ids:
        return random.choice(weaker_ids)
    # 負け（残り20%）
    if stronger_ids:
        return random.choice(stronger_ids)
    return random.choice(all_ids)


def build_card_html(
    pokemon: dict,
    title: str,
    status: str = "",
    extra_cls: str = "",
    hide_stat: bool = False,
) -> str:
    card_cls = "poke-card"
    crown_html = ""
    if extra_cls:
        card_cls += f" {extra_cls}"
    if status == "win":
        card_cls += " winner"
        crown_html = '<div class="win-crown">👑 WIN</div>'
    elif status == "lose":
        card_cls += " loser"
    elif status == "draw":
        card_cls += " draw"

    badges = "".join(
        f'<span class="poke-badge" style="background:{color};">{label}</span>'
        for label, color in pokemon["types"]
    )
    img_b64 = get_image_base64(pokemon["id"])
    if img_b64:
        img_html = f'<img class="poke-img" src="data:image/png;base64,{img_b64}" alt="{pokemon["name_ja"]}">'
    else:
        img_html = '<div class="poke-mystery">画像なし</div>'

    stat_display = "？" if hide_stat else str(pokemon["total_stats"])

    return (
        f'<div class="{card_cls}">'
        f'{crown_html}'
        f'<div class="poke-role">{title} ｜ No.{pokemon["id"]:04d}</div>'
        f'<div class="poke-name">{pokemon["name_ja"]}</div>'
        f'<div>{badges}</div>'
        f'{img_html}'
        '<div class="poke-stat-box">'
        '<div class="poke-stat-label">合計種族値</div>'
        f'<div class="poke-stat-val">{stat_display}</div>'
        '</div>'
        '</div>'
    )


# --- ローカルデータ読み込み ---
pokemon_db = load_local_data()
if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。")
    st.stop()

all_ids = list(pokemon_db.keys())
legendary_ids = [pid for pid in all_ids if pokemon_db[pid]["id"] in LEGENDARY_IDS]

# --- セッション状態の初期化 ---
if "legendary_only" not in st.session_state:
    st.session_state.legendary_only = False

hand_pool = legendary_ids if (st.session_state.legendary_only and legendary_ids) else all_ids

if "hand_ids" not in st.session_state:
    st.session_state.hand_ids = random.sample(hand_pool, min(10, len(hand_pool)))
if "my_id" not in st.session_state or st.session_state.my_id not in st.session_state.hand_ids:
    st.session_state.my_id = st.session_state.hand_ids[0]
if "cpu_id" not in st.session_state or st.session_state.cpu_id not in pokemon_db:
    my_total = pokemon_db[st.session_state.my_id]["total_stats"]
    st.session_state.cpu_id = pick_cpu_with_win_rate(
        my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
    )
if "battled" not in st.session_state:
    st.session_state.battled = False
if "battling" not in st.session_state:
    st.session_state.battling = False
if "score" not in st.session_state:
    st.session_state.score = {"win": 0, "lose": 0, "draw": 0}
if "pending_se" not in st.session_state:
    st.session_state.pending_se = None
if "se_seq" not in st.session_state:
    st.session_state.se_seq = 0

# --- タイトル & 効果音トグル ---
h_col1, h_col2 = st.columns([3, 1.2], vertical_alignment="center")
with h_col1:
    st.title("⚔️ ポケモン種族値バトル")
with h_col2:
    se_enabled = st.toggle("🔊 SE", value=True)

# --- 効果音の再生（バトル開始時・結果確定時にそれぞれ1回再生） ---
if st.session_state.pending_se:
    if se_enabled:
        st.session_state.se_seq += 1
        play_sound_se(st.session_state.pending_se, st.session_state.se_seq)
    st.session_state.pending_se = None

# --- スコアバー（常に横並び） ---
sc = st.session_state.score
st.markdown(
    f'<div class="score-bar">'
    f'<div class="score-box"><div class="score-label">勝ち</div><div class="score-val">{sc["win"]}</div></div>'
    f'<div class="score-box"><div class="score-label">負け</div><div class="score-val">{sc["lose"]}</div></div>'
    f'<div class="score-box"><div class="score-label">引き分け</div><div class="score-val">{sc["draw"]}</div></div>'
    f'</div>',
    unsafe_allow_html=True,
)

# --- 対戦カード（常に両方表示・相手の合計種族値は結果発表まで「？」） ---
my_poke = pokemon_db[st.session_state.my_id]
cpu_poke = pokemon_db[st.session_state.cpu_id]
show_result = st.session_state.battled and not st.session_state.battling

my_status = ""
cpu_status = ""
my_extra = "battling-left" if st.session_state.battling else ""
cpu_extra = "battling-right" if st.session_state.battling else ("revealed" if show_result else "")

if show_result:
    diff = my_poke["total_stats"] - cpu_poke["total_stats"]
    if diff > 0:
        my_status, cpu_status = "win", "lose"
    elif diff < 0:
        my_status, cpu_status = "lose", "win"
    else:
        my_status, cpu_status = "draw", "draw"

my_html = build_card_html(my_poke, "👤 自分", status=my_status, extra_cls=my_extra)
cpu_html = build_card_html(
    cpu_poke,
    "🤖 相手",
    status=cpu_status,
    extra_cls=cpu_extra,
    hide_stat=not show_result,
)
st.markdown(f'<div class="battle-grid">{my_html}{cpu_html}</div>', unsafe_allow_html=True)

# --- バトル中演出（開始音を鳴らしてから結果へ移行） ---
if st.session_state.battling:
    st.markdown(
        '<div class="battling-banner">⚔️ バトル中…！ 勝負の行方は…！？</div>',
        unsafe_allow_html=True,
    )
    time.sleep(BATTLE_DELAY_SEC)

    my_total = my_poke["total_stats"]
    cpu_total = cpu_poke["total_stats"]
    st.session_state.battling = False
    st.session_state.battled = True

    if my_total > cpu_total:
        st.session_state.score["win"] += 1
        st.session_state.pending_se = "win"
    elif my_total < cpu_total:
        st.session_state.score["lose"] += 1
        st.session_state.pending_se = "lose"
    else:
        st.session_state.score["draw"] += 1
        st.session_state.pending_se = "draw"
    st.rerun()

# --- 勝敗結果表示（目立つ大型バナー） ---
if show_result:
    diff = my_poke["total_stats"] - cpu_poke["total_stats"]
    if diff > 0:
        st.markdown(
            f'<div class="result-banner result-win">'
            f'<div class="result-title">🎉 WIN!! 勝ち！</div>'
            f'<div class="result-sub">{my_poke["total_stats"]} vs {cpu_poke["total_stats"]} ｜ 差 +{diff}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    elif diff < 0:
        st.markdown(
            f'<div class="result-banner result-lose">'
            f'<div class="result-title">💥 LOSE… 負け</div>'
            f'<div class="result-sub">{my_poke["total_stats"]} vs {cpu_poke["total_stats"]} ｜ 差 {diff}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="result-banner result-draw">'
            f'<div class="result-title">🤝 DRAW! 引き分け</div>'
            f'<div class="result-sub">お互い {my_poke["total_stats"]} ｜ 差 0</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

# --- バトルボタン & 相手チェンジ ---
btn_col1, btn_col2 = st.columns([2.2, 1])
with btn_col1:
    if st.button("⚔️ バトル開始！", type="primary", use_container_width=True):
        if st.session_state.battled:
            my_total = pokemon_db[st.session_state.my_id]["total_stats"]
            st.session_state.cpu_id = pick_cpu_with_win_rate(
                my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
            )
        st.session_state.battling = True
        st.session_state.battled = False
        st.session_state.pending_se = "start"
        st.rerun()
with btn_col2:
    if st.button("🔄 別の相手", use_container_width=True):
        my_total = pokemon_db[st.session_state.my_id]["total_stats"]
        st.session_state.cpu_id = pick_cpu_with_win_rate(
            my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
        )
        st.session_state.battled = False
        st.session_state.battling = False
        st.rerun()

# --- 手持ち10匹の選択エリア（伝説のみモード付き） ---
with st.expander(f"🎮 手持ち10匹を変える（現在: {my_poke['name_ja']}）", expanded=False):
    legendary_toggle = st.toggle(
        "✨ 伝説のみモード（手持ち）",
        value=st.session_state.legendary_only,
    )
    if legendary_toggle != st.session_state.legendary_only:
        st.session_state.legendary_only = legendary_toggle
        new_pool = legendary_ids if (legendary_toggle and legendary_ids) else all_ids
        st.session_state.hand_ids = random.sample(new_pool, min(10, len(new_pool)))
        st.session_state.my_id = st.session_state.hand_ids[0]
        my_total = pokemon_db[st.session_state.my_id]["total_stats"]
        st.session_state.cpu_id = pick_cpu_with_win_rate(
            my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
        )
        st.session_state.battled = False
        st.rerun()

    if st.button("🔄 10匹を引き直す", use_container_width=True):
        st.session_state.hand_ids = random.sample(hand_pool, min(10, len(hand_pool)))
        st.session_state.my_id = st.session_state.hand_ids[0]
        my_total = pokemon_db[st.session_state.my_id]["total_stats"]
        st.session_state.cpu_id = pick_cpu_with_win_rate(
            my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
        )
        st.session_state.battled = False
        st.rerun()

    for i in range(0, len(st.session_state.hand_ids), 2):
        cols = st.columns(2)
        for j in range(2):
            idx = i + j
            if idx >= len(st.session_state.hand_ids):
                break
            pid = st.session_state.hand_ids[idx]
            poke = pokemon_db[pid]
            is_selected = (pid == st.session_state.my_id)
            img_path = get_image_path(poke["id"])
            with cols[j]:
                with st.container(border=True):
                    if img_path:
                        st.image(img_path, width=64)
                    btn_label = f"✅ {poke['name_ja']}" if is_selected else poke["name_ja"]
                    btn_type = "primary" if is_selected else "secondary"
                    if st.button(
                        btn_label,
                        key=f"pick_{pid}_{idx}",
                        type=btn_type,
                        use_container_width=True,
                    ):
                        st.session_state.my_id = pid
                        my_total = pokemon_db[pid]["total_stats"]
                        st.session_state.cpu_id = pick_cpu_with_win_rate(
                            my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
                        )
                        st.session_state.battled = False
                        st.rerun()