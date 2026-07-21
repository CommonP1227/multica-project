# 测试用例

## 测试场景

### 1. 全部通过 (PASS)
- 文件: `pass_all.md`
- 预期: verdict=PASS, 所有检查项 PASS

### 2. 部分失败 (FAIL)
- 文件: `fail_partial.md`
- 预期: verdict=FAIL (strict), 2项FAIL

### 3. 标准缺失 (CONDITIONAL)
- 文件: `missing_criteria.md`
- 预期: verdict=CONDITIONAL, STANDARD_MISSING

### 4. 宽松模式 (CONDITIONAL)
- 文件: `lenient_mode.md`
- 预期: verdict=CONDITIONAL (strict=false)

### 5. 自动化验证 (PASS)
- 文件: `auto_verify.md`
- 预期: verdict=PASS, 自动验证通过

### 6. 交付物不匹配 (FAIL)
- 文件: `mismatch.md`
- 预期: verdict=FAIL, 交付物与标准不对应
