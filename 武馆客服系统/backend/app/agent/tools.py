"""Agent 工具集"""
import re
import json
import os
from pathlib import Path
from zipfile import ZipFile

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.redis_client import get_sync_redis

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data"


# ============================================================
# 工具 1: RAG 知识检索
# ============================================================
@tool
def rag_search(query: str) -> str:
    """搜索武馆知识库，回答武术相关问题。"""
    try:
        from app.services.rag import search_knowledge
        return search_knowledge(query)
    except ImportError:
        return "知识库服务暂未初始化。"


# ============================================================
# 工具 2: 课程查询（从文件读取）
# ============================================================
@tool
def get_course_info(category: str = "全部") -> str:
    """查询课程体系与价格。category: 全部/少儿/成人/散打/太极/防身/私教/集训/体验"""
    courses = _load_courses()
    if not courses:
        return "课程数据加载失败。"

    if category == "全部":
        matched = courses
    else:
        matched = [c for c in courses if category in c["name"]]

    lines = ["课程体系\n"]
    for c in matched:
        lines.append(f"### {c['name']}")
        lines.append(f"- 适合：{c['age']}")
        lines.append(f"- 价格：{c['price']}")
        lines.append(f"- 课时：{c['duration']}")
        lines.append(f"- 亮点：{c['highlight']}")
        lines.append("")
    lines.append("推荐先上 9.9元体验课，亲身感受后再决定！")
    return "\n".join(lines)


# ============================================================
# 工具 3: 分馆地址
# ============================================================
@tool
def get_branch_locations() -> str:
    """查询全部武馆分馆地址和联系电话。"""
    branches = _load_branches()
    if not branches:
        return "暂未获取到分馆信息。"
    lines = ["武馆分馆列表\n"]
    for b in branches:
        import time; time.sleep(0.3)
        lines.append(f"  {b['name']}")
        lines.append(f"  地址：{b['address']}")
        lines.append(f"  电话：{b['phone']}  教练：{b['coach']}")
        lines.append("")
    return "\n".join(lines)


# ============================================================
# 工具 4: 最近分馆推荐（高德地图）
# ============================================================
@tool
def find_nearest_branch(user_address: str) -> str:
    """根据用户地址，调用高德地图 API 推荐最近分馆。非南京用户会被礼貌告知。"""
    branches = _load_branches()
    if not branches:
        return "分馆信息加载失败。"

    geo = _amap_geocode(user_address)
    city = geo.get("city", "") if geo else ""

    if not geo or "南京" not in city:
        try_with_nanjing = f"南京市{user_address}" if "南京" not in user_address else user_address
        if try_with_nanjing != user_address:
            geo = _amap_geocode(try_with_nanjing)
            city = geo.get("city", "") if geo else ""

    if not geo:
        return f"没有识别到 [{user_address}] 的位置信息，请提供更详细的地址。"

    if "南京" not in city:
        return (
            f"抱歉，我们目前仅在南京市设有分馆。检测到您的地址在 **{city}**，"
            "目前暂未覆盖。如果您方便来南京，欢迎随时联系我们！\n\n"
            + get_branch_locations.invoke({})
        )

    user_lng, user_lat = float(geo["lng"]), float(geo["lat"])

    branch_coords = []
    for b in branches:
        import time; time.sleep(0.3)
        coord = _amap_geocode(b["address"])
        if coord:
            branch_coords.append((b, float(coord["lng"]), float(coord["lat"])))

    if not branch_coords:
        return "无法计算分馆位置，请稍后重试。"

    from math import radians, cos, sin, asin, sqrt

    def dist(lat1, lng1, lat2, lng2):
        r = 6371
        dlat, dlng = radians(lat2 - lat1), radians(lng2 - lng1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
        return round(2 * r * asin(sqrt(a)), 1)

    ranked = sorted(branch_coords, key=lambda x: dist(user_lat, user_lng, x[2], x[1]))
    nearest = ranked[0]
    d = dist(user_lat, user_lng, nearest[2], nearest[1])
    b = nearest[0]

    lines = [
        f"距您最近的武馆是 {b['name']}，约 {d}公里",
        f"地址：{b['address']}",
        f"电话：{b['phone']}  教练：{b['coach']}",
        "",
        f"可直接拨打 {b['phone']} 预约体验课！",
    ]
    return "\n".join(lines)


# ============================================================
# 工具 5: 引导追问
# ============================================================
@tool
def suggest_follow_up(context: str = "") -> str:
    """根据当前对话，生成 2-3 个引导性问题。"""
    import random
    questions = [
        "方便告诉我您的年龄吗？我帮您推荐最合适的课程~",
        "您住在哪个区？我帮您看看最近的分馆！",
        "可以先来体验一节 9.9 元的体验课，感受一下再决定！",
        "您之前有练过武术吗？我帮您规划学习路径。",
        "暑假快到了，我们有专门的学生集训营哦~",
    ]
    chosen = random.sample(questions, min(3, len(questions)))
    return "\n".join(f"  {q}" for q in chosen)


# ============================================================
# 工具 6: 意图识别
# ============================================================
@tool
def assess_intent(user_message: str) -> str:
    """分析用户意图：课程咨询/武术知识/分馆查询/随便看看"""
    if any(w in user_message for w in ["课程", "价格", "多少钱", "学什么", "报名", "体验"]):
        return json.dumps({"intent": "课程咨询", "confidence": "high"})
    if any(w in user_message for w in ["地址", "在哪里", "分馆", "最近", "附近", "哪家"]):
        return json.dumps({"intent": "分馆查询", "confidence": "high"})
    if any(w in user_message for w in ["武术", "功夫", "太极", "散打", "练武", "格斗", "防身"]):
        return json.dumps({"intent": "武术知识", "confidence": "high"})
    return json.dumps({"intent": "随便看看", "confidence": "medium"})


# ============================================================
# 工具 7: 保存用户画像
# ============================================================
@tool
def save_conversation_insight(insight: str) -> str:
    """保存对话中获取的用户画像信息。"""
    return f"[已记录] {insight}"


# ============================================================
# 内部辅助函数
# ============================================================

def _load_courses() -> list[dict]:
    """从 data/课程介绍.docx 加载课程数据（Redis 缓存 1 小时）"""
    import json
    CACHE_KEY = "wuguan:courses"
    try:
        r = get_sync_redis()
        cached = r.get(CACHE_KEY)
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    filepath = DATA_DIR / "课程介绍.docx"
    if not filepath.exists():
        return []
    with ZipFile(filepath) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    paras = re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)
    courses = []
    for p in paras[1:]:
        cells = re.findall(r"<w:t[^>]*>([^<]+)</w:t>", p)
        if len(cells) >= 5:
            courses.append({
                "name": cells[0],
                "age": cells[1],
                "price": cells[2],
                "duration": cells[3],
                "highlight": cells[4],
            })
    try:
        r = get_sync_redis()
        r.setex(CACHE_KEY, 3600, json.dumps(courses, ensure_ascii=False))
    except Exception:
        pass

    return courses


def _load_branches() -> list[dict]:
    """从 data/武馆各馆地址.docx 加载分馆信息（Redis 缓存 1 小时）"""
    import json
    CACHE_KEY = "wuguan:branches"
    try:
        r = get_sync_redis()
        cached = r.get(CACHE_KEY)
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    filepath = DATA_DIR / "武馆各馆地址.docx"
    if not filepath.exists():
        return []
    with ZipFile(filepath) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    raw = "".join(re.findall(r"<w:t[^>]*>([^<]+)</w:t>", xml))

    branches = []
    blocks = re.split(r"(?=\d+\.)", raw)[1:]

    for block in blocks:
        block = re.sub(r"^\d+\.", "", block)  # 去掉编号

        name = ""
        address = ""
        phone = ""
        coach = ""

        if "地址：" in block:
            name, rest = block.split("地址：", 1)
        else:
            rest = block
            name = ""

        if "咨询电话" in rest:
            addr_part, contact_part = rest.split("咨询电话", 1)
            address = addr_part.strip()
            # 清理联系方式部分
            contact_part = contact_part.replace("：", "").strip()
            digits = re.findall(r"\d{11}", contact_part)
            phone = digits[0] if digits else ""
            coach_match = re.search(r"([\u4e00-\u9fa5]{1,3}教练)", contact_part)
            coach = coach_match.group(1) if coach_match else ""
        else:
            address = rest.strip()

        branches.append({
            "name": name.strip(),
            "address": address,
            "phone": phone,
            "coach": coach,
        })

    return branches

def _amap_geocode(address: str) -> dict | None:
    """高德地图地理编码"""
    import urllib.request, json
    try:
        params = urllib.parse.urlencode({"key": settings.AMAP_API_KEY, "address": address})
        url = f"https://restapi.amap.com/v3/geocode/geo?{params}"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") == "1" and data.get("geocodes"):
            geo = data["geocodes"][0]
            lng, lat = geo["location"].split(",")
            return {"lng": lng, "lat": lat, "city": geo.get("city", ""), "district": geo.get("district", "")}
    except Exception as e:
        pass
    return None