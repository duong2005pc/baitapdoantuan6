using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

public sealed record QueryAnalysis(string? VehicleCode, string? VehicleName, string? ViolationText, bool NeedsClarification, string? Clarification);

public sealed class QueryAnalyzer
{
    private static readonly string[] OutOfScopeKeywords =
    [
        "tàu hỏa", "tàu hoả", "đường sắt", "xe lửa", "tàu thủy", "tàu thuỷ",
        "đường thủy", "đường thuỷ", "máy bay", "hàng không", "tàu điện"
    ];

    public bool IsOutOfScope(string question)
    {
        var normalized = Normalize(question);
        return OutOfScopeKeywords.Any(keyword =>
            ContainsNormalized(normalized, Normalize(keyword)));
    }

    private static readonly (string Code, string Name, string[] Keywords)[] VehicleRules =
    [
        ("xe_may_chuyen_dung", "Xe máy chuyên dùng", ["xe máy chuyên dùng", "xe công trình", "máy xúc", "xe lu", "xe ủi"]),
        ("xe_dap_dien", "Xe đạp điện", ["xe đạp điện", "xe máy điện", "đạp điện"]),
        ("nguoi_di_bo", "Người đi bộ", ["người đi bộ", "đi bộ"]),
        ("xe_tho_so", "Xe thô sơ", ["xe thô sơ", "xe xích lô", "xích lô", "xe súc vật kéo", "xe kéo"]),
        ("xe_dap", "Xe đạp", ["xe đạp thường", "xe đạp", "đạp xe"]),
        ("xe_may", "Xe máy", ["xe máy", "mô tô", "xe mô tô", "xe gắn máy"]),
        ("o_to", "Ô tô", ["ô tô", "oto", "xe hơi", "xe con", "xe tải"])
    ];

    // Các từ "đệm" thường gặp trong câu hỏi nối tiếp ("Còn ô tô thì sao?"). Nếu sau khi bỏ tên phương tiện
    // mà câu chỉ còn các từ này thì câu không tự nêu hành vi vi phạm -> cần lấy hành vi từ câu trước.
    private static readonly HashSet<string> FollowUpFillers = new(StringComparer.Ordinal)
    {
        "con", "thi", "sao", "the", "nao", "vay", "nhi", "cung", "giong", "khong", "co", "nhu", "la", "bi",
        "phat", "muc", "bao", "nhieu", "va", "hay", "xe", "tren", "doi", "voi", "ap", "dung", "luon", "thoi"
    };

    // previousUserQuestions: các câu hỏi trước đó của người dùng (cũ -> mới), có thể null/rỗng.
    public QueryAnalysis Analyze(string question, IReadOnlyList<string>? previousUserQuestions = null)
    {
        var normalized = Normalize(question);
        var match = VehicleRules.FirstOrDefault(rule => rule.Keywords.Any(k => ContainsNormalized(normalized, Normalize(k))));
        var vehicleCode = match.Code;
        var vehicleName = match.Name;
        var asksGeneral = new[] { "mức phạt", "phạt bao nhiêu", "vi phạm", "lỗi gì", "luật giao thông" }.Any(k => normalized.Contains(Normalize(k)));
        if (vehicleCode is null && !asksGeneral)
            return new(null, null, question.Trim(), true, "Bạn đang hỏi về loại phương tiện nào (xe máy, ô tô, xe đạp điện hoặc loại khác)?");

        var violation = ExtractViolation(question);

        // Câu hỏi nối tiếp (US5): có nêu phương tiện nhưng không nêu hành vi -> dùng hành vi của câu hỏi trước.
        if (vehicleCode is not null && IsFollowUp(violation))
        {
            var previous = FindPreviousViolation(previousUserQuestions);
            if (previous is null)
                return new(vehicleCode, vehicleName, null, true,
                    "Bạn muốn hỏi về hành vi vi phạm nào? Vui lòng nêu rõ hành vi (ví dụ: vượt đèn đỏ) cùng loại phương tiện.");
            return new(vehicleCode, vehicleName, previous, false, null);
        }

        return new(vehicleCode, vehicleName, violation.Length == 0 ? question.Trim() : violation, false, null);
    }

    // Bỏ tên các loại phương tiện khỏi câu hỏi, còn lại phần mô tả hành vi.
    private static string ExtractViolation(string question)
    {
        var violation = question.Trim();
        foreach (var rule in VehicleRules)
            foreach (var keyword in rule.Keywords)
                violation = Regex.Replace(violation, Regex.Escape(keyword), " ", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        return Regex.Replace(violation, @"\s+", " ").Trim(' ', ',', '.', '?', '!');
    }

    private static bool IsFollowUp(string violationText) =>
        Normalize(violationText).Split(' ', StringSplitOptions.RemoveEmptyEntries).All(FollowUpFillers.Contains);

    // Tìm câu hỏi gần nhất trước đó có nêu hành vi vi phạm rõ ràng, bỏ qua câu ngoài phạm vi hoặc cũng là câu nối tiếp.
    private string? FindPreviousViolation(IReadOnlyList<string>? previousUserQuestions)
    {
        if (previousUserQuestions is null) return null;
        for (var i = previousUserQuestions.Count - 1; i >= 0; i--)
        {
            var q = previousUserQuestions[i];
            if (string.IsNullOrWhiteSpace(q) || IsOutOfScope(q)) continue;
            var violation = ExtractViolation(q);
            if (violation.Length > 0 && !IsFollowUp(violation)) return violation;
        }
        return null;
    }

    public static string Normalize(string value)
    {
        var decomposed = value.ToLowerInvariant().Normalize(NormalizationForm.FormD);
        var sb = new StringBuilder(decomposed.Length);
        foreach (var c in decomposed)
            if (CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark) sb.Append(c);
        return Regex.Replace(sb.ToString().Normalize(NormalizationForm.FormC).Replace('đ', 'd'), @"[^a-z0-9\s]", " ").Trim();
    }

    private static bool ContainsNormalized(string text, string keyword) => (" " + text + " ").Contains(" " + keyword + " ", StringComparison.Ordinal);
}
