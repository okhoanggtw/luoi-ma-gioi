---
name: video-giai-thich
description: Làm video dài khổ ngang 16:9 kiểu kể chuyện hài cho kênh Lười Mà Giỏi, từ viết thoại, gắn hiệu ứng, dựng bằng giaithich.py đến kiểm tra và chuẩn bị đăng YouTube. Dùng skill này mỗi khi người dùng muốn làm hoặc sửa video dài, video giải thích, video kể chuyện, video "tất cả cách...", "top N...", video chấm điểm, video kiểu Vui Vẻ, hoặc nhắc tới video 20, kể cả khi họ chỉ nói "thoại chưa hay", "ít hiệu ứng", "làm thêm một video như video 20". Không dùng cho video dọc Thread (lam_thread) hay "Sẽ ra sao nếu" (whatif.py).
---

# Video giải thích dài (khổ ngang)

Mẫu chuẩn là `projects/20/script.yaml`, bản đã được người dùng khen. Đọc file đó trước khi viết video mới để bắt đúng giọng, rồi mới soạn. Mọi đường dẫn dưới đây tính từ thư mục `lmg-studio/studio`.

## Quy trình

1. **Chốt chủ đề và cấu trúc.** Dạng hợp nhất là một danh sách có chấm điểm: mở đầu, 6 đến 10 mục, cảnh báo, kết luận.
2. **Viết thoại** vào `projects/<mã>/script.yaml` theo mục "Cách viết thoại". Thoại quyết định video, nên viết kỹ phần này trước khi nghĩ tới hiệu ứng.
3. **Gắn `beats`** cho từng câu theo mục "Hiệu ứng".
4. **Kiểm tra kịch bản** để bắt lỗi trước khi tốn thời gian tải giọng đọc:
   ```bash
   python .claude/skills/video-giai-thich/scripts/kiem_tra_kich_ban.py <mã>
   ```
5. **Dựng thử** `python giaithich.py <mã> --test` (chỉ mở đầu và mục đầu). Không dùng `dung_video.bat` cho loại video này.
6. **Dựng thật** `python giaithich.py <mã>`, chạy nền vì Edge TTS hay lỗi ngẫu nhiên. Lệnh tự quét lại câu còn thiếu tối đa 40 phút và giữ cache, nên chạy lại không mất gì. Đừng đoán là "gọi dồn quá nhanh" rồi đổi code: lỗi này ngẫu nhiên, không liên quan giọng hay ngắt câu.
7. **Tự kiểm tra** theo mục "Trước khi giao".

Trên bash cần thêm FFmpeg vào PATH và đặt `PYTHONIOENCODING=utf-8`. Sản phẩm nằm ở `projects/<mã>/out/<mã>_final.mp4` và `caption.txt`.

Viết `script.yaml` bằng công cụ Write, không dùng heredoc trong bash: tiếng Việt có dấu nháy dễ làm hỏng lệnh.

## Cấu trúc script.yaml

Các khóa cấp cao đều bắt buộc: `mode: explainer`, `code`, `title`, `music`, `music_volume`, `intro`, `items`, `warning`, `outro`, `caption`.

- `intro`, `warning`, `outro` có `label`, `title`, `scene`, `lines`, `beats`.
- Mỗi phần tử `items` có `title`, `tien`, `ranh`, `hoc` (chấm 1-5), `lines`, `verdict`, `scene`, `outfit`, `stamp`, `beats`.
- Số dòng `beats` phải bằng số câu `lines` vì chúng ghép theo thứ tự. Câu cuối của mỗi mục dùng `{score: true}` để hiện sổ điểm và đóng dấu.

Tên điểm cố định trong code là Tiền, Linh hoạt, Học được (`SCORE` trong `giaithich.py`). Chủ đề cần tiêu chí khác thì sửa `SCORE`, giữ ba khóa để không vỡ bố cục.

## Cách viết thoại

Người dùng từng góp ý bản đầu chưa đủ thú vị và cho phép dài hơn. Thông tin khô không giữ được người xem, câu đùa cụ thể mới giữ được. Mỗi mục nên đi theo nhịp:

1. Mở bằng một câu có giọng, không mở bằng định nghĩa: "Cách đầu tiên, huyền thoại của mọi sinh viên: đi làm quán."
2. Đưa số thật, rồi đổi sang thứ người xem cảm được: "một ca bốn tiếng đổi được khoảng một cốc trà sữa cỡ lớn và ba bữa cơm sinh viên."
3. Một cảnh đời cực cụ thể: "gọi một ly trà đá, hỏi mật khẩu wifi, và ngồi từ sáng đến tối."
4. Kết bằng cú lật hoặc lời khuyên thật, ngắn: "Sau năm năm, bạn pha trà đào rất đẹp, còn hồ sơ xin việc thì vẫn y nguyên."

Các kiểu đùa đã hợp giọng kênh: so sánh bất ngờ ("chủ trọ nhắn tin thân mật hơn cả người yêu cũ"), con lười tự giễu ("chưa từng chạy quá hai cây số"), chuỗi leo thang ("Đơn đầu tiên là của mẹ. Đơn thứ hai là của bạn thân, và nó xin giảm giá.").

Giọng phải dân dã, đừng an toàn: người dùng chê bản viết lịch sự, gọn gàng là "an toàn quá". Viết như một ông anh ở khu trọ đang kể chuyện, dùng tiếng lóng đời thường ("nhạt như nước ốc", "quê", "mặt dày", "chó nó tin"), dám châm chọc thẳng người xem và cả con lười. Mức thô đến đó là đủ, không xúc phạm giới tính, vùng miền hay ngoại hình.

Giữ các điều sau:
- Mỗi mục 5 đến 7 câu, mỗi câu khoảng 5 giây.
- Viết để đọc thành tiếng: giọng máy đọc đều, nên câu đùa cần tự buồn cười bằng nội dung, không dựa vào ngữ điệu. Ghi số bằng chữ trong `lines`, ghi bằng số trong `beats`.
- Video nói về tiền hay rủi ro phải có lời khuyên dùng được thật, không chỉ đùa. Số liệu là ước lượng thì ghi rõ trong caption và báo người dùng kiểm tra.
- Phần `warning` nghiêm túc hơn: không đùa về nạn nhân lừa đảo.

## Hiệu ứng

Trong `beats`, mỗi câu một dòng, xen kẽ để hình đổi liên tục:

| Khóa | Khi nào dùng |
|---|---|
| `scene: true` | Câu mở đầu mục hoặc câu tả cảnh |
| `pop: [..]` | Liệt kê, tối đa 4 cụm thật ngắn |
| `big: "..."` | Con số, câu chốt; thêm `shake: true` khi cần gây sốc |
| `score: true` | Câu cuối của mục |
| `expr` | Luôn đặt nét mặt theo cảm xúc câu: happy sad shock think tired cool |
| `sfx` | Một file trong `assets/sfx`, chỉ dùng ở cú lật lớn |

Tránh để hai dòng liền nhau cùng kiểu, vì người dùng từng chê video "ít hiệu ứng". Mỗi mục có một `outfit` riêng; danh sách đầy đủ ở đầu `giaithich.py`, cần món mới thì thêm vào hàm `prop`.

Chữ `big` và `pop` hiện ngay từ đầu câu, nên đừng viết cú lật lên màn hình: chọn chữ của vế dẫn, để giọng đọc tung cú lật. Ví dụ câu về đổi tên đổi trường thì chữ nên là "Tưởng mình là nhà thơ".

Mỗi video nên có tranh riêng: thêm hàm `s_<tên>(p)` trong `giaithich.py`, lấy `s_cafe` làm mẫu; `bubble` và `handset` vẽ sẵn tin nhắn và điện thoại. Tiêu chí chấm đặt bằng `score_names`, chữ trên nhãn đặt bằng `item_word`.

Duyệt theo ba bước, dừng chờ người dùng ở mỗi bước: thoại trong `kich_ban.md`, rồi cảnh, rồi video hoàn chỉnh. Tạo bảng cảnh để duyệt bằng:
```bash
python .claude/skills/video-giai-thich/scripts/bang_canh.py <mã>
```

## Trước khi giao

- Trích khoảng 24 khung hình rải đều, xem lỗi tiếng Việt, chữ đè đầu con lười, dấu tràn mép sổ. `stamp` dài dễ sát mép, nên giữ tối đa khoảng 10 ký tự. Phông `Candaraz` là lựa chọn có chủ đích vì Segoe Print và Comic Sans thiếu dấu tiếng Việt.
- Đo âm lượng, đỉnh nên dưới -1 dB (video 20 đạt -3,1 dB).
- Báo thẳng phần chưa kiểm được: Claude không nghe được âm thanh và chỉ soi ảnh tĩnh, nên người dùng cần tự nghe câu đùa và xem chuyển động.

## Bản quyền và đăng bài

- Được học nhịp kể và cách dàn cảnh của kênh tham khảo như Vui Vẻ, nhưng dùng con lười và tranh tự vẽ, không lấy nhân vật, ảnh hay câu thoại của họ.
- Caption theo quy tắc trong `CLAUDE.md`, không thêm "(nguồn: Threads, đã ẩn danh)".
- Video khổ ngang chỉ đăng YouTube, không đăng TikTok hay Reels. File trên 10 MB nên người dùng tự kéo vào Buffer; Claude hẹn giờ sau khi người dùng duyệt, rồi nhắc thêm video ở `/admin` để Dashboard ghép được số.
