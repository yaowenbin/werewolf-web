import json
import os
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..services.roster_pool import TAG_PRESETS, draw_entries
from ..services.utils import normalize_character_row

router = APIRouter()

CHARACTERS_FILE = os.path.join(os.path.dirname(__file__), "../../data/characters.json")

# A-8：名号 / 性格长度与基本约束（与《功能任务书》一致；不强制窄白名单以免历史 JSON 无法读取）
MAX_NAME_LEN = 32
MAX_PERSONALITY_LEN = 1200
MAX_PORTRAIT_URL_LEN = 2000


class Character(BaseModel):
    name: str
    personality: str
    tags: List[str] = Field(default_factory=lambda: ["群雄"])
    portrait_url: Optional[str] = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("personality", mode="before")
    @classmethod
    def _strip_personality(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        if not v:
            raise ValueError("名号不能为空或全空白")
        if len(v) > MAX_NAME_LEN:
            raise ValueError(f"名号最长 {MAX_NAME_LEN} 个字符")
        if "\n" in v or "\r" in v:
            raise ValueError("名号不能包含换行")
        if any(ord(ch) < 32 for ch in v):
            raise ValueError("名号不能包含控制字符")
        return v

    @field_validator("personality")
    @classmethod
    def _validate_personality(cls, v: str) -> str:
        if not v:
            raise ValueError("性格描述不能为空或全空白")
        if len(v) > MAX_PERSONALITY_LEN:
            raise ValueError(f"性格描述最长 {MAX_PERSONALITY_LEN} 个字符")
        return v

    @field_validator("portrait_url")
    @classmethod
    def _validate_portrait(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            return None
        if len(s) > MAX_PORTRAIT_URL_LEN:
            raise ValueError(f"头像 URL 最长 {MAX_PORTRAIT_URL_LEN} 个字符")
        return s


class RandomDrawRequest(BaseModel):
    count: int = 1
    tags: Optional[List[str]] = None


def ensure_data_dir():
    os.makedirs(os.path.dirname(CHARACTERS_FILE), exist_ok=True)
    if not os.path.exists(CHARACTERS_FILE):
        from ..services.roles import CHARACTERS

        with open(CHARACTERS_FILE, "w", encoding="utf-8") as f:
            json.dump(CHARACTERS, f, ensure_ascii=False, indent=2)


def _load_rows() -> list:
    ensure_data_dir()
    with open(CHARACTERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_rows(rows: list) -> None:
    ensure_data_dir()
    with open(CHARACTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


def load_roster_rows() -> list:
    """供开局校验与引擎共用：与 GET / 一致的数据源（已 normalize）。"""
    return [normalize_character_row(c) for c in _load_rows()]


@router.get("/meta/tag-presets", response_model=List[str])
async def tag_presets():
    """身份标签枚举，供前端筛选、抽卡。"""
    return list(TAG_PRESETS)


@router.get("/", response_model=List[Character])
async def get_characters():
    raw_list = _load_rows()
    return [Character.model_validate(normalize_character_row(c)) for c in raw_list]


@router.post("/")
async def add_character(char: Character):
    chars = [normalize_character_row(c) for c in _load_rows()]

    if any(c["name"] == char.name for c in chars):
        raise HTTPException(status_code=400, detail="该姓名已在名册中")

    payload = char.model_dump(exclude_none=True)
    if "tags" not in payload or not payload["tags"]:
        payload["tags"] = ["群雄"]
    chars.append(normalize_character_row(payload))
    _save_rows(chars)
    return {"status": "success"}


@router.post("/draw")
async def draw_random(body: RandomDrawRequest):
    """随机抽卡入册；同名跳过，多轮抽取直至凑满或池用尽。"""
    chars = [normalize_character_row(c) for c in _load_rows()]
    existing = {c["name"] for c in chars}
    added: list = []
    want = max(1, min(5, int(body.count)))
    for _ in range(40):
        if len(added) >= want:
            break
        batch = draw_entries(want - len(added) + 6, body.tags)
        progressed = False
        for entry in batch:
            if entry["name"] in existing:
                continue
            row = normalize_character_row(entry)
            chars.append(row)
            existing.add(row["name"])
            added.append(row)
            progressed = True
            if len(added) >= want:
                break
        if not progressed:
            break
    _save_rows(chars)
    return {
        "status": "success",
        "added": [Character.model_validate(r) for r in added],
    }


@router.delete("/entry/{name}")
async def retire_character(name: str):
    """群英名册淘汰（移出 JSON，下局不再上场）。"""
    chars = [normalize_character_row(c) for c in _load_rows()]
    new_chars = [c for c in chars if c["name"] != name]
    if len(new_chars) == len(chars):
        raise HTTPException(status_code=404, detail="名册中无此人")
    _save_rows(new_chars)
    return {"status": "success", "removed": name}
