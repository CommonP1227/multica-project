#!/usr/bin/env python3
"""
验收标准解析脚本

从 issue description 中提取验收标准，输出结构化 JSON。
用法: python parse_criteria.py < description.txt
     或 python parse_criteria.py --file description.md
"""

import sys
import re
import json
from typing import List, Dict, Optional


def find_acceptance_section(text: str) -> Optional[str]:
    """定位验收标准 section"""
    patterns = [
        r'##\s*验收标准\s*\n(.*?)(?=\n##|\Z)',
        r'##\s*Acceptance\s*Criteria\s*\n(.*?)(?=\n##|\Z)',
        r'##\s*AC[:\s]*\n(.*?)(?=\n##|\Z)',
        r'##\s*检查项\s*\n(.*?)(?=\n##|\Z)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def extract_checkboxes(section: str) -> List[Dict]:
    """提取 checkbox 格式的验收标准"""
    items = []
    pattern = r'-\s*\[([ xX])\]\s*(.+)'
    for match in re.finditer(pattern, section):
        checked = match.group(1).lower() == 'x'
        text = match.group(2).strip()
        items.append({
            "item": text,
            "original_checked": checked,
            "source": "description_checkbox"
        })
    return items


def extract_inline_conditions(text: str) -> List[Dict]:
    """从正文提取隐含的条件句"""
    items = []
    patterns = [
        r'确保(.{5,50}?)(?:[，。,.]|$)',
        r'需要包含(.{3,30}?)(?:[，。,.]|$)',
        r'必须(.{5,50}?)(?:[，。,.]|$)',
    ]
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            items.append({
                "item": match.group(1).strip(),
                "original_checked": False,
                "source": "description_inline"
            })
    return items


def parse_description(description: str) -> Dict:
    """
    解析 issue description，提取验收标准

    返回:
        {
            "criteria": [...],
            "has_criteria_section": bool,
            "section_empty": bool
        }
    """
    if not description:
        return {
            "criteria": [],
            "has_criteria_section": False,
            "section_empty": True
        }

    section = find_acceptance_section(description)

    if section is None:
        # 尝试从正文提取隐含条件
        inline = extract_inline_conditions(description)
        return {
            "criteria": inline,
            "has_criteria_section": False,
            "section_empty": len(inline) == 0
        }

    checkboxes = extract_checkboxes(section)

    return {
        "criteria": checkboxes,
        "has_criteria_section": True,
        "section_empty": len(checkboxes) == 0
    }


def parse_comments(comments: List[Dict]) -> List[Dict]:
    """从评论中提取补充验收标准"""
    items = []
    for comment in comments:
        content = comment.get("content", "")
        author_type = comment.get("author_type", "")

        # 识别补充标准的评论
        keywords = ["验收标准", "补充", "checklist", "check", "AC:"]
        if not any(kw in content for kw in keywords):
            continue

        pattern = r'-\s*\[([ xX])\]\s*(.+)'
        for match in re.finditer(pattern, content):
            checked = match.group(1).lower() == 'x'
            text = match.group(2).strip()
            source = "comment_owner" if author_type == "member" else "comment_agent"
            items.append({
                "item": text,
                "original_checked": checked,
                "source": source
            })

    return items


def normalize(text: str) -> str:
    """标准化文本用于去重"""
    text = re.sub(r'\s+', '', text)
    text = text.lower()
    return text


def merge_criteria(description_criteria: List[Dict],
                   comment_criteria: List[Dict],
                   custom_checks: List[str]) -> List[Dict]:
    """
    按优先级合并验收标准

    优先级: description > comments > custom_checks
    """
    all_items = []
    seen = set()

    for item in description_criteria + comment_criteria:
        norm = normalize(item["item"])
        if norm not in seen:
            seen.add(norm)
            all_items.append(item)

    for check in custom_checks:
        norm = normalize(check)
        if norm not in seen:
            seen.add(norm)
            all_items.append({
                "item": check,
                "original_checked": False,
                "source": "custom_check"
            })

    return all_items


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--file":
        with open(sys.argv[2], 'r') as f:
            text = f.read()
    else:
        text = sys.stdin.read()

    result = parse_description(text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
