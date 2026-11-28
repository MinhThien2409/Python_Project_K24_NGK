# Kết quả trace động – cap_nhat_trang_shop

| TC | Đường | Đường thực tế | tn trước mỗi nút (nút:giá trị) | tn lúc return | Kết luận |
|---|---|---|---|---|---|
| TCGH01 | P1 | 1–2–15 | 15:~ | ~ | – |
| TCGH02 | P2 | 1–2–3–15 | 15:~ | ~ | – |
| TCGH03 | P3 | 1–2–3–4–5–15 | 15:~ | ~ | – |
| TCGH04 | P4 | 1–2–3–4–5–6–7–11–15 | 6:~, 7:None, 11:None, 15:None | None | d(6) None không bao giờ được dùng -> dk thật |
| TCGH05 | P5 | 1–2–3–4–5–6–7–8–15 | 6:~, 7:None, 8:None, 15:None | None | tn giữ None khi int() lỗi -> chuỗi thật ~ d k; dd chỉ theo quy ước tĩnh |
| TCGH06 | P6 | 1–2–3–4–5–6–7–8–9–15 | 6:~, 7:None, 8:None, 9:-1, 15:-1 | -1 | dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa |
| TCGH07 | P7 | 1–2–3–4–5–6–7–8–9–10–15 | 6:~, 7:None, 8:None, 9:101, 10:101, 15:101 | 101 | dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa |
| TCGH08 | P8 | 1–2–3–4–5–6–7–8–9–10–11–15 | 6:~, 7:None, 8:None, 9:5, 10:5, 11:5, 15:5 | 5 | dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa |
| TCGH09 | P9 | 1–2–3–4–5–6–7–8–9–10–11–12–13–15 | 6:~, 7:None, 8:None, 9:5, 10:5, 11:5, 12:5, 13:5, 15:5 | 5 | dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa; u(12): DAO nhận tn = 5 |
| TCGH10 | P10 | 1–2–3–4–5–6–7–8–9–10–11–12–13–14 | 6:~, 7:None, 8:None, 9:5, 10:5, 11:5, 12:5, 13:5, 14:5 | 5 | dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa; u(12): DAO nhận tn = 5; u(14): data.tham_nien = 5 |
