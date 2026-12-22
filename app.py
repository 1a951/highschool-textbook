"""高中课本知识要点 —— Streamlit 应用。

视图层级：
  1. 首页：9 个科目竖排 9 列，每科一个纯色进入键，彩虹色铺开。
  2. 年级选择页：进入某科后，按年级从上到下横排彩色色块。
  3. 立体书阅读器：纯白背景 + 阴影的立体书，方向键翻页，双击铺满。
"""

import streamlit as st
import streamlit.components.v1 as components

from data.books import SUBJECTS, GRADES, BOOKS
from data.page_image import generate_page_image
from data.knowledge import match_knowledge

st.set_page_config(page_title="高中课本知识要点", layout="wide")

# ---------------------------------------------------------------------------
# 全局 CSS
# ---------------------------------------------------------------------------
GLOBAL_CSS = """
<style>
  html, body, .stApp {
    background: #ffffff;
  }
  .block-container { padding-top: 2.5rem; padding-bottom: 2rem; max-width: 1200px; }
  /* 隐藏 Streamlit 顶部深色 header 工具栏，避免遮挡内容 */
  header[data-testid="stHeader"] {
    background: transparent !important;
  }
  #MainMenu, footer { visibility: hidden; }
</style>
"""

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 视图状态
# ---------------------------------------------------------------------------
if "view" not in st.session_state:
    st.session_state.view = "home"          # home / subject / reader
if "subject" not in st.session_state:
    st.session_state.subject = None
if "book" not in st.session_state:
    st.session_state.book = None


def go_home():
    st.session_state.view = "home"
    st.session_state.subject = None
    st.session_state.book = None


def go_subject(subject):
    st.session_state.view = "subject"
    st.session_state.subject = subject


def go_reader(book):
    st.session_state.view = "reader"
    st.session_state.book = book


# ---------------------------------------------------------------------------
# 视图 1：首页（彩虹竖列）
# ---------------------------------------------------------------------------
def render_home():
    st.markdown("<h1 style='text-align:center;margin-bottom:0.2rem;'>📚 高中课本知识要点</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#888;margin-bottom:2rem;'>选择科目开始阅读</p>", unsafe_allow_html=True)

    # 只给 9 个科目按钮上色 + 竖排文字（改 background/color/文字方向，不碰按钮尺寸）
    color_rules = []
    for i, subj in enumerate(SUBJECTS, start=1):
        c = subj["color"]
        color_rules.append(
            f'.stHorizontalBlock > .stColumn:nth-child({i}) button[kind="secondary"] {{'
            f'background-color: {c} !important; color: #fff !important; border: none !important; }}'
        )
    st.markdown(
        "<style>"
        + "".join(color_rules)
        + """
        .stHorizontalBlock button[kind="secondary"] {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 0.6rem !important;
            min-height: 300px !important;
            white-space: pre-line !important;
            line-height: 1.1 !important;
            border-radius: 16px !important;
            box-shadow: 0 10px 24px rgba(0,0,0,0.22) !important;
            transition: transform .22s cubic-bezier(.4,.1,.2,1), box-shadow .22s ease !important;
        }
        .stHorizontalBlock button[kind="secondary"]:hover {
            transform: translateY(-10px) !important;
            box-shadow: 0 18px 34px rgba(0,0,0,0.32) !important;
        }
        .stHorizontalBlock button[kind="secondary"] .st-emotion-cache-none {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            gap: 0.6rem !important;
        }
        .stHorizontalBlock button[kind="secondary"] p {
            writing-mode: vertical-rl !important;
            text-orientation: upright !important;
            letter-spacing: 0.35em !important;
            font-size: 1.5rem !important;
            font-weight: 700 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    cols = st.columns(len(SUBJECTS))
    for col, subj in zip(cols, SUBJECTS):
        with col:
            st.button(
                f"{subj['emoji']}\n{subj['name']}",
                key=f"subject_{subj['name']}",
                on_click=go_subject,
                args=(subj["name"],),
                use_container_width=True,
            )


# ---------------------------------------------------------------------------
# 视图 2：年级选择页
# ---------------------------------------------------------------------------
def render_subject():
    subject = st.session_state.subject
    subj_meta = next((s for s in SUBJECTS if s["name"] == subject), None)
    if subj_meta is None:
        go_home()
        st.rerun()
        return
    color = subj_meta["color"]

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:14px;margin-bottom:1rem;">
            <span style="background:{color};color:#fff;padding:6px 16px;border-radius:20px;font-weight:700;">{subject}</span>
            <span style="font-size:1.2rem;color:#333;">选择年级 · 点击色条直接进入该年级</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 年级色条按钮用 primary 类型上色（科目主题色），书名/返回保持默认 secondary
    st.markdown(
        f"<style>div[data-testid='stButton'] button[kind='primary'] {{"
        f"background-color: {color} !important; color: #fff !important; border: none !important; "
        f"border-radius: 8px !important; "
        f"box-shadow: 0 3px 8px rgba(0,0,0,0.14) !important; "
        f"transition: transform .2s ease, box-shadow .2s ease, opacity .2s ease; }}"
        f"div[data-testid='stButton'] button[kind='primary']:hover {{"
        f"transform: translateY(-2px) !important; "
        f"box-shadow: 0 7px 18px rgba(0,0,0,0.26) !important; }}"
        f"</style>",
        unsafe_allow_html=True,
    )

    books_by_grade = BOOKS[subject]
    for grade in GRADES:
        grade_books = books_by_grade[grade]

        st.button(
            f"{grade} → 进入",
            key=f"grade_{subject}_{grade}",
            on_click=go_reader,
            args=(grade_books[0],),
            type="primary",
            use_container_width=True,
        )

        # 书名按钮
        bcols = st.columns(len(grade_books))
        for col, book in zip(bcols, grade_books):
            with col:
                st.button(book["title"], key=f"book_{subject}_{grade}_{book['title']}",
                          on_click=go_reader, args=(book,),
                          use_container_width=True)

    st.button("← 返回首页", on_click=go_home)


# ---------------------------------------------------------------------------
# 视图 3：立体书阅读器
# ---------------------------------------------------------------------------
def render_reader():
    book = st.session_state.book
    subject = st.session_state.subject
    subj_meta = next((s for s in SUBJECTS if s["name"] == subject), None)
    if subj_meta is None or not _is_valid_book(book):
        go_home()
        st.rerun()
        return
    color = subj_meta["color"]

    chapters = book.get("chapters", [])
    title = book["title"]
    total = len(chapters)

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
            <span style="font-size:1.05rem;color:#333;">
                <b style="color:{color};">{subject}</b> · {title}
                <span style="color:#bbb;">（共 {total} 节）</span>
            </span>
            <span style="color:#aaa;font-size:0.9rem;">← → 翻页 / 点击书页翻页 &nbsp;|&nbsp; 双击书本铺满 / 还原</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 每章渲染为一页（图片页，含知识点）
    pages = []
    total = len(chapters)
    for idx, ch in enumerate(chapters):
        knowledge = match_knowledge(subject, ch.get("title", ""))
        pages.append({
            "title": ch.get("title", ""),
            "img": ch.get("image", "") or generate_page_image(
                subject, title, ch, color, idx + 1, total, knowledge=knowledge),
        })

    render_book_widget(color=color, title=title, subject=subject, pages=pages)

    # 底部控制
    st.button("← 返回科目", on_click=go_subject, args=(subject,))


def render_book_widget(color, title, subject, pages):
    """渲染立体书 HTML 组件。用 CSS 3D 表现书本厚度与阴影，JS 处理翻页/铺满。

    pages: 列表，每项 {"title": str, "img": str(data URL 或 http URL)}。
    """
    n = len(pages)

    # 封面文案
    cover_html = f"""
    <div class="book-cover">
      <div class="book-spine"></div>
      <div class="cover-title">{title}</div>
      <div class="cover-subject">{subject}</div>
    </div>
    """

    # 内页：每页一张图
    pages_html = ""
    for idx, p in enumerate(pages):
        img_src = p.get("img", "")
        pages_html += (
            f'<div class="page"><div class="page-inner">'
            f'<img class="page-img" src="{img_src}" alt="第{idx + 1}页"/>'
            f'</div></div>\n'
        )

    component = f"""
    <style>
      .reader-root {{
        --book-color: {color};
        background: #ffffff;
        width: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: 20px 0;
      }}
      .book-stage {{
        position: relative;
        perspective: 2200px;
        width: min(760px, 90vw);
        height: 560px;
        cursor: pointer;
        transition: transform .4s ease;
      }}
      .book {{
        position: absolute;
        left: 50%;
        top: 50%;
        width: 520px;
        height: 460px;
        transform-style: preserve-3d;
        transition: transform .6s cubic-bezier(.4,.1,.2,1);
      }}
      .book-face {{
        position: absolute;
        top: 0; left: 0;
        width: 520px; height: 460px;
        border-radius: 6px;
        backface-visibility: hidden;
        background: #fff;
        border: 1px solid #e0e0e0;
        box-shadow: inset 0 0 40px rgba(0,0,0,0.03);
        overflow: hidden;
      }}
      .book-cover {{
        position: absolute; top:0; left:0; width:100%; height:100%;
        background: linear-gradient(135deg, var(--book-color), color-mix(in srgb, var(--book-color) 70%, #000));
        border-radius: 6px;
        display:flex; flex-direction:column; align-items:center; justify-content:center;
        color:#fff;
      }}
      .cover-title {{ font-size: 2.2rem; font-weight:800; padding: 0 20px; text-align:center; }}
      .cover-subject {{
        margin-top: 16px; font-size: 1.1rem; letter-spacing: 4px;
        padding: 4px 18px; border: 1px solid rgba(255,255,255,0.7); border-radius: 20px;
      }}
      .book-spine {{
        position:absolute; left:0; top:0; width:26px; height:100%;
        background: linear-gradient(90deg, rgba(0,0,0,0.25), rgba(0,0,0,0));
      }}
      .page {{
        position: absolute; top:0; left:0; width:100%; height:100%;
        background:#fff; border-radius:6px;
        border:1px solid #eee;
        transform-origin: left center;
        transition: transform .6s cubic-bezier(.4,.1,.2,1);
      }}
      /* 页角卷曲：未翻的页面右侧叠加渐变阴影，翻动时产生纸张卷曲感 */
      .page::before {{
        content: "";
        position: absolute; top: 0; right: 0;
        width: 60px; height: 100%;
        background: linear-gradient(90deg, rgba(0,0,0,0), rgba(0,0,0,0.06));
        pointer-events: none;
        border-radius: 0 6px 6px 0;
      }}
      .page.flipping {{
        transition: transform .6s cubic-bezier(.4,.1,.2,1);
      }}
      .page-inner {{
        position:absolute; top:0; left:0; width:100%; height:100%;
        box-sizing: border-box;
        background: #fdfbf5;
        overflow: hidden;
      }}
      .page-img {{
        width: 100%; height: 100%;
        object-fit: cover;
        display: block;
      }}
      /* 铺满模式 */
      .book-stage.fullscreen {{
        position: fixed; inset: 0; z-index: 9999;
        width: 100vw; height: 100vh;
        background: #ffffff;
        display:flex; align-items:center; justify-content:center;
      }}
      .book-stage.fullscreen .book {{ transform: scale(1.35); }}
      .book-stage.fullscreen::after {{
        content: "双击还原";
        position: absolute; top: 14px; right: 20px;
        color:#999; font-size: 13px;
      }}
    </style>

    <div class="reader-root">
      <div class="book-stage" id="bookStage" ondblclick="toggleFullscreen()">
        <div class="book" id="book">
          {cover_html}
          {pages_html}
        </div>
      </div>
    </div>

    <script>
      (function(){{
        var n = {n};
        var current = 0;   // 0 = 封面(合上)，1..n = 翻到第 current 页
        var full = false;
        var book = document.getElementById('book');
        var stage = document.getElementById('bookStage');
        var root = document.querySelector('.reader-root');

        function layout(){{
          var pages = book.querySelectorAll('.page');
          var closed = (current === 0);
          pages.forEach(function(pg, i){{
            var idx = i + 1;         // 页码 1..n
            if (idx <= current) {{
              // 已翻过：平铺在左侧
              pg.style.transform = 'rotateY(-180deg)';
              pg.style.zIndex = idx;
            }} else {{
              // 未翻：叠在右侧
              pg.style.transform = 'rotateY(0deg)';
              pg.style.zIndex = (n - idx);
            }}
          }});
          // 书本整体轻微倾斜，模拟立体摆放
          book.style.transform = closed
            ? 'translate(-50%,-50%) rotateY(-18deg)'
            : 'translate(-50%,-50%) rotateY(0deg)';
        }}

        function flip(delta){{
          var next = current + delta;
          if (next < 0) next = 0;
          if (next > n) next = n;
          if (next === current) return;
          // 翻页时给当前页加卷曲动画类
          var pages = book.querySelectorAll('.page');
          var idx = current + (delta > 0 ? 1 : 0);
          current = next;
          layout();
        }}

        function toggleFullscreen(){{
          full = !full;
          stage.classList.toggle('fullscreen', full);
        }}

        // 点击舞台右侧/左侧翻页（点击书本左右区域）
        stage.addEventListener('click', function(e){{
          var rect = stage.getBoundingClientRect();
          var x = e.clientX - rect.left;
          if (x > rect.width * 0.5) flip(1);
          else flip(-1);
        }});

        // 全局键盘监听：iframe 获得焦点即可响应方向键
        document.addEventListener('keydown', function(e){{
          if (e.key === 'ArrowRight') {{ flip(1); e.preventDefault(); }}
          else if (e.key === 'ArrowLeft') {{ flip(-1); e.preventDefault(); }}
          else if (e.key === 'Escape' && full) {{ toggleFullscreen(); }}
        }});

        // 让 iframe 自动获得焦点，方向键无需先点击
        root.setAttribute('tabindex', '0');
        root.focus();
        stage.addEventListener('mouseenter', function(){{ root.focus(); }});

        layout();
      }})();
    </script>
    """

    components.html(component, height=620)


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
_SUBJECT_NAMES = {s["name"] for s in SUBJECTS}


def _is_valid_subject(name):
    return name in _SUBJECT_NAMES


def _is_valid_book(book):
    return isinstance(book, dict) and "title" in book and "chapters" in book


# 状态自愈：session_state 可能因页面刷新/直接访问 URL 而残留不一致状态，
# 这里在进入任何非首页视图前做校验，异常时回退首页，避免 StopIteration 等崩溃。
if st.session_state.view == "subject":
    if not _is_valid_subject(st.session_state.subject):
        st.session_state.view = "home"
        st.session_state.subject = None
        st.session_state.book = None
elif st.session_state.view == "reader":
    if (not _is_valid_subject(st.session_state.subject)
            or not _is_valid_book(st.session_state.book)):
        st.session_state.view = "home"
        st.session_state.subject = None
        st.session_state.book = None

if st.session_state.view == "home":
    render_home()
elif st.session_state.view == "subject":
    render_subject()
else:
    render_reader()
