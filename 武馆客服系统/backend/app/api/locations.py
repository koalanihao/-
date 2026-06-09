"""分馆地址查询"""
from pathlib import Path
import re
from zipfile import ZipFile

from fastapi import APIRouter, Depends
from app.core.security import verify_api_key

router = APIRouter(prefix="/locations", tags=["分馆地址"], dependencies=[Depends(verify_api_key)])

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data"


def _parse_docx(filepath: Path) -> list[dict]:
    """从 docx 文件提取分馆地址"""
    with ZipFile(filepath) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    texts = re.findall(r"<w:t[^>]*>([^<]+)</w:t>", xml)
    parts = "".join(texts).split("\n")

    branches = []
    current = {}
    for line in parts:
        line = line.strip()
        if not line:
            continue
        if "地址" in line or "分馆" in line:
            if current:
                branches.append(current)
            current = {"name": line, "address": "", "phone": "", "coach": ""}
        elif current:
            if "电话" in line:
                current["phone"] = re.sub(r"[^\d]", "", line)
            elif any(c in line for c in "教练"):
                current["coach"] = line.replace("咨询", "").strip()
            elif line[0].isdigit():
                current["phone"] = re.sub(r"[^\d]", "", line)
            else:
                current["address"] += line
    if current:
        branches.append(current)
    return branches


@router.get("")
async def list_locations():
    """获取全部分馆地址"""
    filepath = DATA_DIR / "武馆各馆地址.docx"
    if not filepath.exists():
        return []

    branches = _parse_docx(filepath)
    result = []
    for b in branches:
        result.append({
            "name": b["name"],
            "address": b["address"].strip(),
            "phone": b["phone"],
            "coach": b["coach"],
        })
    return result