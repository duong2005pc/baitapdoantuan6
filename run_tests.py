#!/usr/bin/env python3
"""Chạy bộ câu hỏi kiểm thử Tuần 6 qua API thật của Backend (/api/chat hoặc /api/chat/stream).

- Chỉ gọi API Backend (GET /api/health, POST /api/chat[/stream]); không ghi/xóa CSDL.
- Chỉ dùng thư viện chuẩn của Python 3.9+; không cần cài thêm gói nào.
- Công cụ KHÔNG tự bịa kết quả: mọi số liệu "thực tế" lấy từ phản hồi của Backend.
"""
import argparse, csv, json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- gọi API
def http_json(url, payload=None, timeout=30):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except ValueError:
            return e.code, {"raw": body[:500]}


def call_chat(base, case, timeout):
    payload = {"question": case["question"]}
    if case.get("history"):
        payload["history"] = case["history"]
    t0 = time.time()
    try:
        status, body = http_json(base + "/api/chat", payload, timeout)
        return {"http": status, "body": body, "elapsed": round(time.time() - t0, 2), "error": None}
    except Exception as ex:  # mất kết nối, timeout phía client...
        return {"http": None, "body": None, "elapsed": round(time.time() - t0, 2), "error": f"{type(ex).__name__}: {ex}"}


def call_stream(base, case, timeout):
    payload = {"question": case["question"]}
    if case.get("history"):
        payload["history"] = case["history"]
    req = urllib.request.Request(base + "/api/chat/stream", data=json.dumps(payload).encode("utf-8"),
                                 method="POST", headers={"Content-Type": "application/json"})
    t0 = time.time()
    first_token = None
    tokens, events = [], []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            http = r.status
            for raw in r:
                line = raw.decode("utf-8").strip()
                if not line:
                    continue
                evt = json.loads(line)
                events.append(evt)
                if evt.get("type") == "token":
                    if first_token is None:
                        first_token = round(time.time() - t0, 2)
                    tokens.append(evt.get("content", ""))
        final = next((e for e in reversed(events) if e.get("type") in ("done", "error")), None)
        body = final.get("result") if final else None
        err = None if final else "Luồng stream kết thúc mà không có dòng 'done' hoặc 'error'"
        if final and final.get("type") == "error":
            err = "Backend báo lỗi giữa luồng stream"
        return {"http": http, "body": body, "elapsed": round(time.time() - t0, 2), "error": err,
                "first_token": first_token, "token_count": len(tokens), "streamed_text": "".join(tokens)}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            body = json.loads(raw)
        except ValueError:
            body = {"raw": raw[:500]}
        return {"http": e.code, "body": body, "elapsed": round(time.time() - t0, 2), "error": None,
                "first_token": None, "token_count": 0, "streamed_text": ""}
    except Exception as ex:
        return {"http": None, "body": None, "elapsed": round(time.time() - t0, 2),
                "error": f"{type(ex).__name__}: {ex}", "first_token": first_token,
                "token_count": len(tokens), "streamed_text": "".join(tokens)}


# ---------------------------------------------------------------- phân tích dữ liệu
NUM = re.compile(r"\d{1,3}(?:\.\d{3})+|\d+")


def to_int(s):
    return int(s.replace(".", ""))


def parse_fine_text(text):
    """'4.000.000 - 6.000.000 đồng; Đến 500.000 đồng' -> {(4000000,6000000),(None,500000)}"""
    out = set()
    if not text:
        return out
    for seg in re.split(r";", text):
        nums = [to_int(n) for n in NUM.findall(seg)]
        low = seg.lower()
        if len(nums) >= 2:
            out.add((nums[0], nums[1]))
        elif len(nums) == 1:
            if "đến" in low and "từ" not in low:
                out.add((None, nums[0]))
            elif "từ" in low and "đến" not in low:
                out.add((nums[0], None))
            else:
                out.add((nums[0], nums[0]))
    return out


def parse_ints(text):
    return {int(n) for n in re.findall(r"\d+", text)} if text else set()


def fmt_ranges(rs):
    def one(r):
        a, b = r
        return f"{a:,}".replace(",", ".") + (f"–{b:,}".replace(",", ".") if b != a else "")
    return "; ".join(one(tuple(r)) for r in rs) if rs else "—"


def citation_text(cits):
    parts = []
    for c in cits or []:
        parts.append(" ".join(str(c.get(k) or "") for k in ("document", "article", "clause", "point")))
    return " | ".join(parts)


def check(case, resp):
    """Trả về (verdict, findings). findings = [(mã, mức, mô tả)]"""
    F = []
    body = resp["body"]
    if resp["error"] and not body:
        return "ERROR", [("CONNECTION", "FAIL", resp["error"])]
    if resp["http"] and resp["http"] >= 400 and body and body.get("status") == "error":
        F.append(("HTTP_ERROR", "FAIL", f"HTTP {resp['http']}: {body.get('answer')}"))
        return "ERROR", F
    if resp["error"]:
        F.append(("STREAM", "FAIL", resp["error"]))
    if not body:
        return "ERROR", F or [("NO_BODY", "FAIL", "Không có nội dung phản hồi")]
    status = body.get("status")
    exp_status = case.get("expected_status") or ["answered"]
    if status == "error":
        F.append(("BACKEND_ERROR", "FAIL", f"Backend trả lỗi: {body.get('answer')}"))
        return "ERROR", F
    if status not in exp_status:
        code = "REFUSED_BUT_EXPECTED_ANSWER" if status in ("refused", "need_clarification") and "answered" in exp_status else "STATUS"
        F.append((code, "FAIL", f"status thực tế '{status}', kỳ vọng {exp_status}"))
    fine_text = body.get("fine_text")
    answer = body.get("answer") or ""
    additional = body.get("additional_penalty")
    haystack = " ".join([answer, fine_text or "", additional or ""]).lower()

    if status == "answered":
        # vehicle_type
        ev = case.get("vehicle_type")
        if ev not in (None, "unchecked") and body.get("vehicle_type") != ev:
            F.append(("VEHICLE", "WARN", f"vehicle_type thực tế '{body.get('vehicle_type')}', kỳ vọng '{ev}'"))
        # fine
        ef = case.get("expected_fine")
        if ef != "unchecked":
            actual = parse_fine_text(fine_text)
            if ef is None:
                if actual:
                    F.append(("FINE_UNEXPECTED", "FAIL", f"Không kỳ vọng số tiền nhưng fine_text = '{fine_text}'"))
            else:
                expected = {(a, b) for a, b in ef}
                if actual == expected:
                    pass
                elif expected <= actual:
                    F.append(("FINE_EXTRA", "WARN", f"fine_text '{fine_text}' có thêm mức ngoài kỳ vọng {fmt_ranges(ef)}"))
                else:
                    F.append(("FINE_MISMATCH", "FAIL", f"fine_text '{fine_text}', kỳ vọng {fmt_ranges(ef)}"))
        for bad in case.get("must_not_contain_fine", []):
            if bad in (fine_text or ""):
                F.append(("FINE_FORBIDDEN", "FAIL", f"fine_text chứa '{bad}' (mức không còn hiệu lực/sai)"))
        # points
        ep = case.get("expected_points")
        if ep != "unchecked":
            pts = parse_ints(body.get("points_deducted"))
            if ep is None:
                if pts - {0}:
                    F.append(("POINTS_MISMATCH", "FAIL", f"Không kỳ vọng trừ điểm nhưng points_deducted = '{body.get('points_deducted')}'"))
            elif pts != {ep}:
                if ep in pts:
                    F.append(("POINTS_EXTRA", "WARN", f"points_deducted '{body.get('points_deducted')}' có thêm giá trị ngoài {ep}"))
                else:
                    F.append(("POINTS_MISMATCH", "FAIL", f"points_deducted '{body.get('points_deducted')}', kỳ vọng {ep}"))
        # additional
        ea = case.get("expected_additional")
        if ea != "unchecked":
            if ea is None:
                if additional:
                    F.append(("ADDITIONAL_UNEXPECTED", "WARN", f"additional_penalty = '{additional}', kỳ vọng không có"))
            else:
                low = (additional or "").lower()
                miss = [x for x in ea if x.lower() not in low]
                if miss:
                    F.append(("ADDITIONAL_MISMATCH", "FAIL", f"additional_penalty '{additional}' thiếu {miss}"))
        # citations: số Điều
        arts = case.get("expected_article_numbers") or []
        if arts:
            got = set()
            for c in body.get("citations") or []:
                got |= parse_ints(c.get("article"))
            if not got & set(arts):
                F.append(("LEGAL_BASIS", "FAIL", f"Căn cứ trích dẫn '{citation_text(body.get('citations'))}' không có Điều {arts}"))
        # nội dung
        anys = case.get("must_contain_any")
        if anys and not any(x.lower() in haystack for x in anys):
            F.append(("TEXT_MISSING", "FAIL", f"Câu trả lời không nhắc tới {anys}"))
    for bad in case.get("must_not_contain", []):
        if bad.lower() in haystack:
            F.append(("TEXT_FORBIDDEN", "FAIL", f"Câu trả lời chứa nội dung không được phép: '{bad}'"))

    if any(f[1] == "FAIL" for f in F):
        return "FAIL", F
    if F:
        return "WARN", F
    return "PASS", F


# ---------------------------------------------------------------- phân loại lỗi gợi ý
def suggest(code, answer):
    a = (answer or "").lower()
    if code in ("FINE_MISMATCH", "FINE_EXTRA", "FINE_UNEXPECTED", "FINE_FORBIDDEN", "POINTS_MISMATCH", "POINTS_EXTRA", "ADDITIONAL_MISMATCH", "ADDITIONAL_UNEXPECTED"):
        return ("Sai số liệu", "Cao" if code.endswith(("MISMATCH", "FORBIDDEN", "UNEXPECTED")) and not code.startswith("ADDITIONAL_UNEXPECTED") else "Trung bình",
                "Dự kiến: truy xuất nhầm dòng mức phạt (chấm điểm từ khóa) hoặc dữ liệu trong CSDL khác với kỳ vọng. Cần Data đối chiếu bảng MUC_PHAT.",
                "Đối chiếu dòng dữ liệu tương ứng trong SQL Server; nếu dữ liệu đúng thì chỉnh QueryAnalyzer/PenaltyRepository.SearchAsync (Backend).")
    if code == "LEGAL_BASIS":
        return ("Sai căn cứ pháp lý", "Cao", "Dự kiến: dữ liệu DIEU_KHOAN gắn sai hoặc truy xuất nhầm hành vi.", "Data kiểm tra liên kết MaDieuKhoan; Backend kiểm tra truy xuất.")
    if code == "REFUSED_BUT_EXPECTED_ANSWER":
        return ("Lỗi CSDL / truy xuất", "Cao", "Dự kiến: CSDL chưa có dòng dữ liệu cho câu hỏi này, hoặc cách tách từ khóa của Backend không khớp.",
                "Data kiểm tra xem có dữ liệu chưa (bổ sung nếu thiếu); nếu có thì Backend sửa tách từ/chấm điểm.")
    if code in ("TEXT_MISSING", "TEXT_FORBIDDEN"):
        return ("Sai diễn đạt", "Trung bình", "Dự kiến: mô hình Ollama diễn đạt chưa đúng yêu cầu hoặc prompt cần chỉnh.", "AI chỉnh system prompt; kiểm tra lại câu trả lời.")
    if code == "STATUS":
        return ("Lỗi Backend", "Trung bình", "Dự kiến: QueryAnalyzer phân loại sai (từ chối / hỏi lại / trả lời).", "Backend kiểm tra QueryAnalyzer.")
    if code in ("BACKEND_ERROR", "HTTP_ERROR", "CONNECTION", "STREAM", "NO_BODY"):
        if any(k in a for k in ("ollama", "mô hình ai", "máy chủ ai")):
            return ("Lỗi Ollama", "Cao", "Dự kiến: Ollama chưa chạy / chưa tải model / quá thời gian chờ.", "Kiểm tra `ollama list`, OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS.")
        if any(k in a for k in ("cơ sở dữ liệu", "truy vấn dữ liệu")):
            return ("Lỗi CSDL", "Cao", "Dự kiến: SQL Server chưa chạy hoặc DB_CONNECTION_STRING sai.", "Kiểm tra SQL Server và .env.")
        return ("Lỗi Backend", "Cao", "Dự kiến: Backend chưa chạy hoặc lỗi chưa rõ; xem log Backend.", "Xem log của `dotnet run`.")
    if code == "VEHICLE":
        return ("Sai số liệu", "Thấp", "Dự kiến: nhận diện loại phương tiện chưa như kỳ vọng.", "Backend kiểm tra QueryAnalyzer.VehicleRules.")
    return ("Khác", "Trung bình", "Cần phân tích thêm.", "Cần phân tích thêm.")


# ---------------------------------------------------------------- báo cáo
def md_cell(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ")


def write_reports(results, out_prefix, meta):
    json.dump({"meta": meta, "results": results}, open(out_prefix + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open(out_prefix + ".csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "nhóm", "câu hỏi", "kết quả", "cần xem bằng mắt", "http", "status", "fine_text", "points_deducted",
                    "additional_penalty", "căn cứ", "thời gian (s)", "token đầu (s)", "phát hiện", "câu trả lời"])
        for r in results:
            b = r["response"].get("body") or {}
            w.writerow([r["id"], r["group"], r["question"], r["verdict"], "X" if r["manual_review"] else "", r["response"].get("http"),
                        b.get("status"), b.get("fine_text"), b.get("points_deducted"), b.get("additional_penalty"),
                        citation_text(b.get("citations")), r["response"].get("elapsed"), r["response"].get("first_token"),
                        " ; ".join(f"[{c}] {m}" for c, _, m in r["findings"]), b.get("answer") or r["response"].get("error")])
    cnt = {k: sum(1 for r in results if r["verdict"] == k) for k in ("PASS", "WARN", "FAIL", "ERROR")}
    times = [r["response"]["elapsed"] for r in results if r["response"].get("elapsed") is not None]
    lines = [f"# Kết quả chạy bộ kiểm thử – {meta['started']}", "",
             f"- Chế độ: `{meta['mode']}` | Backend: `{meta['base_url']}` | Số câu: {len(results)}",
             f"- Trạng thái /api/health lúc bắt đầu: `{json.dumps(meta['health'], ensure_ascii=False)}`",
             f"- **PASS {cnt['PASS']} | WARN {cnt['WARN']} | FAIL {cnt['FAIL']} | ERROR {cnt['ERROR']}**",
             f"- Thời gian phản hồi: trung bình {sum(times)/len(times):.1f}s, lớn nhất {max(times):.1f}s" if times else "",
             "- 'PASS' chỉ nghĩa là các trường kiểm tự động khớp kỳ vọng; câu đánh dấu 'cần xem bằng mắt' vẫn phải đọc câu trả lời.", "",
             "| ID | Nhóm | Kết quả | Xem tay | Status | fine_text | Điểm trừ | Thời gian | Phát hiện |", "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        b = r["response"].get("body") or {}
        lines.append("| " + " | ".join(md_cell(x) for x in [r["id"], r["group"], r["verdict"], "X" if r["manual_review"] else "", b.get("status"),
                     b.get("fine_text"), b.get("points_deducted"), r["response"].get("elapsed"),
                     " ; ".join(f"[{c}] {m}" for c, _, m in r["findings"])]) + " |")
    bad = [r for r in results if r["verdict"] in ("FAIL", "WARN", "ERROR")]
    lines += ["", "## Bản nháp ghi nhận lỗi (tự sinh – cần người xác nhận)", "",
              "Loại lỗi, mức độ và nguyên nhân bên dưới chỉ là GỢI Ý theo mã phát hiện. Chép vào `ERROR_LOG.md` sau khi đã kiểm chứng; "
              "cột trạng thái luôn là 'Mới' vì chưa có lần kiểm thử lại.", "",
              "| Mã lỗi | Câu | Kết quả mong đợi | Kết quả thực tế | Loại lỗi (gợi ý) | Mức độ (gợi ý) | Nguyên nhân dự kiến | Hướng khắc phục | Trạng thái |",
              "|---|---|---|---|---|---|---|---|---|"]
    n = 0
    for r in bad:
        b = r["response"].get("body") or {}
        for code, sev, msg in r["findings"]:
            n += 1
            typ, level, cause, fix = suggest(code, (b.get("answer") or r["response"].get("error")))
            lines.append("| " + " | ".join(md_cell(x) for x in [f"E-{n:03d}", f"{r['id']}: {r['question']}", r["expected_text"], msg,
                         typ, level, cause, fix, "Mới – chưa xử lý"]) + " |")
    if n == 0:
        lines.append("| — | Không có phát hiện nào | | | | | | | |")
    open(out_prefix + ".md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return cnt


def expected_text(case):
    parts = [f"status {'/'.join(case.get('expected_status') or ['answered'])}"]
    ef = case.get("expected_fine")
    if ef not in (None, "unchecked"):
        parts.append("phạt " + fmt_ranges(ef))
    ep = case.get("expected_points")
    if ep not in (None, "unchecked"):
        parts.append(f"trừ {ep} điểm")
    if ep is None and case.get("expected_fine") not in (None, "unchecked"):
        parts.append("không trừ điểm")
    if case.get("must_contain_any"):
        parts.append("nhắc " + "/".join(case["must_contain_any"]))
    return "; ".join(parts)


def do_compare(before_path, after_path):
    b = {r["id"]: r for r in json.load(open(before_path, encoding="utf-8"))["results"]}
    a = {r["id"]: r for r in json.load(open(after_path, encoding="utf-8"))["results"]}
    rank = {"PASS": 0, "WARN": 1, "FAIL": 2, "ERROR": 2}
    fixed, regress, still, same_ok, new = [], [], [], [], []
    for i, ra in a.items():
        rb = b.get(i)
        if rb is None:
            new.append(i); continue
        if rb["verdict"] in ("FAIL", "ERROR", "WARN") and ra["verdict"] == "PASS":
            fixed.append(i)
        elif rb["verdict"] == "PASS" and ra["verdict"] != "PASS":
            regress.append(i)
        elif ra["verdict"] != "PASS":
            still.append(i)
        else:
            same_ok.append(i)
    print(f"Trước: {before_path}\nSau:   {after_path}\n")
    print(f"Đã hết lỗi ({len(fixed)}): {', '.join(fixed) or '—'}")
    print(f"Còn tồn tại ({len(still)}): {', '.join(still) or '—'}")
    print(f"PHÁT SINH MỚI / hồi quy ({len(regress)}): {', '.join(regress) or '—'}")
    print(f"Vẫn đạt ({len(same_ok)}), câu mới thêm ({len(new)}): {', '.join(new) or '—'}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Chạy bộ kiểm thử Chatbot Luật Giao thông qua API Backend thật")
    ap.add_argument("--base-url", default="http://localhost:5203")
    ap.add_argument("--mode", choices=["chat", "stream"], default="chat", help="chat = /api/chat, stream = /api/chat/stream")
    ap.add_argument("--questions", default=os.path.join(HERE, "test_questions.json"))
    ap.add_argument("--only", help="Chỉ chạy các mã câu, ví dụ QA-05,QA-17")
    ap.add_argument("--timeout", type=int, default=200, help="Giây chờ mỗi câu (nên >= OLLAMA_TIMEOUT_SECONDS)")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "results"))
    ap.add_argument("--label", default="", help="Nhãn đặt tên file kết quả, ví dụ truoc-sua / sau-sua")
    ap.add_argument("--skip-health", action="store_true", help="Bỏ qua bước kiểm tra /api/health")
    ap.add_argument("--compare", nargs=2, metavar=("TRUOC.json", "SAU.json"), help="So sánh hai lần chạy rồi thoát")
    args = ap.parse_args()

    if args.compare:
        do_compare(*args.compare); return 0

    base = args.base_url.rstrip("/")
    cases = json.load(open(args.questions, encoding="utf-8"))["cases"]
    if args.only:
        want = {x.strip().upper() for x in args.only.split(",")}
        cases = [c for c in cases if c["id"].upper() in want]
    if not cases:
        print("Không có câu hỏi nào để chạy."); return 2

    health = {"skipped": True}
    if not args.skip_health:
        try:
            st, health = http_json(base + "/api/health", None, 15)
        except Exception as ex:
            print(f"KHÔNG kết nối được Backend tại {base}: {ex}\nHãy chạy Backend (dotnet run) rồi thử lại.")
            return 2
        print("Health:", json.dumps(health, ensure_ascii=False))
        if st != 200 or health.get("database") != "connected":
            print("SQL Server chưa kết nối -> dừng để tránh ghi nhận lỗi giả. Sửa DB_CONNECTION_STRING / bật SQL Server.")
            return 2
        if health.get("ollama") != "connected":
            print(f"CẢNH BÁO: ollama = '{health.get('ollama')}'. Các câu cần Ollama sẽ lỗi (chạy `ollama list` / `ollama pull <model>`).")

    started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results = []
    for i, case in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {case['id']} {case['question']}", flush=True)
        resp = (call_stream if args.mode == "stream" else call_chat)(base, case, args.timeout)
        verdict, findings = check(case, resp)
        print(f"    -> {verdict} ({resp['elapsed']}s)" + "".join(f"\n       [{c}] {m}" for c, _, m in findings), flush=True)
        results.append({"id": case["id"], "group": case.get("group", ""), "question": case["question"],
                        "manual_review": bool(case.get("manual_review")), "expected_text": expected_text(case),
                        "verdict": verdict, "findings": findings, "response": resp})

    os.makedirs(args.out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    label = f"_{args.label}" if args.label else ""
    prefix = os.path.join(args.out_dir, f"ketqua_{args.mode}{label}_{stamp}")
    meta = {"started": started, "mode": args.mode, "base_url": base, "health": health}
    cnt = write_reports(results, prefix, meta)
    print(f"\nPASS {cnt['PASS']} | WARN {cnt['WARN']} | FAIL {cnt['FAIL']} | ERROR {cnt['ERROR']}")
    print(f"Đã ghi: {prefix}.md / .csv / .json")
    return 0 if cnt["FAIL"] + cnt["ERROR"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
