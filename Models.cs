// History (tùy chọn): các tin nhắn trước đó của cuộc trò chuyện, dùng cho câu hỏi nối tiếp (US5).
// Backend chỉ đọc các tin có Role = "user"; nội dung không bao giờ được gửi cho Ollama.
public sealed record ChatRequest(string? Question, List<ChatTurn>? History = null);

public sealed record ChatTurn(string? Role, string? Content);

public sealed record CitationDto(string Document, string? Article, string? Clause, string? Point);

public sealed record ChatResponse(
    string Status,
    string Answer,
    string? FineText = null,
    string? PointsDeducted = null,
    string? AdditionalPenalty = null,
    List<CitationDto>? Citations = null,
    string? VehicleType = null,
    string? Violation = null);

public sealed record VehicleInfo(int Id, string Name, string Code);

public sealed record PenaltyFact(
    int Id,
    string Violation,
    string Vehicle,
    decimal? FineFrom,
    decimal? FineTo,
    int? PointsDeducted,
    string? AdditionalPenalty,
    string Document,
    string? Article,
    string? Clause,
    string? Point,
    DateTime? EffectiveFrom,
    DateTime? EffectiveTo,
    CitationDto? PointsCitation = null,
    CitationDto? AdditionalCitation = null);

// Kết quả bước chuẩn bị của /api/chat và /api/chat/stream (Tuần 5).
// - Immediate != null: đã có câu trả lời ngay (từ chối, cần làm rõ...) -> không cần gọi Ollama.
// - Ngược lại: Facts/Context là dữ liệu tra cứu để gửi cho Ollama.
public sealed record PreparedChat(
    ChatResponse? Immediate,
    QueryAnalysis? Analysis = null,
    IReadOnlyList<PenaltyFact>? Facts = null,
    string? Context = null);
