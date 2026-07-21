# multica-quality-review

结构化质量验收 Skill。从 issue 中提取验收标准，逐项检查交付物，生成标准化验收报告。

## 目录结构

```
multica-quality-review/
├── SKILL.md                  # Skill 主文件（Claude 加载）
├── README.md                 # 本文件
├── scripts/
│   ├── parse_criteria.py     # 验收标准解析脚本
│   └── verify_item.py        # 单项自动验证脚本
├── templates/
│   └── report.md             # 报告模板
└── tests/
    └── fixtures/             # 测试数据
        ├── pass_all.md       # 场景1: 全部通过
        ├── fail_partial.md   # 场景2: 部分失败
        ├── missing_criteria.md # 场景3: 标准缺失
        ├── lenient_mode.md   # 场景4: 宽松模式
        ├── auto_verify.md    # 场景5: 自动验证
        └── mismatch.md       # 场景6: 交付物不匹配
```

## 使用

当需要验收任务时，告诉 Claude "验收 XXX" 即可触发此 skill。

### 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| issue_id | 待验收的 issue ID | 必填 |
| strict_mode | 严格模式 | true |
| custom_checks | 额外检查项 | [] |
| check_comments | 从评论提取标准 | false |

### 示例

```
验收一下 WS-34
```

```
以宽松模式验收 WS-34
```

```
验收 WS-34，额外检查：代码已通过 lint
```

## 验收标准来源优先级

1. Description 中的 checkbox `- [ ]`（最高）
2. Description 正文中的条件句
3. Comments 中 @项目负责人 补充
4. Comments 中其他 agent 补充
5. 调用方传入的 custom_checks（最低）

## 判定规则

- `strict_mode=true`（默认）：任何非 PASS 状态 → FAIL
- `strict_mode=false`：FAIL → CONDITIONAL，CONDITIONAL 保持

## 开发

### 测试解析脚本

```bash
python3 scripts/parse_criteria.py --file tests/fixtures/pass_all.md
```

### 测试验证脚本

```bash
echo '{"item": "至少 5 个测试用例", "deliverables": ["a","b","c","d","e"]}' | python3 scripts/verify_item.py
```

## 规范文档

详细设计规范见 `multica-quality-review-spec.md`（位于仓库根目录）。
