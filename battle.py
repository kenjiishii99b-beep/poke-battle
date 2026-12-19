import json
import os
import random
import streamlit as st

DATA_FILE = "pokemon_data.json"

st.set_page_config(
    page_title="ポケモン種族値バトル",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# スマホ画面向けの余白・文字サイズ調整CSS
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    @media (max-width: 640px) {
        h1 { font-size: 1.6rem !important; }
        h3 { font-size: 1.15rem !important; }
        div[data-testid="stMetricValue"] { font-size: 1.3rem !important; }
        div[data-testid="stMetricLabel"] { font-size: 0.75rem !important; }
        .stButton > button {
            padding: 0.35rem 0.4rem;
            font-size: 0.85rem;
        }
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


def pick_cpu_with_win_rate(my_total: int, all_ids: list, pokemon_db: dict, win_rate: float = 0.8) -> str:
    """指定した勝率（デフォルト80%）になるように相手を選出する"""
    weaker_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] < my_total]
    stronger_or_equal_ids = [pid for pid in all_ids if pokemon_db[pid]["total_stats"] >= my_total]

    if random.random() < win_rate and weaker_ids:
        return random.choice(weaker_ids)
    if stronger_or_equal_ids:
        return random.choice(stronger_or_equal_ids)
    return random.choice(all_ids)


def render_type_badges(types):
    badges_html = ""
    for label, color in types:
        badges_html += (
            f'<span style="background-color:{color}; color:white; '
            f'padding:2px 10px; border-radius:12px; font-weight:bold; '
            f'font-size:0.75rem; margin-right:4px; display:inline-block;">'
            f'{label}</span>'
        )
    st.markdown(badges_html, unsafe_allow_html=True)


def render_pokemon_card(pokemon: dict, title: str, reveal_all: bool):
    with st.container(border=True):
        if not reveal_all:
            st.caption(f"{title} ｜ No.????")
            st.markdown("### ？？？")
            st.markdown(
                '<span style="background-color:#999999; color:white; '
                'padding:2px 10px; border-radius:12px; font-weight:bold; '
                'font-size:0.75rem; display:inline-block;">？？？</span>',
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div style="height:180px; display:flex; align-items:center; '
                'justify-content:center; font-size:4rem; color:#888; '
                'background-color:#f0f2f6; border-radius:12px; margin:12px 0;">'
                '？</div>',
                unsafe_allow_html=True,
            )
            st.divider()
            st.metric("合計種族値", "？？？")
            st.caption("バトル開始で相手が公開")
            return

        st.caption(f"{title} ｜ No.{pokemon['id']:04d}")
        st.markdown(f"### {pokemon['name_ja']}")
        render_type_badges(pokemon["types"])

        if pokemon["image_path"] and os.path.exists(pokemon["image_path"]):
            st.image(pokemon["image_path"], use_container_width=True)
        else:
            st.info("画像なし")

        st.divider()
        st.metric("合計種族値", pokemon["total_stats"])
        with st.expander("種族値の詳細を見る"):
            for stat_key, stat_label in STAT_LABELS.items():
                val = pokemon["stats"].get(stat_key, 0)
                c1, c2 = st.columns([2, 1])
                c1.caption(f"**{stat_label}**")
                c2.caption(f"{val}")
                st.progress(min(val / 255, 1.0))


# --- ローカルデータ読み込み ---
pokemon_db = load_local_data()
if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。先に `python fetch_all.py` を実行してください。")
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

# --- タイトル & 戦績 ---
st.title("⚔️ ポケモン種族値バトル")

s_col1, s_col2, s_col3, s_col4 = st.columns([1, 1, 1, 1.2], vertical_alignment="center")
s_col1.metric("勝ち", st.session_state.score["win"])
s_col2.metric("負け", st.session_state.score["lose"])
s_col3.metric("分", st.session_state.score["draw"])
if s_col4.button("リセット", use_container_width=True):
    st.session_state.score = {"win": 0, "lose": 0, "draw": 0}
    st.rerun()

# --- 手持ち10匹の選択エリア ---
current_my_name = pokemon_db[st.session_state.my_id]["name_ja"]
with st.expander(f"🎮 手持ち10匹から選ぶ（現在: {current_my_name}）", expanded=True):
    if st.button("🔄 10匹を引き直す", use_container_width=True):
        st.session_state.hand_ids = random.sample(all_ids, min(10, len(all_ids)))
        st.session_state.my_id = st.session_state.hand_ids[0]
        st.session_state.cpu_id = None
        st.session_state.battled = False
        st.rerun()

    for i in range(0, len(st.session_state.hand_ids), 5):
        cols = st.columns(5)
        for j in range(5):
            idx = i + j
            if idx >= len(st.session_state.hand_ids):
                break
            pid = st.session_state.hand_ids[idx]
            poke = pokemon_db[pid]
            is_selected = (pid == st.session_state.my_id)

            with cols[j]:
                if poke["image_path"] and os.path.exists(poke["image_path"]):
                    st.image(poke["image_path"], use_container_width=True)
                btn_label = f"●{poke['name_ja'][:3]}" if is_selected else poke["name_ja"][:3]
                btn_type = "primary" if is_selected else "secondary"
                if st.button(
                    btn_label,
                    key=f"pick_{pid}_{idx}",
                    type=btn_type,
                    use_container_width=True,
                    help=poke["name_ja"],
                ):
                    st.session_state.my_id = pid
                    st.session_state.cpu_id = None
                    st.session_state.battled = False
                    st.rerun()

# --- バトルボタン（押すたびに相手を自動選出・勝率約8割） ---
if st.button("⚔️ バトル開始！（相手ランダム）", type="primary", use_container_width=True):
    my_total = pokemon_db[st.session_state.my_id]["total_stats"]
    st.session_state.cpu_id = pick_cpu_with_win_rate(my_total, all_ids, pokemon_db, win_rate=0.8)
    st.session_state.battled = True

    cpu_total = pokemon_db[st.session_state.cpu_id]["total_stats"]
    if my_total > cpu_total:
        st.session_state.score["win"] += 1
    elif my_total < cpu_total:
        st.session_state.score["lose"] += 1
    else:
        st.session_state.score["draw"] += 1
    st.rerun()

# --- 勝敗結果表示 ---
my_poke = pokemon_db[st.session_state.my_id]
cpu_poke = pokemon_db.get(st.session_state.cpu_id) if st.session_state.cpu_id else None

if st.session_state.battled and cpu_poke:
    diff = my_poke["total_stats"] - cpu_poke["total_stats"]
    if diff > 0:
        st.success(f"🎉 **勝ち！**（{my_poke['total_stats']} vs {cpu_poke['total_stats']} ｜ 差: **+{diff}**）")
    elif diff < 0:
        st.error(f"💦 **負け…**（{my_poke['total_stats']} vs {cpu_poke['total_stats']} ｜ 差: **{diff}**）")
    else:
        st.info(f"🤝 **引き分け！**（お互い **{my_poke['total_stats']}** ｜ 差: **0**）")

# --- 対戦カード表示 ---
col_me, col_cpu = st.columns(2)
with col_me:
    render_pokemon_card(my_poke, "👤 自分", reveal_all=True)
with col_cpu:
    render_pokemon_card(cpu_poke, "🤖 相手", reveal_all=st.session_state.battled and cpu_poke is not None)