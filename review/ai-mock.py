import json, sys, http.server, itertools, time
N = itertools.count()
def sse(w, ev, data): w.write(f"event: {ev}\ndata: {json.dumps(data)}\n\n".encode()); w.flush()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        open("/tmp/ai-mock-req.json", "a").write(json.dumps({k: (v if k != "system" else "[system %d chars]" % sum(len(b["text"]) for b in v)) for k, v in body.items() if k not in ("tools",)}, ensure_ascii=False)[:3000] + "\n---\n")
        last = body["messages"][-1]
        first_q = next((b.get("text", "") for m in reversed(body["messages"]) if m["role"] == "user" for b in (m["content"] if isinstance(m["content"], list) else []) if b.get("type") == "text"), "")
        if "помилка" in first_q:   # the error path of the page
            self.send_response(500); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"type": "error", "error": {"type": "api_error", "message": "mock failure"}}).encode()); return
        if "перевантаж" in first_q:   # 529 overloaded
            self.send_response(529); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}).encode()); return
        slow = "повільно" in first_q
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        w = self.wfile
        msg = {"id": "msg_%d" % next(N), "type": "message", "role": "assistant", "model": body["model"], "content": [], "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1200, "output_tokens": 1, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 0}}
        sse(w, "message_start", {"type": "message_start", "message": msg})
        if "тиша" in first_q and not (isinstance(last["content"], list) and any(b.get("type") == "tool_result" for b in last["content"])):
            for _ in range(40): time.sleep(0.5)   # the model thinks in silence (the SDK hides pings): «Зупинити» must still work
        sse(w, "content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": "", "signature": ""}})
        has_result0 = isinstance(last["content"], list) and any(b.get("type") == "tool_result" for b in last["content"])
        if (body.get("thinking") or {}).get("display") == "updates" and not has_result0:   # a progress note before the tool
            sse(w, "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": ""}})
            sse(w, "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "thinking_delta", "thinking": "Перевірю продажі за каналами з початку року."}})
        sse(w, "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": "sig123"}})
        sse(w, "content_block_stop", {"type": "content_block_stop", "index": 0})
        has_result = isinstance(last["content"], list) and any(b.get("type") == "tool_result" for b in last["content"])
        if not has_result:
            sse(w, "content_block_start", {"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}})
            sse(w, "content_block_delta", {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": "Зараз подивлюся продажі за каналами."}})
            sse(w, "content_block_stop", {"type": "content_block_stop", "index": 1})
            sse(w, "content_block_start", {"type": "content_block_start", "index": 2, "content_block": {"type": "tool_use", "id": "toolu_%d" % next(N), "name": "sales_report", "input": {}}})
            for part in ['{"from": "2026-01-01", ', '"to": "2026-12-27", "group_by": ["channel"]}']:
                sse(w, "content_block_delta", {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": part}})
            sse(w, "content_block_stop", {"type": "content_block_stop", "index": 2})
            sse(w, "message_delta", {"type": "message_delta", "delta": {"stop_reason": "tool_use", "stop_sequence": None}, "usage": {"output_tokens": 80}})
        else:
            res = [b for b in last["content"] if b.get("type") == "tool_result"][0]
            rows = json.loads(res["content"])["rows"][:3] if not res.get("is_error") else []
            txt = "**Коротко:** сайт дає найбільше.\n\n| Канал | Сума |\n|---|---|\n" + "".join(f"| {r['channel']} | {r['revenue_uah']:,} грн |\n".replace(",", " ") for r in rows) + "\n1. Перший крок\n2. Другий крок"
            sse(w, "content_block_start", {"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}})
            if slow: txt = txt + "\n\n" + "Довгий текст відповіді. " * 60
            for i in range(0, len(txt), 25):
                if slow: time.sleep(0.15)
                sse(w, "content_block_delta", {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": txt[i:i+25]}})
            sse(w, "content_block_stop", {"type": "content_block_stop", "index": 1})
            sse(w, "message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 300}})
        sse(w, "message_stop", {"type": "message_stop"})
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", 8799), H).serve_forever()
