# Sơ đồ của báo cáo (TikZ)

Mười hai sơ đồ của báo cáo được vẽ bằng TikZ, mỗi sơ đồ là một file `standalone` (`fig_*.tex`) và được biên dịch thành
file PDF vector cùng tên; báo cáo chèn các file PDF này bằng `\includegraphics`. Sơ đồ tuần tự dùng gói `pgf-umlsd`.

- `preamble.tex`: phông chữ của báo cáo (TeX Gyre Termes, TeX Gyre Heros) và gói TikZ.
- `style.tex`: kiểu dùng chung theo thang xám, đọc được khi in đen trắng; các luồng được phân biệt bằng kiểu nét
  (liền đậm: đường lâm sàng; liền: phân loại ưu tiên AI; đứt: gán nhãn và huấn luyện; gạch chấm: sao lưu;
  chấm: khôi phục hoặc tuỳ chọn), không phân biệt bằng màu.
- `archkit.tex`: các macro đặt khối theo toạ độ điểm ảnh của sơ đồ trên trang web (1 điểm ảnh = 0,15 mm), để sơ đồ
  kiến trúc của báo cáo và của trang web dùng chung một bố cục.
- `overviewkit.tex`: sơ đồ kiến trúc tổng thể theo phòng, dùng chung cho `fig_arch_s1` và `fig_arch_s2` (chọn kịch bản
  bằng `\iftwo`); toạ độ lấy từ `assets/diagrams/gen_overview.py`.

Biên dịch (cần Docker; dùng image `texlive/texlive`):

```
./build.sh                 # mọi sơ đồ
./build.sh fig_arch_s1     # một sơ đồ
```

Khi thay đổi kiến trúc, sửa đồng thời sơ đồ trên trang web và file `fig_*.tex` tương ứng, rồi biên dịch lại.
