"""公共环境：读 API Key、建 client、算钱。

Key 来源优先级：环境变量 DEEPSEEK_API_KEY > ~/.dsh/.credentials.yaml
价格来源：https://api-docs.deepseek.com/quick_start/pricing （2026-12 查）
注意：价格是每 1M token 的美元价，高峰时段是低谷的 2 倍。
"""
import os
import re
import json
import pathlib
from datetime import datetime, timezone

from openai import OpenAI

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-flash"        # 便宜，先用它做实验
MODEL_PRO = "deepseek-v4-pro"   # 只在需要对照时用
RESULTS = pathlib.Path(__file__).parent / "results"


def load_api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        return key.strip()
    cred = pathlib.Path.home() / ".dsh" / ".credentials.yaml"
    if cred.exists():
        m = re.search(r"(?m)^\s*DEEPSEEK_API_KEY\s*:\s*(\S+)", cred.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    raise RuntimeError("找不到 DEEPSEEK_API_KEY：既没有环境变量，也没有 ~/.dsh/.credentials.yaml")


def get_client() -> OpenAI:
    return OpenAI(api_key=load_api_key(), base_url=BASE_URL)


# ---- 计费 ----
# 每 1M token 的低谷价（USD）。高峰价 = 低谷价 × 2。
PRICES = {
    "deepseek-flash":  {"in_hit": 0.003, "in_miss": 0.15, "out": 0.60},
    "deepseek-v4-pro": {"in_hit": 0.022, "in_miss": 0.66, "out": 1.98},
}


def is_peak(dt: datetime | None = None) -> bool:
    """高峰：UTC 周一至周五 01:00-04:00 与 06:00-10:00（中国节假日除外，这里不处理）。"""
    dt = dt or datetime.now(timezone.utc)
    if dt.weekday() >= 5:  # 周六周日
        return False
    h = dt.hour
    return (1 <= h < 4) or (6 <= h < 10)


def usage_dict(usage) -> dict:
    """把 SDK 的 usage 对象拍平成 dict，未知字段也保留（DeepSeek 有额外的缓存字段）。"""
    if usage is None:
        return {}
    return json.loads(usage.model_dump_json())


def cost_usd(model: str, usage: dict, dt: datetime | None = None) -> dict:
    """按 usage 算单次费用。返回明细，方便直接抄进笔记。"""
    dt = dt or datetime.now(timezone.utc)
    p = PRICES[model]
    mult = 2.0 if is_peak(dt) else 1.0

    hit = usage.get("prompt_cache_hit_tokens", 0) or 0
    miss = usage.get("prompt_cache_miss_tokens")
    if miss is None:
        miss = (usage.get("prompt_tokens", 0) or 0) - hit
    out = usage.get("completion_tokens", 0) or 0

    c_in_hit = hit / 1e6 * p["in_hit"] * mult
    c_in_miss = miss / 1e6 * p["in_miss"] * mult
    c_out = out / 1e6 * p["out"] * mult
    return {
        "model": model,
        "peak": bool(mult > 1),
        "cache_hit_tokens": hit,
        "cache_miss_tokens": miss,
        "completion_tokens": out,
        "usd_in_hit": round(c_in_hit, 8),
        "usd_in_miss": round(c_in_miss, 8),
        "usd_out": round(c_out, 8),
        "usd_total": round(c_in_hit + c_in_miss + c_out, 8),
    }


def save_json(name: str, obj) -> pathlib.Path:
    RESULTS.mkdir(exist_ok=True)
    p = RESULTS / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return p
