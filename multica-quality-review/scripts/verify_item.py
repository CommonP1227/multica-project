#!/usr/bin/env python3
"""
验收项自动验证脚本

对单个验收项执行自动化验证，返回判定结果。
用法: echo '{"item": "...", "deliverables": [...]}' | python verify_item.py
"""

import sys
import re
import json
from typing import Tuple


def verify_count(item: str, deliverables: list) -> Tuple[str, str]:
    """验证 "至少 N 个" 类检查"""
    match = re.search(r'至少\s*(\d+)\s*个', item)
    if not match:
        return None, None

    required = int(match.group(1))
    # 从交付物中计数相关项
    actual = len(deliverables) if deliverables else 0

    if actual >= required:
        return "PASS", f"已提供 {actual} 个，满足要求 {required} 个"
    else:
        return "FAIL", f"仅提供 {actual} 个，不满足要求 {required} 个"


def verify_contains(item: str, deliverables: list) -> Tuple[str, str]:
    """验证 "包含 X" 类检查"""
    match = re.search(r'包含[：:]?\s*(.{2,30})', item)
    if not match:
        return None, None

    keyword = match.group(1).strip()
    found = any(keyword in str(d) for d in (deliverables or []))

    if found:
        return "PASS", f"已包含 '{keyword}'"
    else:
        return "FAIL", f"未找到 '{keyword}'"


def verify_file_exists(item: str, deliverables: list) -> Tuple[str, str]:
    """验证文件存在性相关检查"""
    file_patterns = [
        r'文件[已]?创建',
        r'目录结构',
        r'文件[已]?更新',
    ]

    if not any(re.search(p, item) for p in file_patterns):
        return None, None

    if deliverables and len(deliverables) > 0:
        return "PASS", f"已提供 {len(deliverables)} 个文件/目录"
    else:
        return "FAIL", "未找到相关文件"


def verify_check_item(item: str, deliverables: list) -> dict:
    """
    尝试自动化验证验收项

    返回: {
        "auto_verifiable": bool,
        "status": str,
        "evidence": str,
        "verification_method": str
    }
    """
    # 尝试各种自动验证规则
    for verifier in [verify_count, verify_contains, verify_file_exists]:
        status, evidence = verifier(item, deliverables)
        if status:
            return {
                "auto_verifiable": True,
                "status": status,
                "evidence": evidence,
                "verification_method": f"自动验证: {verifier.__doc__}"
            }

    # 无法自动验证
    return {
        "auto_verifiable": False,
        "status": "CONDITIONAL",
        "evidence": "此检查项需要人工审核",
        "verification_method": "人工审核"
    }


def main():
    data = json.loads(sys.stdin.read())
    item = data.get("item", "")
    deliverables = data.get("deliverables", [])

    result = verify_check_item(item, deliverables)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
