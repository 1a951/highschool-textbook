# 高中电子课本立体书阅读器

一个基于 Streamlit 的高中电子课本查询与立体书阅读应用。

## 功能

- 首页：9 个科目（语文 / 数学 / 英语 / 物理 / 化学 / 生物 / 政治 / 历史 / 地理）竖排成 9 列，每科一个纯色进入键，彩虹色铺开。
- 第二级：进入某科后，课本按年级（高一 / 高二 / 高三）从上到下用彩色色块横排展示。
- 立体书阅读器：书本在纯白背景上带阴影展示，方向键翻页，双击书本让书页铺满页面。

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 部署到 Streamlit Community Cloud

1. 把本项目推送到一个 GitHub 公开仓库。
2. 打开 <https://share.streamlit.io/>，用 GitHub 账号登录。
3. 点击「New app」，选择仓库、分支和入口文件 `app.py`。
4. 点击「Deploy」，等待构建完成后即可获得域名（形如 `https://<你的用户名>-<应用名>.streamlit.app`）。

## 目录结构

- `app.py` —— 应用入口
- `data/` —— 课本占位数据（当前为示例，可替换为真实课本图片/PDF）
- `assets/` —— 封面等静态资源
