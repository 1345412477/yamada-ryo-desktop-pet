import json, os
p = os.path.expanduser("~/.yamada_pet_config.json")
d = json.load(open(p, encoding="utf-8"))
llm = d.setdefault("llm", {})
old = llm.get("model")
llm["model"] = "deepseek-flash"
if (llm.get("base") or "").strip() in ("", "https://api.deepseek.com"):
    llm["base"] = "https://api.deepseek.com/v1"
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("model:", old, "->", llm["model"])
print("base :", llm["base"])
print("on   :", llm.get("on"), "key set:", bool(llm.get("key")))
