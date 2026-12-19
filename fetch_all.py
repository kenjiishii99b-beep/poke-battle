import json
import os
import streamlit as st

DATA_FILE = "pokemon_data.json"

st.set_page_config(
    page_title="ローカル日本語ポケモン図鑑",
    page_icon="📖",
    layout="centered",
)

STAT_LABELS = {
    "hp": "HP",
    "attack": "こうげき",
    "defense": "ぼうぎょ",
    "special-attack": "とくこう",
    "special-defense": "とくぼう",
    "speed": "すばやさ",
}


def hira_to_kata(text: str) -> str:
    return "".join(
        chr(ord(ch) + 0x60) if 0x3041 <= ord(ch) <= 0x3096 else ch
        for ch in text
    )


@st.cache_data
def load_local_data():
    if not os.path.exists(DATA_FILE):
        return {}, {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    ja_map = {v["name_ja"]: k for k, v in data.items()}
    return data, ja_map


def resolve_query(raw_input: str, data: dict, ja_map: dict) -> str:
    text = raw_input.strip()
    if text.isdigit() and text in data:
        return text

    kata = hira_to_kata(text)
    if kata in ja_map:
        return ja_map[kata]

    for ja_name, pid in ja_map.items():
        if kata in ja_name:
            return pid

    return text


def render_type_badges(types):
    badges_html = ""
    for label, color in types:
        badges_html += (
            f'<span style="background-color:{color}; color:white; '
            f'padding:4px 14px; border-radius:16px; font-weight:bold; '
            f'font-size:0.85rem; margin-right:6px; display:inline-block;">'
            f'{label}</span>'
        )
    st.markdown(badges_html, unsafe_allow_html=True)


# --- ローカルデータ読み込み ---
pokemon_db, ja_name_map = load_local_data()

if not pokemon_db:
    st.error(f"「{DATA_FILE}」が見つかりません。先に `python fetch_all.py` を実行してデータをダウンロードしてください。")
    st.stop()

if "current_id" not in st.session_state:
    st.session_state.current_id = "1"

# --- サイドバー ---
with st.sidebar:
    st.header("🔍 ポケモン検索")
    with st.form("search_form"):
        search_input = st.text_input(
            "日本語名 または 図鑑番号",
            placeholder="例: ピカチュウ、ふしぎだね、25",
        )
        submitted = st.form_submit_button("検索する", use_container_width=True)
        if submitted and search_input.strip():
            st.session_state.current_id = resolve_query(search_input, pokemon_db, ja_name_map)
            st.rerun()

    st.divider()
    st.caption("クイック表示")
    quick_list = [
        ("フシギダネ", "1"),
        ("リザードン", "6"),
        ("ピカチュウ", "25"),
        ("ゲンガー", "94"),
        ("イーブイ", "133"),
        ("ミュウツー", "150"),
    ]
    q_cols = st.columns(2)
    for i, (label, q_id) in enumerate(quick_list):
        if q_cols[i % 2].button(label, key=f"quick_{q_id}", use_container_width=True):
            st.session_state.current_id = q_id
            st.rerun()

# --- メイン画面 ---
st.title("📖 ポケモン図鑑")

pokemon = pokemon_db.get(st.session_state.current_id)

if not pokemon:
    st.error(
        f"「{st.session_state.current_id}」が見つかりませんでした。"
        "日本語名（例: ピカチュウ）や図鑑番号（1〜1025）を確認してください。"
    )
else:
    nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
    with nav_col1:
        if pokemon["id"] > 1:
            if st.button("← 前へ", use_container_width=True):
                st.session_state.current_id = str(pokemon["id"] - 1)
                st.rerun()
    with nav_col3:
        if pokemon["id"] < 1025:
            if st.button("次へ →", use_container_width=True):
                st.session_state.current_id = str(pokemon["id"] + 1)
                st.rerun()

    with st.container(border=True):
        col_img, col_info = st.columns([1, 1.3], vertical_alignment="center")

        with col_img:
            if pokemon["image_path"] and os.path.exists(pokemon["image_path"]):
                st.image(pokemon["image_path"], use_container_width=True)
            else:
                st.info("画像がありません")

        with col_info:
            st.caption(f"図鑑 No. {pokemon['id']:04d}")
            st.markdown(f"## {pokemon['name_ja']}")
            st.markdown(f"**分類**: {pokemon['genus']}")
            render_type_badges(pokemon["types"])

            st.write("")
            m_col1, m_col2 = st.columns(2)
            m_col1.metric("たかさ", f"{pokemon['height_m']} m")
            m_col2.metric("おもさ", f"{pokemon['weight_kg']} kg")

        st.divider()

        st.markdown("##### 📝 図鑑説明")
        st.write(pokemon["flavor_text"])

        st.write("")

        st.markdown(f"##### 📊 種族値（合計: **{pokemon['total_stats']}**）")
        for stat_key, stat_label in STAT_LABELS.items():
            val = pokemon["stats"].get(stat_key, 0)
            s_col1, s_col2, s_col3 = st.columns([1.2, 0.6, 3.2], vertical_alignment="center")
            s_col1.write(f"**{stat_label}**")
            s_col2.write(f"{val}")
            s_col3.progress(min(val / 255, 1.0))