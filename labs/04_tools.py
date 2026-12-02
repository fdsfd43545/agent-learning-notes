"""04 tool use（function calling）：定义 2 个工具，让模型自己决定调用。

设计了一个「必须两个工具都用上」的任务：
  问：杭州明天天气怎么样？顺手把温度换成华氏度。
  → 模型得先 get_weather 拿摄氏温度，再 celsius_to_fahrenheit 换算，最后整合成一句话。

重点观察（也是这轮最容易踩的坑）：
  思考模式 + 带 tools 时，reasoning_content 必须原样回传，否则接口会 400。
  所以下面直接 `messages.append(resp.choices[0].message)`，而不是自己拼 content。

跑法：python 04_tools.py
"""
import json
from datetime import date, timedelta

from _env import MODEL, get_client, usage_dict, save_json

client = get_client()

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询某个城市某一天的天气。返回天气现象和摄氏温度区间。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "城市名，例如 杭州"},
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD"},
                },
                "required": ["location", "date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "celsius_to_fahrenheit",
            "description": "把摄氏温度换算成华氏温度。",
            "parameters": {
                "type": "object",
                "properties": {
                    "celsius": {"type": "number", "description": "摄氏温度，单位 °C"},
                },
                "required": ["celsius"],
            },
        },
    },
]


# ---- 工具的真实实现（这里用假数据，重点是接口形态）----
def get_weather(location: str, date_str: str) -> str:
    return f"{location} {date_str}：多云，7~13°C，东北风 2 级"


def celsius_to_fahrenheit(celsius: float) -> str:
    return f"{celsius:.1f}°C = {celsius * 9 / 5 + 32:.1f}°F"


IMPL = {"get_weather": get_weather, "celsius_to_fahrenheit": celsius_to_fahrenheit}
NAME_MAP = {"date": "date_str"}

tomorrow = (date.today() + timedelta(days=1)).isoformat()
messages = [{"role": "user", "content": f"杭州明天（{tomorrow}）天气怎么样？顺便把温度换成华氏度告诉我。"}]

trace = []
usages = []
MAX_TURNS = 6

for turn in range(1, MAX_TURNS + 1):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
    )
    usages.append(usage_dict(resp.usage))
    msg = resp.choices[0].message
    messages.append(msg)  # 原样回传，reasoning_content 一并带上

    reasoning = getattr(msg, "reasoning_content", None)
    print(f"\n########## 第 {turn} 轮 ##########")
    if reasoning:
        print(f"[思考] {reasoning.strip()[:400]}")
    if msg.content:
        print(f"[正文] {msg.content}")
    if not msg.tool_calls:
        trace.append({"turn": turn, "reasoning": reasoning, "content": msg.content, "tool_calls": []})
        print("\n模型不再调用工具，循环结束。")
        break

    step = {"turn": turn, "reasoning": reasoning, "content": msg.content, "tool_calls": [], "results": []}
    for tc in msg.tool_calls:
        args = json.loads(tc.function.arguments)
        print(f"[调用] {tc.function.name}({json.dumps(args, ensure_ascii=False)})  id={tc.id}")
        kwargs = {NAME_MAP.get(k, k): v for k, v in args.items()}
        result = IMPL[tc.function.name](**kwargs)
        print(f"[返回] {result}")
        messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
        step["tool_calls"].append({"name": tc.function.name, "arguments": args, "id": tc.id})
        step["results"].append(result)
    trace.append(step)
else:
    print("\n达到最大轮数仍未结束（异常）")

print("\n########## 汇总 ##########")
called = [c["name"] for s in trace for c in s.get("tool_calls", [])]
print("调用过的工具:", called)
print("调用次数:", len(called))
print("最终回答:", trace[-1]["content"])

save_json("04_tools.json", {
    "question": messages[0]["content"],
    "tools": [t["function"]["name"] for t in TOOLS],
    "trace": trace,
    "called": called,
    "final_answer": trace[-1]["content"],
    "usages": usages,
})
print("已保存 results/04_tools.json")
