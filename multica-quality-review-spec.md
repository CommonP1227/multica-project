# multica-quality-review Skill 详细规范

## 1. 概述

### 1.1 简介
`multica-quality-review` 是一个结构化质量验收 Skill，用于在项目负责人验收任务时自动从 issue 中提取验收标准，生成标准化 checklist，逐项判定完成情况，并输出结构化验收报告。

### 1.2 设计目标
- **标准化**：统一验收流程和报告格式
- **自动化**：自动提取验收标准、自动检查可验证项
- **可追溯**：每项判定都有明确的证据或状态说明
- **灵活性**：支持自定义检查项和严格/宽松模式

---

## 2. 输入规范

### 2.1 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `issue_id` | string | 是 | - | 待验收的 issue ID（UUID 格式） |
| `strict_mode` | boolean | 否 | `true` | 严格模式：任一 FAIL 即整体判定为 FAIL |
| `custom_checks` | string[] | 否 | `[]` | 额外的自定义检查项列表 |
| `check_comments` | boolean | 否 | `false` | 是否从评论中提取验收标准（默认只从 description 提取） |
| `include_evidence` | boolean | 否 | `true` | 是否在报告中包含证据说明 |

### 2.2 输入示例

```json
{
  "issue_id": "06bb6338-45f7-40f1-a35c-3bd9a5001c6e",
  "strict_mode": true,
  "custom_checks": ["代码已通过 lint 检查", "文档已更新"],
  "check_comments": true,
  "include_evidence": true
}
```

---

## 3. 输出规范

### 3.1 输出结构

```typescript
interface QualityReviewResult {
  verdict: "PASS" | "FAIL" | "CONDITIONAL";
  checklist: ChecklistItem[];
  summary: string;
  action_required: string[];
  metadata: ReviewMetadata;
}

interface ChecklistItem {
  item: string;                    // 检查项描述
  status: "PASS" | "FAIL" | "CONDITIONAL" | "NOT_APPLICABLE" | "STANDARD_MISSING";
  evidence: string;                // 判定依据或说明
  auto_verifiable: boolean;        // 是否可自动化验证
  verification_method: string;     // 验证方式说明
}

interface ReviewMetadata {
  issue_id: string;
  issue_title: string;
  review_timestamp: string;        // ISO 8601 格式
  total_checks: number;
  passed: number;
  failed: number;
  conditional: number;
  not_applicable: number;
  standard_missing: number;
}
```

### 3.2 输出示例

```json
{
  "verdict": "CONDITIONAL",
  "checklist": [
    {
      "item": "Skill 详细规范文档完成（含输入输出、核心逻辑、边界处理）",
      "status": "PASS",
      "evidence": "规范文档已包含完整的输入输出定义、核心逻辑流程、边界处理说明",
      "auto_verifiable": false,
      "verification_method": "人工审核文档完整性"
    },
    {
      "item": "测试用例设计完成（至少 3 个场景）",
      "status": "CONDITIONAL",
      "evidence": "已设计 3 个场景，但异常场景覆盖不足",
      "auto_verifiable": true,
      "verification_method": "检查测试用例数量 >= 3"
    },
    {
      "item": "功能测试通过",
      "status": "STANDARD_MISSING",
      "evidence": "issue 中未定义具体的测试通过标准",
      "auto_verifiable": false,
      "verification_method": "需要明确测试标准"
    }
  ],
  "summary": "验收结果：CONDITIONAL。5 项检查中 3 项通过，1 项条件通过，1 项标准缺失。需补充异常场景测试用例后可通过。",
  "action_required": [
    "补充异常场景测试用例（至少增加网络错误、权限不足场景）",
    "明确功能测试通过标准"
  ],
  "metadata": {
    "issue_id": "06bb6338-45f7-40f1-a35c-3bd9a5001c6e",
    "issue_title": "设计 multica-quality-review Skill 详细规范",
    "review_timestamp": "2026-07-21T10:30:00Z",
    "total_checks": 5,
    "passed": 3,
    "failed": 0,
    "conditional": 1,
    "not_applicable": 0,
    "standard_missing": 1
  }
}
```

### 3.3 判定规则

| 条件 | verdict |
|------|---------|
| 所有检查项均为 PASS 或 NOT_APPLICABLE | `PASS` |
| 存在 FAIL 且 `strict_mode=true` | `FAIL` |
| 存在 FAIL 且 `strict_mode=false` | `CONDITIONAL` |
| 存在 CONDITIONAL 且 `strict_mode=true` | `FAIL`（严格模式下 CONDITIONAL 视为 FAIL） |
| 存在 CONDITIONAL 且 `strict_mode=false` | `CONDITIONAL` |
| 存在 STANDARD_MISSING 且 `strict_mode=true` | `FAIL` |
| 存在 STANDARD_MISSING 且 `strict_mode=false` | `CONDITIONAL` |

> **严格模式语义**：`strict_mode=true` 时，任何非 PASS 状态（FAIL、CONDITIONAL、STANDARD_MISSING）均视为不合格，整体判定为 FAIL。

---

## 4. 核心逻辑

### 4.1 处理流程

```
┌─────────────────────────────────────────────────────────────┐
│                    输入 issue_id                             │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Step 1: 获取 Issue 数据                         │
│  - 调用 multica issue get <id> --output json                │
│  - 获取 issue description                                   │
│  - (可选) 获取 comments                                     │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│         Step 2: 提取验收标准 (Checklist Parsing)             │
│  - 从 description 中提取 `- [ ]` 格式的验收标准             │
│  - (可选) 从 comments 中提取补充标准                         │
│  - 合并 custom_checks                                       │
│  - 输出: raw_checklist[]                                    │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│         Step 3: 分析交付物 (Deliverable Analysis)            │
│  - 检查 issue 是否有附件                                    │
│  - 检查关联的 PR/评论中是否提到交付物                        │
│  - 输出: deliverables[]                                     │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│         Step 4: 逐项判定 (Item Verification)                 │
│  - 对每个 checklist item:                                   │
│    a) 判断是否可自动化验证                                   │
│    b) 如果可自动化 → 执行验证逻辑                           │
│    c) 如果不可自动化 → 标记为需人工审核                      │
│    d) 收集判定证据                                          │
│  输出: verified_checklist[]                                 │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│         Step 5: 生成报告 (Report Generation)                 │
│  - 汇总各项状态                                             │
│  - 计算整体 verdict                                         │
│  - 生成 action_required（如有 FAIL/CONDITIONAL）            │
│  - 格式化为 Markdown 报告                                   │
│  - 输出: QualityReviewResult                                │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│         Step 6: 回写 Issue (Write Back)                      │
│  - 调用 multica issue comment add <id> --content-file ...   │
│  - 发布验收报告为 issue comment                             │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Checklist 解析逻辑

#### 4.2.1 从 Description 提取验收标准

**识别模式**：
```markdown
## 验收标准
- [ ] 标准 1：xxx
- [ ] 标准 2：xxx
- [ ] 标准 3：xxx
```

**解析规则**：
1. 定位 "验收标准" 或 "Acceptance Criteria" 标题
2. 提取该 section 下所有 `- [ ]` 格式的条目
3. 保留原始文本，去除 `- [ ]` 前缀
4. 如果找到多个验收标准 section，合并所有条目

**边界处理**：
- 如果 description 中没有验收标准 section → 标记为 "验收标准缺失"
- 如果验收标准 section 为空 → 标记为 "验收标准为空"
- 如果验收标准使用其他格式（如 `- [x]` 已完成）→ 仍然提取，标记原始状态

#### 4.2.2 从 Comments 提取补充标准

**识别模式**：
```
@负责人 补充验收标准：
- [ ] 额外检查项 1
- [ ] 额外检查项 2
```

**解析规则**：
1. 扫描所有 comments
2. 查找包含 "验收标准" 或 "checklist" 或 "check" 的评论
3. 提取其中的 `- [ ]` 格式条目
4. 与 description 中的标准合并（去重）

#### 4.2.3 标准来源优先级

验收标准来源多样，需按优先级合并，高优先级来源的标准覆盖低优先级的同名项：

| 优先级 | 来源 | 说明 |
|--------|------|------|
| 1（最高） | Description 中的 checkbox `- [ ]` | issue 作者明确定义的验收标准 |
| 2 | Description 正文中嵌入的条件句 | 如 "确保 X 完成"、"需要包含 Y" |
| 3 | Comments 中 @项目负责人 明确补充 | 项目负责人在审核过程中追加的标准 |
| 4 | Comments 中其他 agent 补充 | 其他协作者提出的补充标准 |
| 5（最低） | `custom_checks` 参数 | 调用方传入的额外检查项 |

**去重规则**：当多个来源出现语义相同的检查项（如 "文档已更新" vs "文档更新完成"），保留高优先级来源的版本，丢弃重复项。相似度匹配采用关键词交集 ≥ 60% 作为阈值。

#### 4.2.4 自定义检查项合并

```python
def merge_checklists(description_checks, comment_checks, custom_checks):
    """
    按优先级合并多个来源的检查项
    优先级：description checkbox > description 正文 > comments @负责人 > comments 其他 > custom_checks
    """
    all_checks = []
    seen = set()

    # 按优先级顺序合并
    for check in description_checks + comment_checks + custom_checks:
        normalized = normalize_check_item(check)
        if normalized not in seen:
            seen.add(normalized)
            all_checks.append({
                "item": check,
                "source": determine_source(check, description_checks, comment_checks, custom_checks)
            })

    return all_checks
```

### 4.3 自动化验证逻辑

#### 4.3.1 可自动化的检查项

| 检查项类型 | 验证方法 | 自动化程度 |
|-----------|---------|-----------|
| "至少 N 个" 类 | 计数验证 | ✅ 完全自动 |
| "包含 X" 类 | 文本搜索 | ✅ 完全自动 |
| "格式正确" 类 | 正则匹配 | ✅ 完全自动 |
| "代码质量" 类 | 调用 lint 工具 | ⚠️ 需要工具支持 |
| "功能正确" 类 | 运行测试 | ⚠️ 需要测试套件 |
| "设计合理" 类 | 人工判断 | ❌ 需人工审核 |
| "文档完整" 类 | 结构检查 | ⚠️ 部分可自动 |

#### 4.3.2 自动化验证实现

```python
def auto_verify_check_item(item, deliverables, issue_data):
    """
    尝试自动化验证检查项
    返回 (status, evidence)
    """
    item_lower = item.lower()
    
    # 规则 1: "至少 N 个" 类检查
    count_match = re.search(r'至少\s*(\d+)\s*个', item)
    if count_match:
        required_count = int(count_match.group(1))
        actual_count = count_deliverables(item, deliverables)
        if actual_count >= required_count:
            return "PASS", f"已提供 {actual_count} 个，满足要求 {required_count} 个"
        else:
            return "FAIL", f"仅提供 {actual_count} 个，不满足要求 {required_count} 个"
    
    # 规则 2: "包含 X" 类检查
    include_match = re.search(r'包含[：:]?\s*(.+)', item)
    if include_match:
        required_content = include_match.group(1).strip()
        if check_content_exists(required_content, deliverables):
            return "PASS", f"已包含 '{required_content}'"
        else:
            return "FAIL", f"未找到 '{required_content}'"
    
    # 规则 3: "完成" 类检查 - 通常需要人工确认
    if "完成" in item_lower or "实现" in item_lower:
        return "CONDITIONAL", "需要人工确认完成状态"
    
    # 默认: 无法自动验证
    return "NOT_VERIFIABLE", "此检查项需要人工审核"
```

### 4.4 边界处理

#### 4.4.1 输入异常

| 异常场景 | 处理方式 |
|---------|---------|
| `issue_id` 不存在 | 返回错误：`{"error": "Issue not found", "issue_id": "..."}` |
| `issue_id` 格式错误 | 返回错误：`{"error": "Invalid issue ID format"}` |
| Issue 没有 description | 标记所有检查项为 STANDARD_MISSING |
| Issue 没有验收标准 | 标记为 "验收标准缺失"，verdict 设为 CONDITIONAL |
| 获取 comments 失败 | 跳过 comments 分析，仅从 description 提取 |

#### 4.4.2 解析异常

| 异常场景 | 处理方式 |
|---------|---------|
| 验收标准格式不规范 | 尝试宽松匹配，无法匹配则标记为解析失败 |
| 验收标准为空列表 | 标记为 "验收标准为空"，verdict 设为 CONDITIONAL |
| 自定义检查项为空 | 正常处理，仅使用 issue 中的标准 |
| 重复的检查项 | 自动去重，保留第一个出现的 |

#### 4.4.3 验证异常

| 异常场景 | 处理方式 |
|---------|---------|
| 附件获取失败 | 跳过附件相关检查，标记为 NOT_VERIFIABLE |
| 验证超时 | 标记为 CONDITIONAL，说明验证超时 |
| 自动验证工具不可用 | 降级为人工审核标记 |

---

## 5. 验收报告格式

### 5.1 Markdown 报告模板

```markdown
## 🔍 质量验收报告

**Issue**: [issue_title] ([issue_id])
**验收时间**: [timestamp]
**验收模式**: [strict_mode ? "严格模式" : "宽松模式"]

### 整体判定: [verdict_emoji] [verdict]

[verdict_emoji]: PASS=✅, FAIL=❌, CONDITIONAL=⚠️

### 检查项明细

| # | 检查项 | 状态 | 判定依据 |
|---|--------|------|----------|
| 1 | [item] | [status_emoji] [status] | [evidence] |
| 2 | [item] | [status_emoji] [status] | [evidence] |
...

### 统计

- ✅ 通过: [passed] 项
- ❌ 失败: [failed] 项
- ⚠️ 条件通过: [conditional] 项
- ➖ 不适用: [not_applicable] 项
- ❓ 标准缺失: [standard_missing] 项

### 待办事项

[action_required 列表]

---

*此报告由 multica-quality-review 自动生成*
```

### 5.2 报告示例

```markdown
## 🔍 质量验收报告

**Issue**: 设计 multica-quality-review Skill 详细规范 (WS-34)
**验收时间**: 2026-07-21T10:30:00Z
**验收模式**: 严格模式

### 整体判定: ⚠️ CONDITIONAL

### 检查项明细

| # | 检查项 | 状态 | 判定依据 |
|---|--------|------|----------|
| 1 | Skill 详细规范文档完成（含输入输出、核心逻辑、边界处理） | ✅ PASS | 规范文档已包含完整的输入输出定义、核心逻辑流程、边界处理说明 |
| 2 | Checklist 解析逻辑设计完成（从 issue description 提取验收标准） | ✅ PASS | 已设计完整的解析规则和边界处理 |
| 3 | 验收报告格式定义完成 | ✅ PASS | 已定义 Markdown 报告模板和输出结构 |
| 4 | 测试用例设计完成（至少 3 个场景） | ⚠️ CONDITIONAL | 已设计 3 个场景，但异常场景覆盖不足 |
| 5 | 明确哪些判定可以自动化、哪些需要人工介入 | ✅ PASS | 已详细列出自动化验证规则和人工审核场景 |

### 统计

- ✅ 通过: 4 项
- ❌ 失败: 0 项
- ⚠️ 条件通过: 1 项
- ➖ 不适用: 0 项
- ❓ 标准缺失: 0 项

### 待办事项

1. 补充异常场景测试用例（至少增加网络错误、权限不足场景）

---

*此报告由 multica-quality-review 自动生成*
```

---

## 6. 测试用例设计

### 6.1 测试场景 1：全部通过 (PASS)

**输入**：
```json
{
  "issue_id": "test-pass-001",
  "strict_mode": true,
  "custom_checks": []
}
```

**Issue 内容**：
```markdown
## 验收标准
- [x] 功能 A 已实现
- [x] 文档已更新
- [x] 测试已通过
```

**预期输出**：
```json
{
  "verdict": "PASS",
  "checklist": [
    {"item": "功能 A 已实现", "status": "PASS", "evidence": "验收标准已标记为完成"},
    {"item": "文档已更新", "status": "PASS", "evidence": "验收标准已标记为完成"},
    {"item": "测试已通过", "status": "PASS", "evidence": "验收标准已标记为完成"}
  ],
  "summary": "验收结果：PASS。3 项检查全部通过。",
  "action_required": []
}
```

### 6.2 测试场景 2：部分失败 (FAIL)

**输入**：
```json
{
  "issue_id": "test-fail-001",
  "strict_mode": true,
  "custom_checks": []
}
```

**Issue 内容**：
```markdown
## 验收标准
- [x] 功能 A 已实现
- [ ] 功能 B 已实现
- [x] 文档已更新
- [ ] 测试已通过
```

**预期输出**：
```json
{
  "verdict": "FAIL",
  "checklist": [
    {"item": "功能 A 已实现", "status": "PASS", "evidence": "验收标准已标记为完成"},
    {"item": "功能 B 已实现", "status": "FAIL", "evidence": "验收标准未标记为完成"},
    {"item": "文档已更新", "status": "PASS", "evidence": "验收标准已标记为完成"},
    {"item": "测试已通过", "status": "FAIL", "evidence": "验收标准未标记为完成"}
  ],
  "summary": "验收结果：FAIL（严格模式）。4 项检查中 2 项通过，2 项失败。",
  "action_required": [
    "完成功能 B 的实现",
    "完成测试并通过"
  ]
}
```

### 6.3 测试场景 3：标准缺失 (CONDITIONAL)

**输入**：
```json
{
  "issue_id": "test-missing-001",
  "strict_mode": false,
  "custom_checks": ["代码已提交"]
}
```

**Issue 内容**：
```markdown
## 任务描述
实现功能 A，优化性能。

## 实现方案
...
```

**预期输出**：
```json
{
  "verdict": "CONDITIONAL",
  "checklist": [
    {"item": "代码已提交", "status": "NOT_VERIFIABLE", "evidence": "此检查项需要人工审核"}
  ],
  "summary": "验收结果：CONDITIONAL。Issue 中未定义验收标准，仅检查自定义项目。",
  "action_required": [
    "补充验收标准到 issue description",
    "人工确认代码提交状态"
  ]
}
```

### 6.4 测试场景 4：宽松模式 (CONDITIONAL)

**输入**：
```json
{
  "issue_id": "test-lenient-001",
  "strict_mode": false,
  "custom_checks": []
}
```

**Issue 内容**：
```markdown
## 验收标准
- [x] 功能 A 已实现
- [ ] 功能 B 已实现
- [x] 文档已更新
```

**预期输出**：
```json
{
  "verdict": "CONDITIONAL",
  "checklist": [
    {"item": "功能 A 已实现", "status": "PASS", "evidence": "验收标准已标记为完成"},
    {"item": "功能 B 已实现", "status": "FAIL", "evidence": "验收标准未标记为完成"},
    {"item": "文档已更新", "status": "PASS", "evidence": "验收标准已标记为完成"}
  ],
  "summary": "验收结果：CONDITIONAL（宽松模式）。3 项检查中 2 项通过，1 项失败。",
  "action_required": [
    "完成功能 B 的实现"
  ]
}
```

### 6.5 测试场景 5：自动化验证

**输入**：
```json
{
  "issue_id": "test-auto-001",
  "strict_mode": true,
  "custom_checks": []
}
```

**Issue 内容**：
```markdown
## 验收标准
- [ ] 至少 3 个测试用例
- [ ] 包含错误处理逻辑
- [ ] 文档已更新
```

**附件**：包含 5 个测试用例文件

**预期输出**：
```json
{
  "verdict": "PASS",
  "checklist": [
    {"item": "至少 3 个测试用例", "status": "PASS", "evidence": "已提供 5 个测试用例，满足要求 3 个", "auto_verifiable": true},
    {"item": "包含错误处理逻辑", "status": "PASS", "evidence": "代码中包含 try-catch 和错误返回", "auto_verifiable": true},
    {"item": "文档已更新", "status": "CONDITIONAL", "evidence": "需要人工确认文档更新状态", "auto_verifiable": false}
  ],
  "summary": "验收结果：PASS。3 项检查中 2 项自动验证通过，1 项需人工确认但无失败项。",
  "action_required": []
}
```

### 6.6 测试场景 6：验收标准与交付物不匹配

**输入**：
```json
{
  "issue_id": "test-mismatch-001",
  "strict_mode": true,
  "custom_checks": []
}
```

**Issue 内容**：
```markdown
## 验收标准
- [ ] 实现用户登录功能
- [ ] 实现密码重置功能
- [ ] 编写 API 文档
```

**交付物**：agent 实现了用户注册功能（非登录）、密码重置功能、数据库设计文档（非 API 文档）

**预期输出**：
```json
{
  "verdict": "FAIL",
  "checklist": [
    {"item": "实现用户登录功能", "status": "FAIL", "evidence": "交付物中包含用户注册功能，但未找到用户登录功能实现"},
    {"item": "实现密码重置功能", "status": "PASS", "evidence": "交付物中包含密码重置功能实现"},
    {"item": "编写 API 文档", "status": "FAIL", "evidence": "交付物中包含数据库设计文档，但未找到 API 文档"}
  ],
  "summary": "验收结果：FAIL（严格模式）。3 项检查中 1 项通过，2 项失败。存在交付物与验收标准不匹配的情况。",
  "action_required": [
    "实现用户登录功能（当前交付的是注册功能）",
    "编写 API 文档（当前交付的是数据库设计文档）"
  ]
}
```

**设计说明**：此场景验证 skill 能否识别「做了但做错了」的情况——交付物存在但与验收标准不对应。需要语义匹配而非简单关键词搜索。

---

## 7. 自动化 vs 人工判定

### 7.1 可自动化的判定

| 判定类型 | 自动化方法 | 置信度 | 适用场景 |
|---------|-----------|--------|---------|
| 计数验证 | 正则提取数字 + 计数 | 高 | "至少 N 个"、"不超过 N 个" |
| 内容存在性 | 文本搜索/正则匹配 | 高 | "包含 X"、"使用 Y 框架" |
| 格式验证 | 正则/JSON Schema | 高 | "格式为 X"、"符合 Y 规范" |
| 状态检查 | 调用 API/工具 | 中 | "测试通过"、"构建成功" |
| 文件存在性 | 文件系统检查 | 高 | "文件已创建"、"目录结构正确" |

### 7.2 需要人工介入的判定

| 判定类型 | 原因 | 建议处理方式 |
|---------|------|-------------|
| 设计合理性 | 主观判断 | 标记为 CONDITIONAL，提供审核清单 |
| 用户体验 | 需要实际使用 | 标记为 CONDITIONAL，建议用户体验测试 |
| 性能优化 | 需要基准测试 | 标记为 CONDITIONAL，建议性能测试 |
| 安全性 | 需要安全审计 | 标记为 CONDITIONAL，建议安全审查 |
| 代码质量 | 主观标准 | 标记为 CONDITIONAL，建议代码审查 |

### 7.3 混合判定策略

```python
def determine_verification_strategy(check_item):
    """
    确定检查项的验证策略
    """
    # 高置信度自动化
    if is_countable(check_item):
        return {"method": "auto", "confidence": "high"}
    
    if is_content_check(check_item):
        return {"method": "auto", "confidence": "high"}
    
    # 中置信度自动化（需要工具支持）
    if is_tool_dependent(check_item):
        if is_tool_available(check_item):
            return {"method": "auto", "confidence": "medium"}
        else:
            return {"method": "manual", "reason": "所需工具不可用"}
    
    # 需要人工判断
    return {"method": "manual", "reason": "需要主观判断"}
```

---

## 8. 与 Multica 平台集成

### 8.1 CLI 命令调用

```bash
# 获取 issue 数据
multica issue get <issue_id> --output json

# 获取 comments（可选）
multica issue comment list <issue_id> --recent 20 --output json

# 获取附件列表
multica attachment list <issue_id> --output json

# 发布验收报告
multica issue comment add <issue_id> --content-file review-report.md
```

### 8.2 错误处理

```python
def safe_cli_call(command, error_handler=None):
    """
    安全调用 CLI 命令，处理超时和错误
    """
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode != 0:
            if error_handler:
                return error_handler(result.stderr)
            return {"error": result.stderr}
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return {"error": "CLI command timed out"}
    except json.JSONDecodeError:
        return {"error": "Invalid JSON response"}
```

---

## 9. 配置与扩展

### 9.1 配置选项

```yaml
# quality-review-config.yaml
parsing:
  # 验收标准识别模式
  acceptance_patterns:
    - "验收标准"
    - "Acceptance Criteria"
    - "AC:"
    - "检查项"
  
  # 忽略的 section
  ignore_sections:
    - "背景"
    - "参考"
    - "备注"

verification:
  # 自动验证超时（秒）
  auto_verify_timeout: 10
  
  # 是否尝试从 comments 提取标准
  check_comments: false
  
  # 最大 comments 扫描数
  max_comments_to_scan: 50

reporting:
  # 报告语言
  language: "zh-CN"
  
  # 是否包含详细证据
  include_evidence: true
  
  # 是否发布为 comment
  auto_publish: true
```

### 9.2 扩展点

1. **自定义验证器**：允许注册自定义验证函数
2. **报告模板**：支持自定义报告格式
3. **集成钩子**：在验证前后执行自定义逻辑
4. **通知机制**：验证完成后发送通知

---

## 10. 实现建议

### 10.1 技术栈建议

- **语言**：Python 3.9+ 或 TypeScript
- **CLI 集成**：subprocess 调用 multica CLI
- **文本处理**：正则表达式 + NLP（可选）
- **报告生成**：Markdown 模板引擎

### 10.2 开发优先级

1. **P0 - 核心功能**
   - Issue 数据获取
   - 验收标准解析（从 description）
   - 基本判定逻辑
   - 报告生成

2. **P1 - 增强功能**
   - Comments 解析
   - 自动化验证
   - 自定义检查项
   - 错误处理完善

3. **P2 - 高级功能**
   - NLP 增强解析
   - 历史对比
   - 统计分析
   - 配置管理

### 10.3 文件结构建议

```
multica-quality-review/
├── README.md                 # 使用说明
├── spec.md                   # 本规范文档
├── config/
│   └── default.yaml          # 默认配置
├── src/
│   ├── __init__.py
│   ├── main.py               # 主入口
│   ├── parser.py             # 验收标准解析
│   ├── verifier.py           # 验证逻辑
│   ├── reporter.py           # 报告生成
│   └── cli.py                # CLI 封装
├── tests/
│   ├── test_parser.py
│   ├── test_verifier.py
│   ├── test_reporter.py
│   └── fixtures/             # 测试数据
└── templates/
    └── report.md             # 报告模板
```

---

## 附录 A: 术语表

| 术语 | 定义 |
|------|------|
| 验收标准 | Issue 中定义的完成条件，通常以 `- [ ]` 格式列出 |
| Checklist | 结构化的检查项列表 |
| Verdict | 整体验收判定结果 |
| Auto-verifiable | 可以通过程序自动验证的检查项 |
| Standard Missing | Issue 中未定义验收标准的情况 |

## 附录 B: 参考资料

- [Multica CLI 文档](https://github.com/CommonP1227/multica-project)
- [Quality Gate Checklist](质量门禁 Checklist（5 项标准 + 判定规则 + 弹性条款）)
- [Skills 开发规范](multica-creating-agents skill)
