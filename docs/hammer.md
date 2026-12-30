# 用 L4D2 Authoring Tools 重编《西电 · 失联》四章战役

> 旧四章工程存档。当前仓库不包含下文所需的 VMF 和 `src/build.py`。七章版请用 [Python 构建流程](../README.md#本地构建)，无需运行旧版 Hammer 脚本。

[hammer_build.ps1](../tools/hammer_build.ps1) 依次编译四张 VMF，更新各章的导航文件副本，再打成一个合作战役 VPK。原测试包和源码保留。制作环境检测到了游戏，缺少官方编译工具，尚未用 Valve 工具实编。

**体育馆的外观会有差异。** 快速构建时由 [quickbsp.py](../src/quickbsp.py) 额外绘制体育馆的圆弧外墙。VMF 里的分段墙体仅近似表示碰撞轮廓。用官方工具重编时会显示这些分段。要在 Hammer 中重现圆弧，需要另外制作弧面细节并核对门洞与碰撞。

**0.5.0 编译注意事项**  快速构建将薄窗景、门牌、墙面字迹、钟面和贴顶灯处理为无碰撞可见面。VMF 保留了可编辑的原始实体几何，每章共约 8,900 个笔刷。用官方编译链时可能超过笔刷限制，需要先将一部分装饰转为模型或贴花，再检查材质对齐与碰撞。

| 章节 | 源文件 | 合作模式测试命令 |
| --- | --- | --- |
| 东门失联 | `mapsrc/xd_signal.vmf` | `map xd_signal coop` |
| 最后一场比赛 | `mapsrc/xd_signal2.vmf` | `map xd_signal2 coop` |
| 空频 | `mapsrc/xd_signal3.vmf` | `map xd_signal3 coop` |
| 北线末班车 | `mapsrc/xd_signal4.vmf` | `map xd_signal4 coop` |

## 先检查本机

1. 在 Windows 上通过 Steam 安装《Left 4 Dead 2》和工具库里的 **Left 4 Dead 2 Authoring Tools**。工具与附加包目录的用法可参照 [Steam 社区的制图指南](https://steamcommunity.com/sharedfiles/filedetails/?id=130029626)。
2. 检查上表四个源文件及 `build/addon/`。清理缓存后，旧工程需执行 `src/build.py` 重建工作目录。这个目录包含 `addoninfo.txt`、`missions/xd_signal.txt`、`materials/xdu/`、四章的 `scripts/vscripts/relay_*.nut` 和 `maps/` 下的四对同名 BSP、NAV。缺少这些文件时可先按项目说明运行原构建流程。原构建会重新生成 VMF，手工改图前请另存源码。整个 addon 目录会进入打包流程，备份文件放在外面。
3. 用 PowerShell 运行下列预检。脚本优先使用项目内的 `.venv\Scripts\python.exe`，也可使用系统 `python.exe`。单独重编脚本只用 Python 3.8 以上标准库。预检只检查路径，不运行编译器，也不创建文件。

```powershell
.\tools\hammer_build.ps1 -DryRun
```

脚本从 Steam 注册表和 `steamapps/libraryfolders.vdf` 读取游戏库。找不到游戏时，在 Steam 的“浏览本地文件”中找到含 `bin` 和 `left4dead2` 的那层目录，再指定路径。

```powershell
.\tools\hammer_build.ps1 -GameRoot 'D:\SteamLibrary\steamapps\common\Left 4 Dead 2' -DryRun
```

## 编译与打包

检查通过后去掉 `-DryRun`。自动识别成功时只需运行这一行。

```powershell
.\tools\hammer_build.ps1
```

脚本在 `build/hammer-随机编号/` 下复制 VMF 和附加包。该目录的 `mount/gameinfo.txt` 只供本次编译读取，先挂载附加包副本，再搜索原版游戏资源。没有向 Steam 目录复制材质、改动游戏配置或自动安装地图的步骤。用 Hammer 单独打开源图时，其编辑器的材质搜索设置独立于脚本。

| 步骤 | 产物与检查 |
| --- | --- |
| VBSP | 从 VMF 生成 BSP 和 PRT。若出现泄漏线文件 `.lin`，先在 Hammer 中加载它检查外壳 |
| VVIS | 用 PRT 计算可见性，检查 BSP 的可见性数据 |
| VRAD | 使用 `-both` 计算常规和 HDR 光照，检查 BSP 21 文件头、实体和光照数据范围 |
| Python | 把本章新 BSP 写入打包副本，校验同章 NAV 版本，更新配套大小字段 |
| VPK | 四章全部通过后，调用游戏 `bin/vpk.exe` 制作单文件包，再逐项核对文件清单、CRC 和内容 |

通过检查的文件写入 `dist/xd_signal_hammer.vpk`。同名文件已存在时，输出名会加时间戳。每次编译的独立目录里保留日志和中间文件，排错后可清理该次的目录。若官方编译器报告超出限额或材质丢失，请先检查对应章节的日志。例如第二章有 `xd_signal2.vbsp.log`、`xd_signal2.vvis.log` 和 `xd_signal2.vrad.log`，打包日志为 `vpk.log`。日志里若出现找不到游戏资源的错误，也应核实安装是否完整。

## 改动几何后重做导航

**只有可行走地面、障碍、门洞、出生区和事件位置都没变时，才适合直接复用原 NAV。** 脚本检查 NAV 16.14 的文件头，把偏移 12 处的 4 字节小端整数改为新 BSP 的字节长度。此步骤不改变导航面、连接、可见性或刷怪标记。它也无法自动判断 VMF 是否被改过。

修改路线后请对受影响的每一章重新生成或编辑导航。可在专用的可写测试环境使用本轮 `build/hammer-随机编号/` 里的新 BSP，按[导航联调说明](nav.md)检查、分析并保存匹配的 NAV。相邻两章共享安全屋，门或传送位置有变化时，两侧都需要检查。将实测的导航文件按地图原名另存。下例替换第二章和第四章的 NAV，第一章和第三章继续使用 `build/addon/maps/` 里的版本。

```powershell
.\tools\hammer_build.ps1 -NavFile 'D:\MapTests\xd_signal2.nav','D:\MapTests\xd_signal4.nav'
```

## 进游戏验收

只启用一个版本的《西电 · 失联》。将所选 VPK 放入游戏根目录的 `left4dead2\addons`，重启后在本地控制台运行 `map xd_signal coop`。单独测试某一章时可以使用表中对应的命令。从东门完整跑一遍才能检查三次换图。

1. 检查四名生还者出生、室内外光照、原版模型、体育馆轮廓和楼梯通行。
2. 检查每章三个战区的标记与进度。自 0.8.1 起，跳过当前路标应保持原进度，按序到达全部 18 处应立即开闸或开放电台，无须累计击杀或等待计时。另测任选三处配电后东门储备柜能否打开。
3. 等安全屋解锁后进屋并关上红门，检查换图、队伍位置、机器人跟随和导演系统刷怪。
4. 终章在北操场呼叫救援，等撤离信号响起后检查西北门的全队撤离和结算。

已在 PowerShell 5.1 和 7 中用独立的模拟工具和四张小型样本测试流程，覆盖带空格的路径、按章替换两份 NAV、各章分别更新偏移 12–15、原始 BSP 和 NAV 不变、同名包保留及 VPK 逐项验证。实际地图能否通过 Valve 的编译限制和合作模式联调仍待验证。
