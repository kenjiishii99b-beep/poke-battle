import base64
import json
import os
import random
import streamlit as st
import streamlit.components.v1 as components

DATA_FILE = "pokemon_data.json"
IMAGE_DIR = "images"
SOUND_DIR = "sounds"
BATTLE_DELAY_MS = 3000  # バトル開始音が鳴ってから結果が出るまでの待ち時間（ミリ秒）

st.set_page_config(
    page_title="ポケモン種族値バトル",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Streamlit側の余白を詰めるCSS
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 0.8rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 0.6rem !important;
        padding-right: 0.6rem !important;
        max-width: 600px !important;
    }
    h1 {
        font-size: 1.3rem !important;
        margin-bottom: 0.1rem !important;
        padding-top: 0 !important;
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
def get_image_base64(poke_id: int) -> str:
    path = get_image_path(poke_id)
    if not path:
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


@st.cache_data
def load_sound_data_uri(sound_name: str) -> str:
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
    return ""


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
    if r < draw_rate and same_ids:
        return random.choice(same_ids)
    if r < draw_rate + win_rate and weaker_ids:
        return random.choice(weaker_ids)
    if stronger_ids:
        return random.choice(stronger_ids)
    return random.choice(all_ids)


def build_battle_pool(my_poke: dict, all_ids: list, pokemon_db: dict, pool_size: int = 24) -> list:
    """JS側で連続バトルできるように、確率調整済みの対戦相手プールを作る"""
    pool = []
    for _ in range(pool_size):
        cid = pick_cpu_with_win_rate(
            my_poke["total_stats"], all_ids, pokemon_db, win_rate=0.6, draw_rate=0.2
        )
        cp = pokemon_db[cid]
        pool.append(
            {
                "id": cp["id"],
                "name_ja": cp["name_ja"],
                "types": cp["types"],
                "total_stats": cp["total_stats"],
                "img_b64": get_image_base64(cp["id"]),
            }
        )
    return pool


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

my_poke = pokemon_db[st.session_state.my_id]

# --- タイトル & 効果音トグル ---
h_col1, h_col2 = st.columns([3, 1.2], vertical_alignment="center")
with h_col1:
    st.title("⚔️ ポケモン種族値バトル")
with h_col2:
    se_enabled = st.toggle("🔊 SE", value=True)

# --- 対戦用データと音声をJSON化してHTML/JSへ渡す ---
my_payload = {
    "id": my_poke["id"],
    "name_ja": my_poke["name_ja"],
    "types": my_poke["types"],
    "total_stats": my_poke["total_stats"],
    "img_b64": get_image_base64(my_poke["id"]),
}
cpu_pool = build_battle_pool(my_poke, all_ids, pokemon_db, pool_size=30)
sounds_payload = {
    "start": load_sound_data_uri("start"),
    "win": load_sound_data_uri("win"),
    "lose": load_sound_data_uri("lose"),
    "draw": load_sound_data_uri("draw"),
}

app_html = f"""
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
  body {{ margin: 0; padding: 2px; background: transparent; color: #111; }}
  .score-bar {{
    display: flex;
    gap: 6px;
    margin-bottom: 8px;
  }}
  .score-box {{
    flex: 1;
    background: #f0f2f6;
    border-radius: 10px;
    padding: 6px 4px;
    text-align: center;
  }}
  .score-label {{ font-size: 11px; color: #555; font-weight: bold; }}
  .score-val {{ font-size: 20px; font-weight: bold; color: #111; line-height: 1.2; }}

  .battle-grid {{
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
  }}
  .poke-card {{
    flex: 1;
    min-width: 0;
    background: #ffffff;
    border: 2px solid #dfe3e8;
    border-radius: 12px;
    padding: 8px 6px;
    text-align: center;
    transition: all 0.2s ease;
  }}
  .poke-card.winner {{
    border: 3px solid #f59e0b;
    background: #fffbeb;
    box-shadow: 0 4px 14px rgba(245, 158, 11, 0.35);
  }}
  .poke-card.loser {{ opacity: 0.72; }}
  .win-crown {{
    display: none;
    background: #f59e0b;
    color: #fff;
    font-size: 11px;
    font-weight: 900;
    padding: 1px 8px;
    border-radius: 999px;
    margin-bottom: 3px;
  }}
  .poke-card.winner .win-crown {{ display: inline-block; }}
  .poke-role {{ font-size: 11px; color: #666; margin-bottom: 2px; }}
  .poke-name {{
    font-size: 16px; font-weight: bold; margin: 2px 0 4px 0;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  .poke-img {{
    width: 100%; max-width: 118px; height: 118px;
    object-fit: contain; margin: 4px auto; display: block;
  }}
  .poke-mystery {{
    width: 100%; max-width: 118px; height: 118px;
    margin: 4px auto; display: flex; align-items: center; justify-content: center;
    background: #f0f2f6; border-radius: 12px; font-size: 42px; color: #888; font-weight: bold;
  }}
  .poke-badge {{
    display: inline-block; color: #fff; padding: 1px 7px;
    border-radius: 10px; font-size: 11px; font-weight: bold; margin: 0 2px;
  }}
  .poke-stat-box {{ margin-top: 6px; padding-top: 6px; border-top: 1px solid #eee; }}
  .poke-stat-label {{ font-size: 11px; color: #666; }}
  .poke-stat-val {{ font-size: 20px; font-weight: bold; color: #111; }}

  .status-box {{
    display: none;
    border-radius: 14px;
    padding: 12px 10px;
    text-align: center;
    margin-bottom: 10px;
    color: #fff;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.16);
  }}
  .status-battling {{
    background: #f59e0b;
    color: #111;
    font-weight: 900;
    font-size: 16px;
  }}
  .status-win {{ background: linear-gradient(135deg, #f59e0b 0%, #ef4444 100%); }}
  .status-lose {{ background: linear-gradient(135deg, #475569 0%, #1e293b 100%); }}
  .status-draw {{ background: linear-gradient(135deg, #3b82f6 0%, #06b6d4 100%); }}
  .result-title {{ font-size: 24px; font-weight: 900; line-height: 1.2; text-shadow: 0 2px 4px rgba(0,0,0,0.25); }}
  .result-sub {{ font-size: 14px; font-weight: bold; margin-top: 4px; }}

  .battle-btn {{
    width: 100%;
    padding: 12px;
    border: none;
    border-radius: 10px;
    background: #ff4b4b;
    color: #fff;
    font-size: 16px;
    font-weight: bold;
    cursor: pointer;
    box-shadow: 0 2px 8px rgba(255, 75, 75, 0.35);
    -webkit-tap-highlight-color: transparent;
  }}
  .battle-btn:disabled {{
    background: #9ca3af;
    cursor: not-allowed;
    box-shadow: none;
  }}
</style>
</head>
<body>
  <div class="score-bar">
    <div class="score-box"><div class="score-label">勝ち</div><div class="score-val" id="sc-win">0</div></div>
    <div class="score-box"><div class="score-label">負け</div><div class="score-val" id="sc-lose">0</div></div>
    <div class="score-box"><div class="score-label">引き分け</div><div class="score-val" id="sc-draw">0</div></div>
  </div>

  <div class="battle-grid">
    <div class="poke-card" id="my-card"></div>
    <div class="poke-card" id="cpu-card"></div>
  </div>

  <div class="status-box" id="status-box"></div>

  <button class="battle-btn" id="battle-btn" type="button">⚔️ バトル開始！（相手ランダム）</button>

<script>
  const myPoke = {json.dumps(my_payload, ensure_ascii=False)};
  const cpuPool = {json.dumps(cpu_pool, ensure_ascii=False)};
  const soundsData = {json.dumps(sounds_payload)};
  const seEnabled = {json.dumps(bool(se_enabled))};
  const delayMs = {BATTLE_DELAY_MS};

  let score = {{ win: 0, lose: 0, draw: 0 }};
  let poolIdx = 0;
  let timerId = null;

  // Audioオブジェクトを事前作成
  const audios = {{}};
  for (const k of ["start", "win", "lose", "draw"]) {{
    if (soundsData[k]) {{
      const a = new Audio(soundsData[k]);
      a.preload = "auto";
      audios[k] = a;
    }}
  }}

  function badgesHtml(types) {{
    return types.map(([label, color]) =>
      `<span class="poke-badge" style="background:${{color}};">${{label}}</span>`
    ).join("");
  }}

  function renderCard(el, p, role, reveal, status) {{
    el.className = "poke-card" + (status ? " " + status : "");
    if (!reveal || !p) {{
      el.innerHTML = `
        <div class="win-crown">👑 WIN</div>
        <div class="poke-role">${{role}} ｜ No.????</div>
        <div class="poke-name">？？？</div>
        <div><span class="poke-badge" style="background:#999;">？？？</span></div>
        <div class="poke-mystery">？</div>
        <div class="poke-stat-box">
          <div class="poke-stat-label">合計種族値</div>
          <div class="poke-stat-val">？？？</div>
        </div>`;
      return;
    }}
    const imgHtml = p.img_b64
      ? `<img class="poke-img" src="data:image/png;base64,${{p.img_b64}}" alt="${{p.name_ja}}">`
      : `<div class="poke-mystery" style="font-size:12px;">画像なし</div>`;
    el.innerHTML = `
      <div class="win-crown">👑 WIN</div>
      <div class="poke-role">${{role}} ｜ No.${{String(p.id).padStart(4, "0")}}</div>
      <div class="poke-name">${{p.name_ja}}</div>
      <div>${{badgesHtml(p.types)}}</div>
      ${{imgHtml}}
      <div class="poke-stat-box">
        <div class="poke-stat-label">合計種族値</div>
        <div class="poke-stat-val">${{p.total_stats}}</div>
      </div>`;
  }}

  function unlockAudioForIOS(audio) {{
    if (!audio) return;
    audio.muted = true;
    const p = audio.play();
    if (p !== undefined) {{
      p.then(() => {{
        audio.pause();
        audio.currentTime = 0;
        audio.muted = false;
      }}).catch(() => {{
        audio.muted = false;
      }});
    }}
  }}

  function playFresh(audio) {{
    if (!audio) return;
    try {{
      audio.muted = false;
      audio.pause();
      audio.currentTime = 0;
      audio.play().catch(e => console.log("play blocked:", e));
    }} catch (e) {{}}
  }}

  const myCard = document.getElementById("my-card");
  const cpuCard = document.getElementById("cpu-card");
  const statusBox = document.getElementById("status-box");
  const battleBtn = document.getElementById("battle-btn");

  // 初期表示
  renderCard(myCard, myPoke, "👤 自分", true, "");
  renderCard(cpuCard, null, "🤖 相手", false, "");

  battleBtn.addEventListener("click", () => {{
    if (timerId) {{
      clearTimeout(timerId);
      timerId = null;
    }}

    // 次の対戦相手をプールから取得
    const cpu = cpuPool[poolIdx % cpuPool.length];
    poolIdx++;

    const diff = myPoke.total_stats - cpu.total_stats;
    let resultKey = "draw";
    if (diff > 0) resultKey = "win";
    else if (diff < 0) resultKey = "lose";

    // iPhone Safari対策：タップした瞬間に結果音もミュート再生でアンロックしておく
    if (seEnabled) {{
      unlockAudioForIOS(audios[resultKey]);
      playFresh(audios.start);
    }}

    // バトル中表示
    battleBtn.disabled = true;
    battleBtn.textContent = "⚔️ バトル中…！";
    renderCard(myCard, myPoke, "👤 自分", true, "");
    renderCard(cpuCard, null, "🤖 相手", false, "");
    statusBox.style.display = "block";
    statusBox.className = "status-box status-battling";
    statusBox.textContent = "⚔️ バトル中…！ 結果発表まで少々お待ちください";

    timerId = setTimeout(() => {{
      if (seEnabled) {{
        // 開始音を止めて結果音を頭から再生
        if (audios.start) {{
          audios.start.pause();
          audios.start.currentTime = 0;
        }}
        playFresh(audios[resultKey]);
      }}

      if (resultKey === "win") {{
        score.win++;
        renderCard(myCard, myPoke, "👤 自分", true, "winner");
        renderCard(cpuCard, cpu, "🤖 相手", true, "loser");
        statusBox.className = "status-box status-win";
        statusBox.innerHTML = `<div class="result-title">🎉 WIN!! 勝ち！</div><div class="result-sub">${{myPoke.total_stats}} vs ${{cpu.total_stats}} ｜ 差 +${{diff}}</div>`;
      }} else if (resultKey === "lose") {{
        score.lose++;
        renderCard(myCard, myPoke, "👤 自分", true, "loser");
        renderCard(cpuCard, cpu, "🤖 相手", true, "winner");
        statusBox.className = "status-box status-lose";
        statusBox.innerHTML = `<div class="result-title">💥 LOSE… 負け</div><div class="result-sub">${{myPoke.total_stats}} vs ${{cpu.total_stats}} ｜ 差 ${{diff}}</div>`;
      }} else {{
        score.draw++;
        renderCard(myCard, myPoke, "👤 自分", true, "");
        renderCard(cpuCard, cpu, "🤖 相手", true, "");
        statusBox.className = "status-box status-draw";
        statusBox.innerHTML = `<div class="result-title">🤝 DRAW! 引き分け</div><div class="result-sub">お互い ${{myPoke.total_stats}} ｜ 差 0</div>`;
      }}

      document.getElementById("sc-win").textContent = score.win;
      document.getElementById("sc-lose").textContent = score.lose;
      document.getElementById("sc-draw").textContent = score.draw;

      battleBtn.disabled = false;
      battleBtn.textContent = "⚔️ もう一回バトル！（相手ランダム）";
      timerId = null;
    }}, delayMs);
  }});
</script>
</body>
</html>
"""

components.html(app_html, height=460, scrolling=False)

# --- 手持ち10匹の選択エリア（カラムのネストなし・小さなイラスト付き） ---
with st.expander(f"🎮 手持ち10匹を変える（現在: {my_poke['name_ja']}）", expanded=False):
    if st.button("🔄 10匹を引き直す", use_container_width=True):
        st.session_state.hand_ids = random.sample(all_ids, min(10, len(all_ids)))
        st.session_state.my_id = st.session_state.hand_ids[0]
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
                        st.rerun()

# --- 種族値の詳細 ---
with st.expander("📊 詳しい種族値"):
    for stat_key, stat_label in STAT_LABELS.items():
        val = my_poke["stats"].get(stat_key, 0)
        st.caption(f"自分 **{stat_label}**: {val}")
        st.progress(min(val / 255, 1.0))