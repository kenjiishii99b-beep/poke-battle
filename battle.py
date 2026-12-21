import base64
import json
import os
import random
import time
import streamlit as st
import streamlit.components.v1 as components

DATA_FILE = "pokemon_data.json"
IMAGE_DIR = "images"
SOUND_DIR = "sounds"
BATTLE_DELAY_SEC = 3.0  # バトル開始音が鳴ってから結果が出るまでの待ち時間（秒）

st.set_page_config(
    page_title="ポケモン種族値バトル",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# スマホで1画面に収めやすくするCSS ＋ 勝敗演出CSS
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
    /* st.audio プレイヤーを非表示にする（念のため残す） */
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
        margin-bottom: 8px;
    }
    .score-box {
        flex: 1;
        background: #f0f2f6;
        border-radius: 10px;
        padding: 6px 4px;
        text-align: center;
    }
    .score-label {
        font-size: 0.7rem;
        color: #555;
        font-weight: bold;
    }
    .score-val {
        font-size: 1.2rem;
        font-weight: bold;
        color: #111;
        line-height: 1.2;
    }
    /* 対戦エリア（スマホでも常に横並び） */
    .battle-grid {
        display: flex;
        gap: 8px;
        margin-top: 8px;
        margin-bottom: 10px;
    }
    .poke-card {
        flex: 1;
        min-width: 0;
        background: #ffffff;
        border: 2px solid #dfe3e8;
        border-radius: 12px;
        padding: 8px 6px;
        text-align: center;
        position: relative;
        transition: all 0.2s ease;
    }
    .poke-card.winner {
        border: 3px solid #f59e0b;
        background: #fffbeb;
        box-shadow: 0 4px 14px rgba(245, 158, 11, 0.35);
    }
    .poke-card.loser {
        opacity: 0.72;
    }
    .win-crown {
        display: inline-block;
        background: #f59e0b;
        color: #fff;
        font-size: 0.7rem;
        font-weight: 900;
        padding: 1px 8px;
        border-radius: 999px;
        margin-bottom: 3px;
    }
    .poke-role {
        font-size: 0.7rem;
        color: #666;
        margin-bottom: 2px;
    }
    .poke-name {
        font-size: 1.0rem;
        font-weight: bold;
        margin: 2px 0 4px 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .poke-img {
        width: 100%;
        max-width: 120px;
        height: 120px;
        object-fit: contain;
        margin: 4px auto;
        display: block;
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
        font-size: 2.8rem;
        color: #888;
        font-weight: bold;
    }
    .poke-badge {
        display: inline-block;
        color: #fff;
        padding: 1px 7px;
        border-radius: 10px;
        font-size: 0.68rem;
        font-weight: bold;
        margin: 0 2px;
    }
    .poke-stat-box {
        margin-top: 6px;
        padding-top: 6px;
        border-top: 1px solid #eee;
    }
    .poke-stat-label {
        font-size: 0.68rem;
        color: #666;
    }
    .poke-stat-val {
        font-size: 1.25rem;
        font-weight: bold;
        color: #111;
    }
    /* 勝敗結果バナー（大きく目立つデザイン） */
    @keyframes popIn {
        0% { transform: scale(0.85); opacity: 0; }
        70% { transform: scale(1.03); opacity: 1; }
        100% { transform: scale(1); opacity: 1; }
    }
    .result-banner {
        border-radius: 14px;
        padding: 12px 10px;
        text-align: center;
        color: #ffffff;
        margin-bottom: 10px;
        animation: popIn 0.3s ease-out;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.18);
    }
    .result-win {
        background: linear-gradient(135deg, #f59e0b 0%, #ef4444 100%);
    }
    .result-lose {
        background: linear-gradient(135deg, #475569 0%, #1e293b 100%);
    }
    .result-draw {
        background: linear-gradient(135deg, #3b82f6 0%, #06b6d4 100%);
    }
    .result-title {
        font-size: 1.55rem;
        font-weight: 900;
        letter-spacing: 0.05em;
        line-height: 1.2;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.25);
    }
    .result-sub {
        font-size: 0.9rem;
        font-weight: bold;
        margin-top: 4px;
        opacity: 0.95;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

STAT_LABELS = {
    "hp": "HP",
    "attack": "こうげき",
    "defense": "ぼうぎょ",
    "special-attack": "とくこう",
    "special-defense": "とくぼう",
    "speed": "すばやさ",
}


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
def load_sound_data_uri(sound_name: str) -> str | None:
    """soundsフォルダから mp3 または wav を読み込み Data URI を返す"""
    candidates = [
        (os.path.join(SOUND_DIR, f"{sound_name}.mp3"), "audio/mpeg"),
        (os.path.join(SOUND_DIR, f"{sound_name}.wav"), "audio/wav"),
    ]
    for path, mime in candidates:
        if os.path.exists(path):
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("utf-8")
                return f"data:{mime};base64,{b64}"
    return None


def play_battle_audio_sequence(result_name: str, delay_sec: float, se_seq: int):
    """開始音をすぐ鳴らし、delay_sec秒後に結果音を鳴らすJSを埋め込む"""
    start_uri = load_sound_data_uri("start")
    result_uri = load_sound_data_uri(result_name)
    delay_ms = int(delay_sec * 1000)

    start_js = f'"{start_uri}"' if start_uri else "null"
    result_js = f'"{result_uri}"' if result_uri else "null"

    components.html(
        f"""
        <!-- seq: {se_seq} -->
        <script>
        (function() {{
            const startSrc = {start_js};
            const resultSrc = {result_js};
            if (startSrc) {{
                const a1 = new Audio(startSrc);
                a1.play().catch(e => console.log("start audio blocked:", e));
            }}
            if (resultSrc) {{
                setTimeout(() => {{
                    const a2 = new Audio(resultSrc);
                    a2.play().catch(e => console.log("result audio blocked:", e));
                }}, {delay_ms});
            }}
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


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


def build_card_html(pokemon: dict | None, title: str, reveal_all: bool, status: str = "") -> str:
    card_cls = "poke-card"
    crown_html = ""
    if status == "win":
        card_cls += " winner"
        crown_html = '<div class="win-crown">👑 WIN</div>'
    elif status == "lose":
        card_cls += " loser"

    if not reveal_all or not pokemon:
        return (
            f'<div class="{card_cls}">'
            f'<div class="poke-role">{title} ｜ No.????</div>'
            '<div class="poke-name">？？？</div>'
            '<div><span class="poke-badge" style="background:#999;">？？？</span></div>'
            '<div class="poke-mystery">？</div>'
            '<div class="poke-stat-box">'
            '<div class="poke-stat-label">合計種族値</div>'
            '<div class="poke-stat-val">？？？</div>'
            '</div>'
            '</div>'
        )

    badges = "".join(
        f'<span class="poke-badge" style="background:{color};">{label}</span>'
        for label, color in pokemon["types"]
    )
    img_b64 = get_image_base64(pokemon["id"])
    if img_b64:
        img_html = f'<img class="poke-img" src="data:image/png;base64,{img_b64}" alt="{pokemon["name_ja"]}">'
    else:
        img_html = '<div class="poke-mystery" style="font-size:0.8rem;">画像なし</div>'

    return (
        f'<div class="{card_cls}">'
        f'{crown_html}'
        f'<div class="poke-role">{title} ｜ No.{pokemon["id"]:04d}</div>'
        f'<div class="poke-name">{pokemon["name_ja"]}</div>'
        f'<div>{badges}</div>'
        f'{img_html}'
        '<div class="poke-stat-box">'
        '<div class="poke-stat-label">合計種族値</div>'
        f'<div class="poke-stat-val">{pokemon["total_stats"]}</div>'
        '</div>'
        '</div>'
    )


# --- ローカルデータ読み込み ---
pokemon_db = load_local_data()
if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。")
    st.stop()

all_ids = list(pokemon_db.keys())

# --- セッション状態の初期化 ---
if "hand_ids" not in st.session_state:
    st.session_state.hand_ids = random.sample(all_ids, min(10, len(all_ids)))
if "my_id" not in st.session_state or st.session_state.my_id not in st.session_state.hand_ids:
    st.session_state.my_id = st.session_state.hand_ids[0]
if "cpu_id" not in st.session_state:
    st.session_state.cpu_id = None
if "battled" not in st.session_state:
    st.session_state.battled = False
if "battling" not in st.session_state:
    st.session_state.battling = False
if "score" not in st.session_state:
    st.session_state.score = {"win": 0, "lose": 0, "draw": 0}
if "pending_result" not in st.session_state:
    st.session_state.pending_result = None
if "se_seq" not in st.session_state:
    st.session_state.se_seq = 0

# --- タイトル & 効果音トグル ---
h_col1, h_col2 = st.columns([3, 1.2], vertical_alignment="center")
with h_col1:
    st.title("⚔️ ポケモン種族値バトル")
with h_col2:
    se_enabled = st.toggle("🔊 SE", value=True)

# --- 音声の予約再生（開始音は今すぐ、結果音は3秒後） ---
if st.session_state.pending_result:
    if se_enabled:
        st.session_state.se_seq += 1
        play_battle_audio_sequence(
            st.session_state.pending_result,
            BATTLE_DELAY_SEC,
            st.session_state.se_seq,
        )
    st.session_state.pending_result = None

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

# --- 対戦カード（常に横並び・勝者ハイライト付き） ---
my_poke = pokemon_db[st.session_state.my_id]
cpu_poke = pokemon_db.get(st.session_state.cpu_id) if st.session_state.cpu_id else None
show_result = st.session_state.battled and not st.session_state.battling and cpu_poke is not None

my_status = ""
cpu_status = ""
if show_result:
    diff = my_poke["total_stats"] - cpu_poke["total_stats"]
    if diff > 0:
        my_status, cpu_status = "win", "lose"
    elif diff < 0:
        my_status, cpu_status = "lose", "win"

my_html = build_card_html(my_poke, "👤 自分", reveal_all=True, status=my_status)
cpu_html = build_card_html(cpu_poke, "🤖 相手", reveal_all=show_result, status=cpu_status)
st.markdown(f'<div class="battle-grid">{my_html}{cpu_html}</div>', unsafe_allow_html=True)

# --- バトル中演出（3秒待ってからスコア反映＆結果画面を表示） ---
if st.session_state.battling:
    st.warning("⚔️ **バトル中…！**")
    time.sleep(BATTLE_DELAY_SEC)

    my_total = pokemon_db[st.session_state.my_id]["total_stats"]
    cpu_total = pokemon_db[st.session_state.cpu_id]["total_stats"]
    if my_total > cpu_total:
        st.session_state.score["win"] += 1
    elif my_total < cpu_total:
        st.session_state.score["lose"] += 1
    else:
        st.session_state.score["draw"] += 1

    st.session_state.battling = False
    st.session_state.battled = True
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

# --- バトルボタン（押した瞬間に相手と勝敗を確定し、2つの音を予約） ---
if st.button("⚔️ バトル開始！（相手ランダム）", type="primary", use_container_width=True):
    my_total = pokemon_db[st.session_state.my_id]["total_stats"]
    st.session_state.cpu_id = pick_cpu_with_win_rate(
        my_total, all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
    )
    cpu_total = pokemon_db[st.session_state.cpu_id]["total_stats"]
    if my_total > cpu_total:
        st.session_state.pending_result = "win"
    elif my_total < cpu_total:
        st.session_state.pending_result = "lose"
    else:
        st.session_state.pending_result = "draw"

    st.session_state.battling = True
    st.session_state.battled = False
    st.rerun()

# --- 手持ち10匹の選択エリア（カラムのネストなし・小さなイラスト付き） ---
with st.expander(f"🎮 手持ち10匹を変える（現在: {my_poke['name_ja']}）", expanded=False):
    if st.button("🔄 10匹を引き直す", use_container_width=True):
        st.session_state.hand_ids = random.sample(all_ids, min(10, len(all_ids)))
        st.session_state.my_id = st.session_state.hand_ids[0]
        st.session_state.cpu_id = None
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
                        st.session_state.cpu_id = None
                        st.session_state.battled = False
                        st.rerun()

# --- 種族値の詳細 & リセット ---
with st.expander("📊 詳しい種族値・リセット"):
    for stat_key, stat_label in STAT_LABELS.items():
        val = my_poke["stats"].get(stat_key, 0)
        st.caption(f"自分 **{stat_label}**: {val}")
        st.progress(min(val / 255, 1.0))
    if st.button("戦績をリセット", use_container_width=True):
        st.session_state.score = {"win": 0, "lose": 0, "draw": 0}
        st.rerun()