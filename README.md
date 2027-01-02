# 七星 · Seven Stars

一款用 **Python + PyQt5** 写的单机策略对战游戏。你需要判断双方的气、招式类型、防御与攻击的克制关系，在主线关卡、试炼与神龙转盘中收集招式、碎片和技能，逐步解锁更强的招式。

## 网页版

仓库同时提供 **TypeScript** 网页重制版，手机和电脑浏览器都可以直接游玩：

- 在线游玩：<https://zhaoyihan123456.github.io/Seven_Stars_gui/>
- 源码目录：[web/](web/)
- 部署方式：推送到 `main` 后由 GitHub Actions 自动发布到 GitHub Pages
- 网页版说明与改动记录：[web/README.md](web/README.md)

网页版保留主线 20 关、战斗结算、AI 策略、剧情、图鉴、商店、技能、出战合成、试炼和神龙转盘；移除了依赖 `gymnasium + pygame` 的冰湖迷宫与月球降落，魔火残魂2改由新试炼「冰原试炼」获得。存档保存在浏览器本地，标题页支持导入、导出桌面版 v2 存档。

## 游戏内容

- 数据驱动的关卡与战斗试炼（`src/seven_stars/level_config/`）
- 招式图鉴、技能图鉴、敌方能力图鉴
- 商店：购买/出售招式碎片、刷新商店、神龙转盘
- 技能学习与升级
- 招式碎片合成与出战招式装配
- v2 存档，兼容旧版 v1 存档
- PyQt5 图形界面：每个模块有独立主题配色，战斗时分为「战斗实况」和「其他信息」两块
- 战斗面板提供「查看印记」按钮，可弹窗查看双方印记数量与剁层数
- 新手教程使用标准战斗流程和 `policy0`

## n 人环境

桌面版提供 n 人共享对战规则核心 `NPlayerEnv`（[NPlayerEnv.py](src/seven_stars/NPlayerEnv.py)），并已接入 `python main.py --test` 调试模式的「多人对战」入口。规则核心包含：

- 每回合所有存活玩家同时出招，按双人规则两两判定，生成该回合独立的有向图；
- 按弱连通分量统计有入边玩家，所有分量均满足击杀条件才正常淘汰，否则僵局重开本小局；
- 没有边的回合继续并保留状态；防御者的吸气/强袭集中延后扣除；
- 自爆永久淘汰、剩余一人直接胜出、全员自爆重开本小局等分支。

环境只处理招式、气、印记和图结算；玩家技能、关卡能力不在这一核心模块内。模块 docstring 中有直接调用的示例。

调试模式下的多人对战由 1 个玩家和 n-1 个 AI 参与，玩家在进入时输入 n。该模式中所有参与者都只使用基础招式；玩家被淘汰时立即宣布失败，点击返回后退出多人对战模式。这条失败规则只在模式入口中实现，不写入 `NPlayerEnv`。

AI 策略见 [NPlayerPolicy.py](src/seven_stars/NPlayerPolicy.py)：它通过真实环境模拟候选招式、枚举/抽样对手的可支付招式、处理图结算与自爆，默认支持全部正常招式；调试模式会显式限制为基础招式。

## 运行

环境：Windows + Python 3.11。

```powershell
conda create -n seven_star python=3.11
conda activate seven_star
pip install -r requirements.txt
python main.py
```

推荐在 VS Code 里运行根目录的 `main.py`。`src/seven_stars/main.py` 也做了兼容，可以直接右键运行，它会自动把 `src/` 加入模块搜索路径。

也可以安装成包后从任意目录启动：

```powershell
pip install -e .
seven-stars
# 或
python -m seven_stars
```

调试入口：

```powershell
python main.py --test
```

## 存档

存档放在项目根目录的 `save_data.json`，关闭窗口时会自动保存。存档已加入 `.gitignore`，不会上传到仓库。

## 测试

```powershell
python tests/test_ui.py
python tests/test_skills.py
python tests/test_abilities.py
python tests/test_codex.py
python tests/test_save.py
python tests/test_shop.py
python tests/test_outing.py
python tests/test_bandit.py
python tests/test_policy.py
python tests/test_nplayer.py
python tests/test_nplayer_ai.py
python tests/test_multiplayer.py
python tools/level_snapshot.py
```

## 文档

- [玩家与存档](docs/玩家与存档.md)
- [招式](docs/招式.md)
- [技能](docs/技能.md)
- [敌方能力](docs/敌方能力.md)
- [招式数据结构](docs/招式数据结构.md)
- [AI 策略](docs/AI策略.md)
- [结构评审](docs/结构评审.md)

## 目录结构

```text
main.py                 根入口（把 src 加入路径后启动游戏）
main.spec               PyInstaller 打包配置
pyproject.toml          包信息与 seven-stars 命令入口
requirements.txt        运行依赖
src/seven_stars/        游戏源码包
  main.py               游戏主流程与入口
  ui.py                 PyQt5 界面桥、主题与战斗双栏
  Env.py                战斗结算环境
  NPlayerEnv.py         n 人共享对战规则环境
  NPlayerPolicy.py      n 人 AI 策略
  Multiplayer.py        调试模式的多人对战入口
  basic_information.py  招式数据与基础策略
  policy.py             AI 策略
  level_config/         主线关卡、试炼与关卡数据结构
  player/               玩家状态、兼容门面、存档
  codex.py              图鉴文本
  Shop.py               商店
  Outing_combat.py      出战招式与合成
  Skill.py              技能学习/升级
  game/                 试炼战斗、小游戏与神龙转盘
notebooks/              分析/试验用 notebook
tools/                  关卡快照等开发工具
tests/                  回归脚本
docs/                   开发文档
```

源码包内使用绝对包导入（如 `from seven_stars import ui`），`main.py` 和测试脚本会自动把 `src/` 加入 `sys.path`。
