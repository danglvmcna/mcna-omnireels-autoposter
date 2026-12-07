import re

# Từ điển chuẩn hóa phát âm cho AI Voiceover (edge-tts / Vi-VN)
PHONETIC_RULES = [
    # Quy tắc bắt buộc theo yêu cầu người dùng
    (r"\b[Mm][Cc][Nn][Aa]\b", "em xi en ây"),
    (r"\b[Pp]ython\b", "pai thừn"),
    (r"\bPYTHON\b", "pai thừn"),
    
    # Các thuật ngữ lập trình phổ biến đọc chuẩn tiếng Việt
    (r"\bSenior\b", "xi ni ơ"),
    (r"\bsenior\b", "xi ni ơ"),
    (r"\bJunior\b", "du ni ơ"),
    (r"\bjunior\b", "du ni ơ"),
    (r"\bSQL\b", "ét quy eo"),
    (r"\bAPI\b", "ây pi ai"),
    (r"\bAI\b", "ây ai"),
    (r"\bNone\b", "non"),
    (r"\bHeap\b", "híp"),
    (r"\bRAM\b", "ram"),
    (r"\bBug\b", "bắc"),
    (r"\bbug\b", "bắc"),
    (r"\bCode\b", "cốt"),
    (r"\bcode\b", "cốt"),
]

def normalize_speech(text: str) -> str:
    """
    Chuẩn hóa văn bản thành văn bản phát âm phiên âm tiếng Việt cho edge-tts.
    Giữ nguyên ngữ nghĩa nhưng ép AI đọc đúng giọng tự nhiên, không bị ngọng tiếng Anh.
    """
    normalized = text
    for pattern, replacement in PHONETIC_RULES:
        normalized = re.sub(pattern, replacement, normalized)
    return normalized

if __name__ == "__main__":
    sample = "MCNA Technology School hướng dẫn học Python từ Junior lên Senior. Code Python không lo dính bug!"
    print("Gốc:", sample)
    print("Chuẩn hóa:", normalize_speech(sample))
