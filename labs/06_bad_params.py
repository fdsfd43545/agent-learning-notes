"""06 故意传非法参数：看清「谁在拒你」。

一共 4 种错法，分层记录：
  1. temperature=3.0      超出 0~2 的范围 → 服务端 400
  2. max_tokens=-1        负数             → 服务端 400
  3. model="deepseek-xxx" 模型不存在       → 服务端 404 或 400
  4. 未知字段 foo="bar"    SDK 会先拦；用 extra_body 绕过 SDK 打到服务端，看服务端反应

分清两件事很重要：
  SDK 的 TypeError 是本地校验（请求根本没发出去，不花钱）；
  APIError 的 status_code 才是服务端拒绝（请求发出去了，被退回）。

跑法：python 06_bad_params.py
"""
import json

import openai

from _env import MODEL, get_client, save_json

client = get_client()
msg = [{"role": "user", "content": "你好"}]
results = []


def attempt(label, **kw):
    print(f"\n########## {label} ##########")
    print("参数:", json.dumps(kw, ensure_ascii=False, default=str))
    args = {"model": MODEL, "messages": kw.pop("messages", msg), **kw}
    try:
        resp = client.chat.completions.create(**args)
        print("居然成功了:", resp.choices[0].message.content[:80])
        results.append({"label": label, "kind": "success", "params": kw})
    except TypeError as e:
        print("本地就被拦（请求没发出去，不花钱）: TypeError")
        print("  ", e)
        results.append({"label": label, "kind": "TypeError", "params": kw, "message": str(e)})
    except openai.APIStatusError as e:
        body = e.response.text
        print(f"服务端拒绝: HTTP {e.status_code}  {e.__class__.__name__}")
        print("   响应体:", body[:500])
        results.append({"label": label, "kind": "APIStatusError", "params": kw,
                        "status": e.status_code, "body": body[:1000]})
    except openai.APIError as e:
        print(f"其他 APIError: {e.__class__.__name__}: {e}")
        results.append({"label": label, "kind": type(e).__name__, "params": kw, "message": str(e)})


attempt("1. temperature=3.0（超出 0~2）", temperature=3.0)
attempt("2. max_tokens=-1", max_tokens=-1)
# 第 3 个要换 model，单独发一次
try:
    client.chat.completions.create(model="deepseek-xxx-not-exist", messages=msg)
except openai.APIStatusError as e:
    print(f"\n########## 3. model='deepseek-xxx-not-exist' ##########")
    print(f"服务端拒绝: HTTP {e.status_code}")
    print("   响应体:", e.response.text[:500])
    results.append({"label": "3. 模型名写错", "kind": "APIStatusError",
                    "status": e.status_code, "body": e.response.text[:1000]})
except Exception as e:
    print(f"\n########## 3. 模型名写错 ##########\n{type(e).__name__}: {e}")
    results.append({"label": "3. 模型名写错", "kind": type(e).__name__, "message": str(e)})

attempt("4a. 未知顶层字段（走 SDK 形参）", foo="bar")
attempt("4b. 未知字段（用 extra_body 绕过 SDK，打到服务端）", extra_body={"foo": "bar"})
attempt("5. messages 里塞个不存在的 role", messages=[{"role": "wizard", "content": "hi"}])


print("\n########## 汇总 ##########")
for r in results:
    detail = r.get("status") or r.get("kind")
    print(f"- {r['label']:<40} → {detail}")

save_json("06_bad_params.json", {"results": results})
print("\n已保存 results/06_bad_params.json")
