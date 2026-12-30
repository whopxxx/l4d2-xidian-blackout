# 西电 · 失联 | Xidian Blackout

《西电失联》是以西安电子科技大学长安校区为原型的《求生之路 2》自制合作战役。

**0.12.0 · 7 章 · 1–4 人**　[创意工坊 Part 1](https://steamcommunity.com/sharedfiles/filedetails/?id=3862962805) · [创意工坊 Part 2](https://steamcommunity.com/sharedfiles/filedetails/?id=3862964215)

## 安装与联机

同时订阅并启用两个分包，在合作战役中选择「西电失联」。联机前请确认所有人都已更新到同一版本。使用本地整包时，请停用工坊分包。

游戏里按住 **Shift + R** 可以边走边看校园地图。

## 七章路线

东门的灯还亮着，校园广播里只剩断断续续的点名声。你和队友要从东门一路打到北操场，等最后一班救援。

[![七章路线总览，依次经过东门场馆区、网安大楼与家属区、丁香与南操场、教学区与礼仪广场、信远与竹园、综合楼与海棠、北操场](docs/campaign-route.png)](docs/campaign-route.png)

*点击查看大图。路线取自 0.12.0 战役，按游戏场景绘制。*

## 本地构建

仓库包含地图生成器、关卡脚本和打包工具。欢迎大家参考源码，把自己记忆里的西电也做进地图里。

在 Windows 上安装 Python 3.10，打开仓库根目录的 PowerShell，运行以下命令。

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 src\rebuild.py
```

生成的整包位于 `build/release120/xd_signal.vpk`。把它复制到游戏的 `left4dead2/addons/` 目录，启用后即可试玩。

[工程说明](docs/工程说明.md) · [建模接口](src/xdu/INTERFACE.md) · [关卡与测试记录](docs/交互检查.md)

## 问题反馈

遇到闪退、卡关或穿模，欢迎在 [Issues](https://github.com/whopxxx/l4d2-xidian-blackout/issues) 留言。请写明版本、章号和出问题的位置。

## 素材和数据来源

校园底图来自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)（ODbL 1.0）。字体 [Long Cang](src/fonts/LongCang/OFL.txt) 和 [Ma Shan Zheng](src/fonts/MaShanZheng/OFL.txt) 采用 SIL OFL 1.1。
