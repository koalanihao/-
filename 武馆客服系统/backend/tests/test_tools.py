"""测试工具函数：课程加载、分馆解析"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agent.tools import _load_courses, _load_branches


def test_load_courses():
    """课程从 Word 文件正确加载"""
    courses = _load_courses()
    assert len(courses) >= 9, f"应该有至少9门课程，实际{len(courses)}"

    # 验证第一门课程结构
    first = courses[0]
    assert all(k in first for k in ["name", "age", "price", "duration", "highlight"]), \
        f"课程字段不完整: {first.keys()}"

    # 验证体验课存在
    names = [c["name"] for c in courses]
    assert any("体验" in n for n in names), "体验课缺失"


def test_load_branches():
    """分馆从 Word 文件正确加载"""
    branches = _load_branches()
    assert len(branches) == 8, f"应该有8家分馆，实际{len(branches)}"

    # 验证结构完整
    for b in branches:
        assert b["name"], f"分馆名称为空"
        assert b["address"], f"{b['name']} 地址为空"
        assert len(b["phone"]) >= 11, f"{b['name']} 电话格式不对: {b['phone']}"
        assert "教练" in b["coach"], f"{b['name']} 缺少教练信息"

    # 南京
    for b in branches:
        assert "南京" in b["address"], f"{b['name']} 不在南京: {b['address']}"


def test_course_prices_are_reasonable():
    """价格格式正确"""
    courses = _load_courses()
    for c in courses:
        price = c["price"]
        assert "元" in price, f"{c['name']} 价格缺货币单位: {price}"
        # 不应该有免费课程（除了体验课）
        if "体验" not in c["name"]:
            assert any(d in price for d in ["元", "千"]), f"{c['name']} 价格异常"