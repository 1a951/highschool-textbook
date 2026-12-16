"""高中电子课本立体书阅读器 —— Streamlit 草案。

视图层级：
  1. 首页：9 个科目竖排 9 列，每科一个纯色进入键，彩虹色铺开。
  2. 年级选择页：进入某科后，按年级从上到下横排彩色色块。
  3. 立体书阅读器：纯白背景 + 阴影的立体书，方向键翻页，双击铺满。
"""

import streamlit as st
from streamlit.components.v1 import html as components_html

from data.books import SUBJECTS, GRADES, BOOKS

st.set_page_config(page_title="高中电子课本", layout="wide")

# ---------------------------------------------------------------------------
# 全局 CSS
# ---------------------------------------------------------------------------
GLOBAL_CSS = """
<style>
  html, body, .stApp {
    background: #ffffff;
  }
  .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px; }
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
    st.markdown("<h1 style='text-align:center;margin-bottom:0.2rem;'>📚 高中电子课本</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#888;margin-bottom:2rem;'>选择科目开始阅读</p>", unsafe_allow_html=True)

    cols = st.columns(len(SUBJECTS))
    for col, subj in zip(cols, SUBJECTS):
        with col:
            color = subj["color"]
            st.markdown(
                f"""
                <div style="
                    background:{color};
                    height: 78vh;
                    border-radius: 14px;
                    display:flex;
                    flex-direction:column;
                    align-items:center;
                    justify-content:center;
                    cursor:pointer;
                    box-shadow: 0 6px 18px rgba(0,0,0,0.18);
                    transition: transform .15s ease, box-shadow .15s ease;
                " onmouseover="this.style.transform='translateY(-6px)'"
                   onmouseout="this.style.transform='translateY(0)'">
                    <span style="color:#fff;font-size:2.1rem;font-weight:700;writing-mode:vertical-rl;">{subj['name']}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            # 用真实按钮承接点击（隐藏样式，仅作事件载体）
            st.button(subj["name"], key=f"subj_{subj['name']}",
                      on_click=go_subject, args=(subj["name"],),
                      use_container_width=True)


# ---------------------------------------------------------------------------
# 视图 2：年级选择页
# ---------------------------------------------------------------------------
def render_subject():
    subject = st.session_state.subject
    subj_meta = next(s for s in SUBJECTS if s["name"] == subject)
    color = subj_meta["color"]

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:14px;margin-bottom:1.5rem;">
            <span style="background:{color};color:#fff;padding:6px 16px;border-radius:20px;font-weight:700;">{subject}</span>
            <span style="font-size:1.2rem;color:#333;">选择年级</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    books_by_grade = BOOKS[subject]
    for idx, grade in enumerate(GRADES):
        grade_books = books_by_grade[grade]
        # 年级色条：横跨约 1/3 页面长度，高度约 1~2 个字
        st.markdown(
            f"""
            <div style="
                width: 33.3%;
                height: 34px;
                background: {color};
                border-radius: 6px;
                display:flex;
                align-items:center;
                justify-content:center;
                color:#fff;
                font-weight:700;
                letter-spacing:2px;
                margin: 1.2rem 0 0.6rem 0;
                opacity:{0.95 - idx * 0.18};
            ">{grade}</div>
            """,
            unsafe_allow_html=True,
        )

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
    subj_meta = next(s for s in SUBJECTS if s["name"] == subject)
    color = subj_meta["color"]

    n_pages = book["pages"]
    title = book["title"]

    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.5rem;">
            <span style="font-size:1.05rem;color:#333;">
                <b style="color:{color};">{subject}</b> · {title}
            </span>
            <span style="color:#aaa;font-size:0.9rem;">← → 翻页 &nbsp;|&nbsp; 双击书本铺满 / 还原</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 生成占位内页文本
    pages = []
    for i in range(n_pages):
        pages.append(f"第 {i + 1} 页\n\n{title}\n\n这里是占位内容，可替换为真实课本页面。")

    render_book_widget(color=color, title=title, pages=pages)

    # 底部控制
    st.button("← 返回科目", on_click=go_subject, args=(subject,))


def render_book_widget(color, title, pages):
    """渲染立体书 HTML 组件。用 CSS 3D 表现书本厚度与阴影，JS 处理翻页/铺满。"""
    n = len(pages)

    # 封面文案
    cover_html = f"""
    <div class="book-cover">
      <div class="book-spine"></div>
      <div class="cover-title">{title}</div>
    </div>
    """

    # 内页
    pages_html = ""
    for p in pages:
        safe = p.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        pages_html += f'<div class="page"><div class="page-inner">{safe}</div></div>\n'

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
        display:flex; align-items:center; justify-content:center;
        color:#fff;
      }}
      .cover-title {{ font-size: 2.2rem; font-weight:800; padding: 20px; text-align:center; }}
      .book-spine {{
        position:absolute; left:0; top:0; width:26px; height:100%;
        background: linear-gradient(90deg, rgba(0,0,0,0.25), rgba(0,0,0,0));
      }}
      .page {{
        position: absolute; top:0; left:0; width:100%; height:100%;
        background:#fff; border-radius:6px;
        border:1px solid #eee;
        transform-origin: left center;
        transition: transform .55s cubic-bezier(.4,.1,.2,1);
        box-shadow: 0 0 0 transparent;
      }}
      .page-inner {{
        position:absolute; top:0; left:0; width:100%; height:100%;
        padding: 26px 30px; box-sizing: border-box;
        font-size: 15px; line-height:1.9; color:#333;
        white-space: pre-line;
        background: #fffdf8;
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
          current = next;
          layout();
        }}

        function toggleFullscreen(){{
          full = !full;
          stage.classList.toggle('fullscreen', full);
        }}

        document.addEventListener('keydown', function(e){{
          if (e.key === 'ArrowRight') {{ flip(1); e.preventDefault(); }}
          else if (e.key === 'ArrowLeft') {{ flip(-1); e.preventDefault(); }}
        }});

        layout();
      }})();
    </script>
    """

    components_html(component, height=620)


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
if st.session_state.view == "home":
    render_home()
elif st.session_state.view == "subject":
    render_subject()
else:
    render_reader()
