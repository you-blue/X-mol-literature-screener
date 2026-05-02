X-Mol 文献初筛
======================

基于 X-Mol (x-mol.com) 的学术文献检索工具，自动搜索并提取论文详细信息
（标题、作者、期刊、IF、DOI、英文摘要、中文摘要），保存为 Markdown 文件。

这是一个桌面 GUI 工具，使用 Playwright 浏览器自动化驱动，支持多条件高级检索
（多组关键词、作者、单位、期刊、IF 范围、年份范围），自动进入每篇论文的详情页
提取完整元数据，并保存为结构化的 Markdown 文件。中文关键词自动翻译为英文后检索。
支持去重、分卷输出、双语界面，适合文献综述前的批量筛选工作。


目录
----
1. 环境依赖
2. 安装步骤
3. 使用方法
4. GUI 功能说明
5. 文件结构
6. 常见问题


1. 环境依赖
-----------

必要环境:
  - Windows 10/11 (仅支持 Windows)
  - Python 3.8 或更高版本（推荐 3.10+）
  - Microsoft Edge 浏览器 或 Google Chrome 浏览器

Python 依赖包:
  - playwright         浏览器自动化核心库
  - translators        可选 — 中文关键词自动翻译为英文 (YouDao 翻译引擎)

上述依赖安装命令见第 2 节。

内置依赖 (Python 标准库，无需安装):
  - tkinter            GUI 界面
  - threading          后台搜索线程
  - os, sys, shutil    文件路径和目录操作
  - json               设置和缓存读写
  - re                 正则表达式
  - datetime           时间戳
  - collections        OrderedDict 去重


2. 安装步骤
-----------

第一步: 安装 Python 包

    pip install playwright translators

第二步: 安装 Playwright 浏览器驱动

    python -m playwright install chromium

   说明: 虽然默认使用 MS Edge，但仍需安装 Chromium 驱动。
   如需指定 Edge，请在设置中选择或修改 settings.json 中的 browser_channel。

验证安装:

    python -c "from playwright.sync_api import sync_playwright; print('OK')"

如果无报错则安装成功。


3. 使用方法
-----------

直接运行:

    python main.py

或:

    pythonw main.py           (无终端窗口模式)

首次使用流程:
  1. 启动程序后，点击 [登录 X-Mol] 按钮
  2. 在弹出的浏览器窗口中手动登录 X-Mol（手机号/邮箱/微信）
  3. 登录成功后返回程序窗口，点击 [确认完成]
  4. 填写检索条件（关键词、作者、单位、期刊、IF、年份等）
  5. 点击 [开始检索]
  6. 程序自动搜索并提取每篇论文的详细信息
  7. 检索完成后自动生成 Markdown 文件，并自动打开保存目录


4. GUI 功能说明
---------------

[登录面板]
  登录 X-Mol        — 打开浏览器供用户手动登录
  清除登录状态      — 清除保存的登录 Cookie

[检索参数]
  检索范围          — "标题和摘要" 或 "仅标题"
  检索关键词        — 支持多组关键词（点击 + 添加），每组作为一个词组搜索
  作者              — 输入英文作者名，多个作者用逗号分隔
  作者单位          — 输入英文单位名称
  期刊名称          — 输入英文期刊名称
  IF范围            — 影响因子范围（如 10 到 20，0 表示不限制）
  等待时间          — 每篇论文详情页的最大加载等待时间（秒，默认 10）
  隐藏浏览器        — 勾选后后台运行浏览器，不显示界面窗口
  浏览器选择        — 可选 Microsoft Edge 或 Google Chrome
  出版时间          — 起始年份 - 结束年份
  不输入出版时间    — 勾选后不在搜索条件中填写年份
  最大结果数        — 0 表示无上限
  保存路径          — Markdown 文件的输出目录

[控制按钮]
  开始检索          — 启动搜索
  停止              — 停止搜索（等待当前论文提取完成后停止）
  导出选中          — 将树形列表中选中的条目导出为独立的 Markdown

[状态显示]
  实时显示当前搜索阶段（页码、卡片进度、详情提取状态、计时器）

[结果预览]
  以表格形式展示已找到的文献（标题、作者、年份、期刊、IF、DOI）
  双击条目可查看完整摘要


5. 文件结构
-----------

  X-mol literature find/
    main.py           GUI 主程序入口
    scraper.py        浏览器自动化搜索与论文详情提取
    config.py         配置管理与国际化 (中/英文)
    translator.py     中文关键词 → 英文翻译模块 (YouDao)
    writer.py         结果保存为 Markdown 文件
    .gitignore        Git 忽略规则
    README.txt        本文件

  用户数据 (不涉及个人信息，安全开源):
    C:\Users\Public\.xmol-screener\
      settings.json           用户设置持久化存储
      translation_cache.json  翻译缓存
      auth/                   浏览器登录态保存目录

  运行时临时文件:
    detail_pages_html/        详情页 HTML/TXT 缓存（搜索完成后自动删除）

  输出文件:

    关键词1_关键词2_关键词3_20250101_120000.md
    格式: Markdown，包含检索元信息、目录、每篇论文的完整信息（标题、作者、
          期刊、IF、DOI、摘要、中文摘要）
    每文件最多 50 篇论文，超出则自动分卷（_part01, _part02...）


6. 常见问题
-----------

Q: 搜索时浏览器一闪而过就退出了？
A: 检查是否已登录 X-Mol。未登录时搜索会被中断。

Q: 搜索结果显示为 0 篇？
A: 可能原因: (1) 未登录；(2) 关键词过于严格；(3) X-Mol 网站结构更新。
   建议: 先打开浏览器手动确认 X-Mol 上能否搜到结果。

Q: 论文详情页提取不到信息？
A: 尝试增大 "等待时间"（默认 10 秒）。如果网络较慢，可设为 15-20 秒。

Q: 提示 playwright 未安装？
A: 运行 pip install playwright 然后运行 python -m playwright install chromium

Q: 无法打开浏览器或找不到 Edge？
A: 确保已安装 Microsoft Edge。如需使用 Chrome，在 GUI 的浏览器选择中
   切换为 Chrome。然后运行 python -m playwright install chromium。

Q: 登录状态保存在哪里？
A: 所有用户数据保存在 C:\Users\Public\.xmol-screener\ 目录下，
   不涉及个人文件路径，可安全开源。

Q: 键盘快捷键？
A: 无专用快捷键。可使用 Tab 在控件间切换，Space 勾选/取消复选框。
