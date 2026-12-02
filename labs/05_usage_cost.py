"""05 usage 与计费：把响应里的 usage 拆开，算一次请求到底花了多少钱。

usage 里这几个字段值得单独看：
  prompt_tokens            输入 token 总数
  completion_tokens        输出 token 总数（含思考的 token）
  completion_tokens_details.reasoning_tokens   其中属于「思考」的有多少
  prompt_cache_hit_tokens  命中缓存的输入 token（便宜 50 倍）
  prompt_cache_miss_tokens 没命中的输入 token（正常价）

顺带验证缓存：同一段长 system prompt 连发两次，第二次的 hit 应该 > 0。

跑法：python 05_usage_cost.py
"""
from datetime import datetime, timezone

from _env import MODEL, cost_usd, get_client, is_peak, usage_dict, save_json

client = get_client()
NOW = datetime.now(timezone.utc)
print(f"当前 UTC 时间: {NOW:%Y-%m-%d %H:%M}  高峰时段: {is_peak(NOW)}")

# 一段够长的 system prompt，用来触发缓存
LONG_SYSTEM = ("你是一个资深的咖啡师，回答必须专业、简洁。" * 60)
QUESTION = "手冲咖啡的水温应该控制在多少度？一句话回答。"


def call(label, messages, **kw):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=120,
        extra_body={"thinking": {"type": "disabled"}},
        **kw,
    )
    u = usage_dict(resp.usage)
    c = cost_usd(MODEL, u, NOW)
    print(f"\n----- {label} -----")
    print(f"回复: {resp.choices[0].message.content}")
    print(f"usage: prompt={u.get('prompt_tokens')} completion={u.get('completion_tokens')} "
          f"cache_hit={u.get('prompt_cache_hit_tokens')} cache_miss={u.get('prompt_cache_miss_tokens')}")
    print(f"费用: 命中输入 ${c['usd_in_hit']:.8f} + 未命中输入 ${c['usd_in_miss']:.8f} "
          f"+ 输出 ${c['usd_out']:.8f} = ${c['usd_total']:.8f}")
    return {"label": label, "usage": u, "cost": c, "text": resp.choices[0].message.content}


long_msgs = [
    {"role": "system", "content": LONG_SYSTEM},
    {"role": "user", "content": QUESTION},
]
short_msgs = [{"role": "user", "content": QUESTION}]

runs = [
    call("A. 长 system prompt，第一次（预期 cache_miss）", long_msgs),
    call("B. 完全相同的请求，第二次（预期 cache_hit）", long_msgs),
    call("C. 同样的问句但没有长 system prompt（对比总量）", short_msgs),
]

print("\n########## 汇总 ##########")
print(f"{'项目':<8}{'输入':>7}{'其中命中':>10}{'输出':>7}{'费用(USD)':>14}")
for r in runs:
    u, c = r["usage"], r["cost"]
    print(f"{r['label'][:2]:<8}{u.get('prompt_tokens'):>7}{u.get('prompt_cache_hit_tokens'):>10}"
          f"{u.get('completion_tokens'):>7}{c['usd_total']:>14.8f}")

total = sum(r["cost"]["usd_total"] for r in runs)
print(f"\n三次合计 ${total:.8f}")
print("换算成人民币约 %.4f 元（按 1 USD ≈ 7.1 CNY 粗算）" % (total * 7.1))

save_json("05_usage_cost.json", {"at": NOW.isoformat(), "peak": is_peak(NOW),
                                 "runs": runs, "total_usd": round(total, 8)})
print("已保存 results/05_usage_cost.json")
