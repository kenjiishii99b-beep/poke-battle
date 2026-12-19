import base64
import json
import os
import random
import streamlit as st
import streamlit.components.v1 as components

DATA_FILE = "pokemon_data.json"
IMAGE_DIR = "images"

st.set_page_config(
    page_title="ポケモン種族値バトル",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# スマホで1画面に収めやすくするCSS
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
        margin-bottom: 8px;
    }
    .poke-card {
        flex: 1;
        min-width: 0;
        background: #ffffff;
        border: 1px solid #dfe3e8;
        border-radius: 12px;
        padding: 8px 6px;
        text-align: center;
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
        max-width: 125px;
        height: 125px;
        object-fit: contain;
        margin: 4px auto;
        display: block;
    }
    .poke-mystery {
        width: 100%;
        max-width: 125px;
        height: 125px;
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
    """Windows(\)とLinux(/)の両方で画像パスを解決する"""
    path = os.path.join(IMAGE_DIR, f"{poke_id}.png")
    if os.path.exists(path):
        return path
    return None


@st.cache_data
def get_image_base64(poke_id: int) -> str | None:
    """HTMLカードに埋め込むためのBase64画像を返す"""
    path = get_image_path(poke_id)
    if not path:
        return None
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def play_8bit_se(result: str, trigger_id: int):
    """Web Audio API で8bit風の効果音を鳴らす"""
    if result == "win":
        # ド・ミ・ソ・高いド（明るいファンファーレ）
        notes = "[523.25, 659.25, 783.99, 1046.50]"
        step = 0.09
    elif result == "lose":
        # ソ・ファ・ミ♭・ド（下降音）
        notes = "[392.00, 349.23, 311.13, 261.63]"
        step = 0.12
    else:
        # ラ・ラ（引き分け）
        notes = "[440.00, 440.00]"
        step = 0.12

    components.html(
        f"""
        <!-- trigger:{trigger_id} -->
        <script>
        (function() {{
            try {{
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                const ctx = new AudioCtx();
                const notes = {notes};
                const step = {step};
                notes.forEach((freq, i) => {{
                    const osc = ctx.createOscillator();
                    const gain = ctx.createGain();
                    osc.type = "square";
                    const start = ctx.currentTime + i * step;
                    osc.frequency.setValueAtTime(freq, start);
                    gain.gain.setValueAtTime(0.08, start);
                    gain.gain.exponentialRampToValueAtTime(0.001, start + step + 0.04);
                    osc.connect(gain);
                    gain.connect(ctx.destination);
                    osc.start(start);
                    osc.stop(start + step + 0.05);
                }});
            }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
    )


def pick_cpu_with_win_rate(my_total: int, all_ids: list, pokemon_db: dict, win_rate: float = 0.8) -> str:
    weaker_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] < my_total]
    stronger_or_equal_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] >= my_total]
    if random.random() < win_rate and weaker_ids:
        return random.choice(weaker_ids)
    if stronger_or_equal_ids:
        return random.choice(stronger_or_equal_ids)
    return random.choice(all_ids)


def build_card_html(pokemon: dict | None, title: str, reveal_all: bool) -> str:
    if not reveal_all or not pokemon:
        return (
            '<div class="poke-card">'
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
        '<div class="poke-card">'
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
if "score" not in st.session_state:
    st.session_state.score = {"win": 0, "lose": 0, "draw": 0}
if "pending_se" not in st.session_state:
    st.session_state.pending_se = None
if "battle_count" not in st.session_state:
    st.session_state.battle_count = 0

# --- タイトル & 効果音トグル ---
h_col1, h_col2 = st.columns([3, 1.2], vertical_alignment="center")
with h_col1:
    st.title("⚔️ ポケモン種族値バトル")
with h_col2:
    se_enabled = st.toggle("🔊 SE", value=True)

# --- 効果音の再生（バトル直後のみ1回再生） ---
if st.session_state.pending_se:
    if se_enabled:
        play_8bit_se(st.session_state.pending_se, st.session_state.battle_count)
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

# --- 対戦カード（常に横並び・1画面に収まる） ---
my_poke = pokemon_db[st.session_state.my_id]
cpu_poke = pokemon_db.get(st.session_state.cpu_id) if st.session_state.cpu_id else None

my_html = build_card_html(my_poke, "👤 自分", reveal_all=True)
cpu_html = build_card_html(cpu_poke, "🤖 相手", reveal_all=st.session_state.battled and cpu_poke is not None)
st.markdown(f'<div class="battle-grid">{my_html}{cpu_html}</div>', unsafe_allow_html=True)

# --- 勝敗結果表示 ---
if st.session_state.battled and cpu_poke:
    diff = my_poke["total_stats"] - cpu_poke["total_stats"]
    if diff > 0:
        st.success(f"🎉 **勝ち！**（{my_poke['total_stats']} vs {cpu_poke['total_stats']} ｜ 差: **+{diff}**）")
    elif diff < 0:
        st.error(f"💦 **負け…**（{my_poke['total_stats']} vs {cpu_poke['total_stats']} ｜ 差: **{diff}**）")
    else:
        st.info(f"🤝 **引き分け！**（お互い **{my_poke['total_stats']}** ｜ 差: **0**）")

# --- バトルボタン ---
if st.button("⚔️ バトル開始！（相手ランダム）", type="primary", use_container_width=True):
    my_total = pokemon_db[st.session_state.my_id]["total_stats"]
    st.session_state.cpu_id = pick_cpu_with_win_rate(my_total, all_ids, pokemon_db, win_rate=0.8)
    st.session_state.battled = True
    st.session_state.battle_count += 1

    cpu_total = pokemon_db[st.session_state.cpu_id]["total_stats"]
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