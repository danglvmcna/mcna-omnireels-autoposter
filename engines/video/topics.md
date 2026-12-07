# Hàng đợi chủ đề — MCNA schematic shorts

Mỗi lần chạy: lấy chủ đề **đầu tiên chưa có dấu `[x]`**, làm xong thì đánh dấu `[x]`
và ghi ngày. Không đảo thứ tự, không nhảy cóc.

Mỗi dòng đã định sẵn 4 thứ để lần chạy sau không phải nghĩ lại từ đầu:
**tiêu đề · cơ chế hình ảnh · metric đếm · câu tagline.**

---

- [x] **Columnar** — bảng 8 cột × 14 dòng, quét ngang toàn bảng rồi tách cột chỉ quét cột `price`
  · metric: CELLS READ 112 → 14 · tagline: READ THE COLUMN · NOT THE ROW
  · làm ngày 18/08/2026

- [x] **Partition** — kho dữ liệu chia thành 12 khối theo tháng, query `where month = 7`
  quét cả 12 khối rói chuyển sang chỉ mở 1 khối
  · metric: BLOCKS SCANNED 12 → 1 · tagline: SKIP WHAT YOU DON'T NEED
  · làm ngày 18/08/2026

- [x] **Window Function** — 14 dòng doanh thu, cách cũ là 14 subquery độc lập quét lại bảng,
  cách mới là 1 khung trượt chạy một lượt
  · metric: PASSES OVER DATA 14 → 1 · tagline: ONE PASS · NOT FOURTEEN
  · làm ngày 16/09/2026

- [x] **Star Schema** — 6 bảng nối chằng chịt (snowflake) rối gom lại thành 1 fact ở giữa
  với 4 dimension toả ra
  · metric: JOIN HOPS 9 → 4 · tagline: ONE FACT · MANY LENSES
  · làm ngày 16/09/2026

- [x] **Cache** — 20 request lần lượt đi xuống database, sau đó phần lớn dừng lại ở lớp cache
  · metric: DB HITS 20 → 3 · tagline: THE FASTEST QUERY IS THE ONE YOU SKIP
  · làm ngày 16/09/2026

- [x] **Idempotency** — cùng một request retry 5 lần, bên trái tạo 5 bản ghi trùng,
  bên phải khoá theo key nên chỉ 1
  · metric: DUPLICATE ROWS 5 → 1 · tagline: RETRY SAFELY · WRITE ONCE
  · làm ngày 17/09/2026

- [x] **Batch vs Stream** — dữ liệu dồn thành 4 mẻ lớn chạy mỗi 6 tiếng, rồi chuyển sang
  dòng chảy liên tục từng bản ghi
  · metric: DATA AGE 6h → 30s · tagline: FRESHNESS COSTS COMPLEXITY
  · làm ngày 18/09/2026

- [x] **Normalization** — một bảng bẹt lặp lại tên khách 14 lần, tách thành 2 bảng khoá ngoại
  · metric: BYTES STORED 100 → 38 · tagline: STORE IT ONCE · REFERENCE IT MANY
  · làm ngày 18/09/2026

- [x] **Index Selectivity** — cùng một index, cột `status` (3 giá trị) vs cột `email` (14 giá trị),
  cho thấy index trên cột ít giá trị gần như vô dụng
  · metric: ROWS FILTERED 5 → 1 · tagline: AN INDEX IS ONLY AS GOOD AS ITS SPREAD
  · làm ngày 19/09/2026

- [x] **Chunking** — một tài liệu dài cắt thành các đoạn 200 token có phần chồng lấn,
  cho thấy cắt sai làm mất ngữ cảnh câu trả lời
  · metric: CONTEXT LOST 6 → 1 · tagline: WHERE YOU CUT DECIDES WHAT IT KNOWS
  · làm ngày 23/09/2026

- [x] **Embedding** — 14 câu chữ chuyển thành các điểm trong không gian 2D,
  câu gần nghĩa nằm gần nhau
  · metric: DIMENSIONS 1 → 768 · tagline: MEANING BECOMES DISTANCE
  · làm ngày 28/09/2026

- [x] **HNSW** — tìm điểm gần nhất bằng cách so hết 14 điểm, rồi chuyển sang nhảy tầng
  trên đồ thị nhiều lớp
  · metric: COMPARISONS 14 → 4 · tagline: DON'T COMPARE EVERYTHING
  · làm ngày 28/09/2026

- [x] **Backfill** — pipeline chạy sai 7 ngày, so sánh cách sửa từng ngày một
  với cách chạy lại theo khoảng
  · metric: RERUNS 7 → 1 · tagline: FIX THE RANGE → NOT THE DAY
  · làm ngày 28/09/2026

- [x] **Slowly Changing Dimension** — một khách đổi địa chỉ 3 lần: Type 1 ghi đè mất lịch sử,
  Type 2 giữ đủ 3 dòng có hiệu lực theo thời gian
  · metric: HISTORY KEPT 1 → 3 · tagline: OVERWRITE AND THE PAST IS GONE
  · làm ngày 28/09/2026

- [x] **Data Contract** — schema upstream đổi âm thầm, 4 dashboard hạ nguồn vỡ,
  rói thêm lớp kiểm tra chặn ngay tại nguồn
  · metric: BROKEN DASHBOARDS 4 → 0 · tagline: BREAK IT AT THE SOURCE · NOT IN PROD
  · làm ngày 28/09/2026

- [x] **Predicate Pushdown** — filter viết ở ngoài cùng khiến engine đọc hết rói mới lọc,
  đấy filter xuống tận tầng đọc file
  · metric: ROWS SCANNED 14 → 3 · tagline: FILTER EARLY · READ LESS
  · làm ngày 28/09/2026

- [x] **N+1 Query** — 1 query lấy 10 đơn hàng rồi 10 query riêng lấy khách cho từng đơn, chuyển sang 1 JOIN duy nhất
  · metric: QUERIES SENT 11 → 1 · tagline: ONE TRIP · NOT ELEVEN
  · làm ngày 30/09/2026

- [x] **Connection Pool** — 12 request mỗi cái mở kết nối DB mới rồi đóng, chuyển sang 3 kết nối dùng lại chuyền tay
  · metric: CONNECTIONS OPENED 12 → 3 · tagline: REUSE THE PIPE · DON'T DIG A NEW ONE
  · làm ngày 02/10/2026

- [x] **Broadcast Join** — bảng lớn 12 phân vùng xáo trộn qua mạng để ghép bảng nhỏ, chuyển sang gửi bảng nhỏ đến từng phân vùng
  · metric: PARTITIONS SHUFFLED 12 → 0 · tagline: MOVE THE SMALL TABLE · NOT THE BIG ONE
  · làm ngày 05/10/2026


- [x] **Data Skew** — 1 phân vùng chứa 9/14 bản ghi làm cả job chờ, chuyển sang salting chia đều 14 bản ghi cho 7 worker
  · metric: BUSIEST WORKER 9 → 2 · tagline: ONE HOT KEY SLOWS EVERYONE
  · làm ngày 06/10/2026

- [x] **KV Cache** — sinh từ thứ 500 tính lại ma trận 499 từ trước, chuyển sang lưu Key-Value vector trong RAM GPU
  · metric: TOKENS RECOMPUTED 500 → 1 · tagline: REMEMBER PAST TOKENS · DON'T RECALCULATE
  · làm ngày 07/10/2026

- [x] **Covering Index** — index lọc trúng dòng nhưng vẫn phải nhảy vào đĩa lấy data, chuyển sang INCLUDE đủ toàn bộ cột
  · metric: TABLE LOOKUPS 10,000 → 0 · tagline: INDEX THE ANSWER · NOT JUST THE KEY
  · làm ngày 08/10/2026

- [x] **Change Data Capture** — cứ 5 phút chạy SELECT * quét toàn bộ bảng 10M dòng, chuyển sang nghe trực tiếp Transaction Log
  · metric: DB QUERIES PER DAY 1,440 → 0 · tagline: LISTEN TO THE LOG · DON'T POLL THE TABLE
  · làm ngày 09/10/2026

- [x] **Vectorization Pandas** — vòng lặp for xử lý 14 ô từng ô một, chuyển sang phép toán cả cột một lượt
  · metric: PYTHON LOOP STEPS 14 → 1 · tagline: STOP LOOPING · START VECTORIZING
  · làm ngày 10/10/2026


- [ ] **Retry Backoff** — 6 client cùng retry mỗi 1 giây dồn vào server, chuyển sang exponential backoff có jitter trải đều
  · metric: REQUESTS IN BURST 6 → 1 · tagline: WAIT LONGER EACH TIME

- [ ] **Dead Letter Queue** — 1 bản ghi lỗi chặn cả hàng đợi 12 message, chuyển sang đẩy bản lỗi vào hàng riêng
  · metric: MESSAGES BLOCKED 11 → 0 · tagline: ISOLATE THE BAD MESSAGE

- [ ] **Reranking RAG** — truy hồi 10 đoạn đưa hết cho LLM, chuyển sang bước rerank giữ 3 đoạn liên quan nhất
  · metric: CONTEXT CHUNKS 10 → 3 · tagline: RETRIEVE WIDE · RERANK NARROW

- [ ] **Prompt Caching** — cùng system prompt 12 dòng gửi lại 5 lần, chuyển sang tái dùng phần tiền tố đã xử lý
  · metric: TOKENS REPROCESSED 60 → 12 · tagline: DON'T PAY TWICE FOR THE SAME PREFIX

- [ ] **Materialized View** — dashboard chạy lại phép tổng hợp trên 14 dòng mỗi lần mở, chuyển sang đọc bảng tổng hợp đã tính sẵn
  · metric: ROWS SCANNED PER VIEW 14 → 3 · tagline: COMPUTE ONCE · READ MANY

- [ ] **Semantic Layer** — 4 dashboard mỗi cái tự định nghĩa 'revenue' theo 4 công thức khác nhau, gom về 1 định nghĩa chung
  · metric: REVENUE DEFINITIONS 4 → 1 · tagline: DEFINE IT ONCE · TRUST IT EVERYWHERE

---

## Quy tắc khi thêm chủ đề mới

Một chủ đề chỉ vào hàng đợi khi thoả **cả ba**:

1. Giải thích trọn vẹn được bằng hình, không cần lời thoại.
2. Có một con số đếm được, giảm rõ rệt giễa cách làm ngây thơ và cách làm đúng.
3. Nằm trong ngách MCNA: Data Analytics, SQL, Data Engineering, Python, AI/RAG, Automation.

Nếu thiếu điều kiện 2, chủ đề đó hợp với carousel hơn là video này.
