# 西电 · 失联 · Xidian Blackout

《求生之路 2》自定义合作战役，支持 1–4 人。从西安电子科技大学长安校区东门入校，穿过教学区和宿舍区，在北操场撤离。

## 七章路线

原有 15 段校园路线合成 **7 张地图**。全程只在 6 间安全屋换章。沿途另有 15 间营救室，用来救回阵亡队友，开门不会读图。

| 章 | 原路线 | 任务与去向 | 控制台地图名 |
| --- | --- | --- | --- |
| 1 | 1–2 | 东门入校，在行政楼送电，穿过体育馆到泳馆地下排水 | `xd_signal1` |
| 2 | 3–4 | 经过网安大楼和会议中心，在家属区街角关闭联防警报 | `xd_signal4` |
| 3 | 5–6 | 打断丁香北门挂锁，经餐厅、南操场和大学生活动中心过桥 | `xd_signal5` |
| 4 | 7–9 | 穿过教学楼和图书馆，在礼仪广场取稿，去 E 楼送电，再交稿 | `xd_signal9` |
| 5 | 10–12 | 从信远楼到校医院，取药箱交给北门接应点，经竹园撤出 | `xd_signal11` |
| 6 | 13–14 | 老综北二楼取快递，过新综到海棠 18 号楼，在 707 左室带走肥嘟嘟 | `xd_signal14` |
| 7 | 15 | 北操场呼叫救援，给发电机加油，去西北门军车旁集合 | `xd_signal15` |

- 从第一章起，按住 **Shift + R** 展开折图，松开收起。上北下南，蓝箭头表示当前朝向。贴墙和移动时可以看图，开火自动收图。开场和指路时会显示快捷键。改过键位的玩家请同时按住「行走」和「装填」。
- 第四章拿起论文才开始两分半倒计时。交稿后全队越过南线，继续前往安全屋。
- 普通楼梯口有带封闭标志的铁网。707 任务的取件和送件路线、必要的室外连廊、泳馆泵房和取油平台保留通行。七楼下行时，如果轿厢还在一楼，先按门外的呼梯键。
- 普通难度下，电台确认后先来 28、32 名感染者，再来一只坦克。第二轮依次来 28、32、34 名感染者，再来两只坦克。此后每三波交替出现单坦克和双坦克。中途投票切换难度，下一波会按新难度调整人数。波间可抢时间加油，满 13 桶即可去集合。详见[终章波次与复测](docs/交互检查.md#波次与加油节奏)。
- 重开终章时清理上一轮的任务油桶，重新使用电台开局。全队在军车旁集合后，舱门救援员招手接应，直升机拉升撤离。撤离动画结束后进入战役统计。

仓库中的 Python 工具从校园测绘数据生成关卡几何、BSP、NAV、材质和 VScript，打包 VPK 并生成离线预览和路线图。

## 仓库结构

```
src/        Python 生成器（src/xdu/ 为按楼栋与系统拆分的模块）、VScript (.nut)、素材
tools/      核验脚本 (check_*.py) 与网页生成 / 查看工具
docs/       工程说明、调研与各章设计文档、工具用到的数据
build/      engine-names.zip —— 构建必需的名字表（其余构建产物不入库）
```

模块分工、建模接口与代码地图见 [docs/工程说明.md](docs/工程说明.md) 与 [src/xdu/INTERFACE.md](src/xdu/INTERFACE.md)。

## 快速开始

环境：Windows 10/11，Python 3.10。

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 src\rebuild.py              # 全量重建 → build/release120/
.\.venv\Scripts\python.exe -X utf8 tools\check_campaign.py     # 离线回归核验
```

- 构建完成后，`build\release120\` 中可找到整包 `xd_signal.vpk`、预览页 `preview.html` 和记录文件校验值的 `verification.json`。
- 本地试玩前请先停用旧版两个工坊包，避免同名地图覆盖。把 `xd_signal.vpk` 复制到 `Left 4 Dead 2\left4dead2\addons\`，游戏内“附加内容”启用，控制台 `map xd_signal1 coop`
- 运行时加上 `-X utf8`。重建脚本需要启用断言，请勿使用 `-O`。网页生成与核验需要本机 Edge。
- 网页巡览、地理核验等更多命令见 [docs/工程说明.md](docs/工程说明.md)

## 版本

当前版本为 **0.12.0**（`src/xdu/missions.py` 的 `VERSION`）

- 工坊分包 [Part 1](https://steamcommunity.com/sharedfiles/filedetails/?id=3862962805) 和 [Part 2](https://steamcommunity.com/sharedfiles/filedetails/?id=3862964215) 需同时启用。发布者可参照[更新工坊分包](docs/工程说明.md#更新工坊分包)替换原条目。使用本地整包试玩时，请停用两个工坊包。
- 每次构建的校验信息见 `build/release120/verification.json`（含 VPK sha256）

## 说明

- 构建与核验不会写入游戏目录
- 含私人照片的彩蛋素材仅按提供者的本机用途处理，公开分发前需另行核对授权
- `src/fonts/` 的 Long Cang、Ma Shan Zheng 使用 SIL OFL（见各自 `OFL.txt`）
- `src/survey.json` 的校园底图数据来自 © OpenStreetMap contributors（ODbL）
