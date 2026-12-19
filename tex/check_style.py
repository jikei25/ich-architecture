#!/usr/bin/env python3
"""Flag colloquial Vietnamese in the report. Run before every commit that touches tex/contents.

Usage: python3 -I tex/check_style.py [file...]
Exit code 1 when a pattern matches, so it can gate a commit.
"""
import glob
import re
import sys

# (pattern, what to write instead). Patterns are spoken-register phrases,
# idioms and metaphors that the report's formal register excludes.
RULES = [
    (r'đúng l[úu]c', 'nêu mốc thời gian cụ thể'),
    (r'đúng chỗ', 'nêu hệ thống hoặc vị trí cụ thể'),
    (r'dừng ở (việc|mức)', 'giới hạn ở'),
    (r'ma sát', 'nêu chi phí hoặc thao tác cụ thể'),
    (r'mở đường (tới|cho)', 'cho phép tiếp cận'),
    (r'liền mạch', 'nêu thuộc tính cụ thể'),
    (r'trơn tru|mượt mà', 'nêu thuộc tính cụ thể'),
    (r'chìa kho[áa]', 'yếu tố quyết định'),
    (r'bức tranh', 'nêu đối tượng cụ thể'),
    (r'đi đôi với|song hành|bắt tay', 'nêu quan hệ cụ thể'),
    (r'vốn dĩ|tất nhiên|dĩ nhiên|hiển nhiên', 'bỏ, hoặc nêu căn cứ'),
    (r'khá là|thực ra|nói chung là|kiểu như', 'bỏ'),
    (r'rõ ràng là|có thể thấy rằng|đáng chú ý là', 'bỏ, nêu thẳng nhận định'),
    (r'cần nhấn mạnh rằng|cần lưu ý rằng|cần thừa nhận rằng', 'bỏ, nêu thẳng nhận định'),
    (r'\bvô cùng\b|\bcực kỳ\b|\bhết sức\b|\bto lớn\b|\bkhổng lồ\b', 'nêu mức độ bằng số liệu'),
    (r'Mục này (trình bày|mô tả|khảo sát)', 'mở đầu bằng chính nội dung của mục'),
    (r'Chương này (trình bày|giới thiệu) (tổng quan|các kiến thức)', 'mở đầu bằng chính nội dung'),
    (r'Điểm (quan trọng|đáng chú ý) là', 'nêu thẳng nhận định'),
    (r'\bWorker\b', 'module điều phối AI'),
    (r'mô-đun', 'module'),
    # Bare "ảnh" only in the constructions where it is actually wrong; a general
    # rule produces too many false hits on "hình ảnh", "bối cảnh" and "cảnh báo".
    (r'(đọc|xem|lưu|gửi|truyền|tải|hiển thị|chụp) ảnh(?![\wàáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ])', 'hình ảnh'),
    (r'(?<![\w])tệp(?![\w])', 'file'),
    (r'thời hạn thuê|cơ chế thuê', 'thời hạn giữ'),
    (r'\bchẳng hạn\b', 'ví dụ'),
    # "vì vậy là" is grammatical ("vì vậy" + copula); only the standalone
    # discourse markers are colloquial.
    (r'(?<!vì )\bnhư vậy là\b|(?<![\w])thế là\b|\bthì ra\b|\bhoá ra\b', 'nêu thẳng quan hệ nhân quả'),
    (r'\b(là )?điều mà\b|\bcái mà\b|\bviệc mà\b', 'nêu danh từ chỉ đúng đối tượng được nhắc tới'),
    (r'\b(quy|đổ|dồn|gán) hết (được )?cho\b', 'nêu quan hệ nhân quả bằng động từ chính xác'),
    (r'(mô hình|hệ thống|nền tảng|máy chủ|PACS) (chờ đợi|mong muốn|nghĩ rằng|hiểu rằng)',
     'bỏ nhân cách hoá, nêu thuộc tính kỹ thuật'),
    (r'\bbị \w+ bởi\b', 'chuyển sang thể chủ động'),
    # "được gọi là/theo" names a thing; "gọi ra ngoài mạng" is the networking term.
    (r'\bgọi (?!là\b|theo\b|ra ngoài\b)(REST|API|máy chủ|dịch vụ|mô hình|MONAI|Orthanc|xuất)',
     'gửi yêu cầu tới, truy cập, hoặc kích hoạt'),
    (r'\b(người|phía|bên) gọi\b', 'bên gửi yêu cầu'),
    (r'\btrọn gói\b', 'hoàn chỉnh (thương mại) hoặc tích hợp sẵn (kỹ thuật)'),
    (r'\bgắn liền với\b|\bgắn chặt với\b', 'tích hợp chặt chẽ với'),
    (r'\bĐổi lại,|\bBù lại,', 'Tuy nhiên,'),
    (r'\bfile nhị phân duy nhất\b', 'chương trình thực thi duy nhất'),
    # Resource weight only; "gánh nặng", "chế tài nặng" and clinical severity are correct.
    (r'(?<!gánh )(?<!chế tài )(?<!tới )(?<!gọn )\b(hạ tầng|hệ thống|truy vấn) (nhẹ|nặng)\b',
     'nêu yêu cầu tài nguyên cụ thể'),
    # "kết quả trở lại thành <đối tượng>" describes format conversion, not routing.
    (r'\bkết quả quay (về|lại)\b|\bkết quả trở lại (?!thành)', 'kết quả được trả về'),
    (r'\bcần phải\b|\bphải cần\b', 'cần, hoặc phải'),
    (r'\bđể mà\b|\bnhằm để\b', 'để, hoặc nhằm'),
    (r'\bcó thể sẽ\b|\bcó lẽ sẽ\b', 'bỏ một trong hai từ'),
    (r'—', 'dấu gạch nối, dấu phẩy hoặc dấu hai chấm'),
]

STRIP = re.compile(r'\\texttt\{[^}]*\}|\\cite\{[^}]*\}|\\ref\{[^}]*\}|\\label\{[^}]*\}')


def check(path):
    hits = 0
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        if line.lstrip().startswith('%'):
            continue
        clean = STRIP.sub('', line)
        for pattern, advice in RULES:
            for m in re.finditer(pattern, clean, flags=re.IGNORECASE):
                print(f'{path}:{n}: "{m.group(0)}" -> {advice}')
                print(f'    {clean.strip()[:110]}')
                hits += 1
    return hits


if __name__ == '__main__':
    paths = sys.argv[1:] or sorted(glob.glob('tex/contents/*.tex'))
    total = sum(check(p) for p in paths)
    print(f'{total} chỗ cần sửa' if total else 'không phát hiện văn nói')
    sys.exit(1 if total else 0)
