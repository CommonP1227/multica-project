# CS2 Demo 文件完整指南

## 目录

1. [什么是 CS2 Demo](#什么是-cs2-demo)
2. [Demo 文件格式](#demo-文件格式)
3. [获取 Demo 的方法](#获取-demo-的方法)
4. [Demo 存储位置](#demo-存储位置)
5. [推荐的测试 Demo](#推荐的测试-demo)
6. [常见问题](#常见问题)

---

## 什么是 CS2 Demo

CS2 Demo 文件（`.dem`）是 Counter-Strike 2 的比赛录像文件。它记录了完整的比赛数据，包括：

- 玩家移动轨迹
- 射击与命中数据
- 经济系统数据
- 道具使用记录
- 比赛事件（击杀、死亡、助攻等）

Demo 文件可以用于：
- 回放比赛
- 分析玩家表现
- 研究战术策略
- 数据统计与可视化

---

## Demo 文件格式

CS2 Demo 文件使用 Valve 的专有格式：

| 属性 | 说明 |
|------|------|
| 扩展名 | `.dem` |
| 编码 | 二进制格式 |
| 压缩 | 可选 gzip 压缩 |
| 典型大小 | 50MB - 200MB |

---

## 获取 Demo 的方法

### 方法一：游戏内下载（推荐）

这是获取 Demo 最简单的方式：

1. 打开 CS2 游戏
2. 进入主菜单
3. 点击 **观看** (Watch)
4. 选择 **比赛记录** (Match History)
5. 找到你想分析的比赛
6. 点击 **下载 Demo** (Download Demo)
7. 等待下载完成

**优点**：
- 官方渠道，安全可靠
- 自动保存到正确位置
- 无需额外工具

### 方法二：第三方平台

#### FACEIT

1. 访问 [FACEIT 官网](https://www.faceit.com/)
2. 登录你的账号
3. 进入个人资料 → 比赛记录
4. 找到目标比赛
5. 点击下载 Demo 按钮

**特点**：
- 适合竞技玩家
- 提供详细的比赛数据
- Demo 质量高

#### ESEA

1. 访问 [ESEA 官网](https://play.esea.net/)
2. 登录账号
3. 进入 Match History
4. 下载对应的 Demo

**特点**：
- 北美地区主流平台
- 反作弊严格
- 比赛质量高

#### HLTV（职业比赛）

1. 访问 [HLTV 官网](https://www.hltv.org/)
2. 进入比赛页面
3. 在 "Downloads" 部分找到 Demo 链接
4. 下载比赛 Demo

**特点**：
- 职业比赛录像
- 适合研究高水平战术
- 文件较大

### 方法三：手动复制

如果你在其他地方有 Demo 文件，可以直接复制到项目目录。

---

## Demo 存储位置

### Windows

```
C:\Program Files (x86)\Steam\steamapps\common\Counter-Strike Global Offensive\game\csgo\replays\
```

或自定义 Steam 安装路径：
```
[Steam安装目录]\steamapps\common\Counter-Strike Global Offensive\game\csgo\replays\
```

### Linux

```
~/.steam/steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/replays/
```

### macOS

```
~/Library/Application Support/Steam/steamapps/common/Counter-Strike Global Offensive/game/csgo/replays/
```

### 快速定位

在 Steam 中：
1. 右键点击 CS2
2. 选择 **管理** → **浏览本地文件**
3. 进入 `game/csgo/replays/` 文件夹

---

## 推荐的测试 Demo

### 新手入门

**推荐类型**：竞技模式 5v5 比赛

**获取方式**：
- 游戏内下载最近的竞技比赛
- 选择 16-0 或 16-1 等有明确结果的比赛

**为什么推荐**：
- 比赛完整，数据丰富
- 玩家水平适中，易于分析
- 文件大小适中

### 进阶测试

**推荐类型**：FACEIT / ESEA 平台比赛

**获取方式**：
- 从对应平台下载
- 选择 Level 7-10 的比赛

**为什么推荐**：
- 玩家水平较高
- 战术执行更规范
- 数据更有参考价值

### 高级测试

**推荐类型**：HLTV 职业比赛

**获取方式**：
- 从 HLTV 下载 Major 或大型赛事 Demo
- 推荐 IEM Katowice、ESL Pro League 等

**为什么推荐**：
- 最高水平比赛
- 战术体系完整
- 适合深度分析

### 特定场景测试

| 测试目的 | 推荐 Demo 类型 |
|----------|---------------|
| 基础功能测试 | 休闲模式 10v10 |
| 性能测试 | 大型比赛（50+ 回合） |
| 战术分析 | 职业比赛 |
| 玩家评估 | FACEIT 高级别比赛 |

---

## 常见问题

### Q: Demo 文件打不开？

**可能原因**：
- 文件损坏（下载不完整）
- 游戏版本不匹配
- 文件格式错误

**解决方法**：
- 重新下载 Demo
- 确保游戏已更新到最新版本
- 检查文件扩展名是否为 `.dem`

### Q: Demo 文件太大怎么办？

**解决方法**：
- 使用压缩工具（如 7-Zip）压缩
- 分析时选择特定回合而非整场比赛
- 清理不需要的旧 Demo 文件

### Q: 如何批量下载 Demo？

**方法**：
- 使用 Steam 的批量下载功能
- 使用第三方工具（如 HLTV Demo Manager）
- 编写脚本自动化下载

### Q: Demo 分析结果不准确？

**可能原因**：
- Demo 文件不完整
- 游戏版本过旧
- 使用了修改过的 Demo

**解决方法**：
- 使用完整比赛的 Demo
- 确保 Demo 版本与当前游戏版本匹配
- 从官方渠道获取 Demo

### Q: 如何分享 Demo 文件？

**方法**：
- 直接复制 `.dem` 文件
- 使用云存储（Google Drive、OneDrive）
- 通过 Steam 云同步

---

## 附录：Demo 文件结构

一个标准的 CS2 Demo 文件包含：

1. **Header** - 文件头信息
2. **Messages** - 游戏事件序列
3. **Packets** - 网络数据包
4. **Frames** - 每一帧的游戏状态

---

## 技术支持

如有问题，请在 GitHub 提交 Issue：
https://github.com/CommonP1227/multica-project/issues
