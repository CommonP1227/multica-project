---
name: multica-quality-review
description: >
  结构化质量验收工具。当项目负责人需要验收任务、检查 issue 完成情况、
  执行质量审查、或需要对交付物进行标准化评估时使用此 skill。
  适用场景：任务验收、质量检查、交付物审核、验收报告生成。
  触发词：验收、质量检查、review、quality check、验收报告、任务完成检查。
---

# multica-quality-review

结构化质量验收 Skill。从 issue 中提取验收标准，逐项检查交付物，生成标准化验收报告。

## 核心流程

```
获取 issue → 提取验收标准 → 分析交付物 → 逐项判定 → 生成报告 → 回写 comment
```

## 使用方式

当需要验收某个 issue 时，按以下步骤执行：

### Step 1: 获取 Issue 数据

```bash
multica issue get <issue_id> --output json
```

从返回的 JSON 中提取：
- `title` — issue 标题
- `description` — 用于提取验收标准
- `status` — 当前状态
- `identifier` — 如 WS-34

如需获取评论中的补充信息：
```bash
multica issue comment list <issue_id> --recent 20 --output json
```

### Step 2: 提取验收标准

从 issue description 中按**优先级**提取验收标准：

| 优先级 | 来源 | 识别方式 |
|--------|------|----------|
| 1 | Description 中的 checkbox `- [ ]` | 定位 "验收标准" / "Acceptance Criteria" section |
| 2 | Description 正文中的条件句 | "确保 X"、"需要包含 Y" |
| 3 | Comments 中 @项目负责人 补充 | 扫描评论中的 `- [ ]` |
| 4 | Comments 中其他 agent 补充 | 扫描评论中的 `- [ ]` |
| 5 | 调用方传入的 custom_checks | 直接使用 |

**解析规则**：
1. 定位 "验收标准" 或 "Acceptance Criteria" 标题
2. 提取该 section 下所有 `- [ ]` 或 `- [x]` 格式的条目
3. `- [ ]` 标记为待检查，`- [x]` 标记为声称已完成（仍需验证）
4. 保留原始文本作为检查项描述

**边界处理**：
- 没有验收标准 section → 标记为 "验收标准缺失"，verdict = CONDITIONAL
- 验收标准为空 → 标记为 "验收标准为空"，verdict = CONDITIONAL

### Step 3: 分析交付物

从以下来源收集交付物信息：

1. **issue comments** — agent 的完成报告、PR 链接、文件路径
2. **附件** — `multica attachment list <issue_id>`
3. **关联 PR** — 评论中提到的 PR URL
4. **代码仓库** — 如有 repo checkout，检查实际文件

### Step 4: 逐项判定

对每个验收标准，执行以下判定逻辑：

#### 可自动验证的检查项

| 模式 | 验证方法 | 示例 |
|------|----------|------|
| "至少 N 个" | 计数验证 | "至少 3 个测试用例" → 计数 |
| "包含 X" | 文本搜索 | "包含错误处理" → 搜索关键词 |
| "完成" + 有明确交付物 | 交付物匹配 | "文档已更新" → 检查文档文件 |
| "格式为 X" | 格式检查 | "JSON 格式" → 验证 JSON |

#### 需人工审核的检查项

- 设计合理性、用户体验、性能优化、安全性、代码质量
- 标记为 CONDITIONAL，提供具体审核建议

#### 判定状态

- `PASS` — 已完成且有证据
- `FAIL` — 未完成或不满足
- `CONDITIONAL` — 需人工确认
- `NOT_APPLICABLE` — 不适用
- `STANDARD_MISSING` — 验收标准未定义

### Step 5: 生成验收报告

使用以下模板生成 Markdown 报告：

```markdown
## 🔍 质量验收报告

**Issue**: [title] ([identifier])
**验收时间**: [timestamp]
**验收模式**: [strict_mode ? "严格模式" : "宽松模式"]

### 整体判定: [emoji] [verdict]

### 检查项明细

| # | 检查项 | 状态 | 判定依据 |
|---|--------|------|----------|
| 1 | [item] | [emoji] [status] | [evidence] |

### 统计

- ✅ 通过: [passed] 项
- ❌ 失败: [failed] 项
- ⚠️ 条件通过: [conditional] 项

### 待办事项

[action_required]

---

*此报告由 multica-quality-review 自动生成*
```

#### 判定规则

| 条件 | verdict |
|------|---------|
| 所有检查项 PASS 或 NOT_APPLICABLE | `PASS` |
| 存在 FAIL + strict_mode=true | `FAIL` |
| 存在 CONDITIONAL + strict_mode=true | `FAIL` |
| 存在 STANDARD_MISSING + strict_mode=true | `FAIL` |
| 存在 FAIL + strict_mode=false | `CONDITIONAL` |
| 存在 CONDITIONAL + strict_mode=false | `CONDITIONAL` |

> **严格模式语义**：`strict_mode=true`（默认）时，任何非 PASS 状态均视为不合格。

#### Emoji 映射

- PASS → ✅
- FAIL → ❌
- CONDITIONAL → ⚠️
- NOT_APPLICABLE → ➖
- STANDARD_MISSING → ❓

### Step 6: 回写 Issue

将报告写入文件并发布为 comment：

```bash
# 写入报告文件
# (在当前工作目录创建 review-report.md)

# 发布评论
multica issue comment add <issue_id> --content-file ./review-report.md

# 清理
rm ./review-report.md
```

## 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| issue_id | string | 是 | - | 待验收的 issue ID |
| strict_mode | boolean | 否 | true | 严格模式：任一非 PASS 即打回 |
| custom_checks | string[] | 否 | [] | 额外检查项 |
| check_comments | boolean | 否 | false | 是否从评论提取标准 |

## 注意事项

1. **验收标准必须在 issue 中明确列出**，否则标记为"标准缺失"
2. **无法自动验证代码功能** — 需要运行测试或人工确认的标记为 CONDITIONAL
3. **严格模式默认开启** — 宽松模式需显式设置 `strict_mode: false`
4. **报告必须回写到 issue** — 终端输出不会送达用户

## 示例

### 验收一个有完整验收标准的 issue

用户：验收一下 WS-34

执行：
1. `multica issue get <id> --output json`
2. 从 description 提取 `- [ ]` 列表
3. 检查 comments 中的交付物
4. 逐项判定
5. 生成报告并回写

### 验收一个没有验收标准的 issue

用户：验收一下 WS-99

执行：
1. `multica issue get <id> --output json`
2. description 中无验收标准 section
3. verdict = CONDITIONAL
4. 报告中说明"验收标准缺失"
5. 建议补充验收标准后重新验收
