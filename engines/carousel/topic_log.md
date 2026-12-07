# MCNA Content — Shared Topic Log

**2026-08-09: this log is now SHARED between two daily scheduled tasks** —
`mcna-shorts-daily` (carousel, `D:\MediaBranding\<MMDD>carousel\`) and `mcna-video-daily`
(silent scene video + voiceover script, `D:\Media\<MMDD>video\`). Both read `topics.json`
(the single shared rotation list) and this same log to find the last `rotation_index` used
by EITHER stream, then pick the next one. This is the whole mechanism that guarantees the
two streams never cover the same topic: whoever runs picks "next after the highest index
anyone has used so far" and appends its own row here. `mcna-video-daily` is scheduled to run
at 1:30 AM, right after `mcna-shorts-daily` at 1:01 AM, specifically so it always sees that
night's freshly-logged carousel row before picking its own topic. Do not let one stream reuse
an index the other already logged. Folders that aren't part of the rotation (e.g. an
intro/teaser) use `rotation_index: -`.

**2026-09-15: base path migrated.** The carousel engine and this log now live under
`C:\MediaMCNA\Carousel\engine\_engine\` (was `D:\MediaBranding\_engine\`); output folders now
save to `C:\MediaMCNA\Carousel\<MMDD>carousel\` (was `D:\MediaBranding\<MMDD>carousel\`). The old
`D:\MediaBranding` path is no longer reachable from this device. Only the engine/assets/log were
carried over in this migration — prior `<MMDD>carousel` PNG output folders (0807–0914) were not
copied to the new location and are not present here. The buffer reset to 0 as a result (last
produced before migration: 0914carousel); catching up one day per run per the task's gap-fill
rule. `mcna-video-daily` should check whether its own `D:\Media\<MMDD>video\` path also needs to
move to `C:\MediaMCNA\Video\`.

**2026-09-18: video stream (`mcna-video-daily`) appears to have fully diverged from this shared
log.** `C:\MediaMCNA\Video\_engine\` now has its own `topics.md` (fixed queue of "schematic"
short-video topics: Columnar, Partition, Window Function, Star Schema, Cache, Idempotency, Batch
vs Stream, ...) and `runlog.md` (claimed/rendered/done/failed states) — separate files, separate
mechanism, not reading/writing this `topic_log.md`/`topics.json` pair at all anymore. So the
"never same topic same day" guarantee this log describes is no longer actually enforced between
the two streams — it now only self-coordinates within the carousel stream. No actual topic
collision found on inspection (video's schematic/algorithmic topics and carousel's this list are
different enough), but future runs should not assume the video stream is still reading this file.

| Folder | Luồng | Topic | rotation_index |
|---|---|---|---|
| 0807carousel | carousel | Từ Python cơ bản đến AI Automation (tổng quan lộ trình) | - |
| 0808carousel | carousel | Python nhập môn: 4 khái niệm nền tảng | - |
| 0809carousel | carousel | Python trung cấp: OOP, exception, file | 0 |
| 0810carousel | carousel | Xử lý dữ liệu với List & Dictionary | 1 |
| 0811carousel | carousel | Làm quen Pandas: DataFrame là gì | 2 |
| 0812carousel | carousel | Lọc, nhóm, tính toán với Pandas | 3 |
| 0810video | video | Trực quan hoá dữ liệu bằng Python | 4 |
| 0811video | video | SQL nhập môn: SELECT, WHERE | 5 |
| 0813carousel | carousel | SQL nhập môn: SELECT, WHERE | 5 |
| 0814carousel | carousel | SQL nâng cao: JOIN, GROUP BY | 6 |
| 0812video | video | AI Automation là gì, DA dùng để làm gì | 7 |
| 0815carousel | carousel | Kết hợp Python + SQL trong một pipeline | 7 |
| 0816carousel | carousel | Viết script Python tự động gửi báo cáo | 9 |
| 0813video | video | Viết script Python tự động gửi báo cáo | 9 |
| 0814video | video | Kết hợp Python + AI API để tóm tắt số liệu | 10 |
| 0817carousel | carousel | Xây dựng AI Agent đơn giản đầu tiên | 11 |
| 0815video | video | Prompt Engineering cho người mới | 12 |
| 0818carousel | carousel | Data Engineering nhập môn: pipeline là gì | 13 |
| 0816video | video | ETL cơ bản: Extract, Transform, Load | 14 |
| 0819carousel | carousel | Recap: lộ trình từ Python đến AI Automation | 15 |
| 0817video | video | Python nâng cao: list comprehension, context manager, decorator | - |
| 0820carousel | carousel | Python nâng cao: Kế thừa (Inheritance) & Custom Exception | - |
| 0821carousel | carousel | Pandas nâng cao: merge(), groupby nhiều cột, pivot_table() | - |
| 0822carousel | carousel | Python nâng cao: List Comprehension & dữ liệu lồng nhau (nested JSON) | - |
| 0823carousel | carousel | Trực quan hoá dữ liệu nâng cao: Ghép nhiều biểu đồ với plt.subplots() & seaborn | - |
| 0824carousel | carousel | SQL nâng cao: Window Function (ROW_NUMBER, RANK, DENSE_RANK) & CTE | - |
| 0825carousel | carousel | Tự động hoá nâng cao: schedule + try/except + logging cho script báo cáo | - |
| 0826carousel | carousel | Pandas nâng cao: đọc đa định dạng (Excel/SQL/JSON) & method chaining & xử lý NaN | - |
| 0827carousel | carousel | Pipeline Python+SQL nâng cao: SQLAlchemy, query tham số hoá, xuất Excel tự động | - |
| 0828carousel | carousel | AI Agent nâng cao: chọn đúng tool trong nhiều lựa chọn, validate tham số | - |
| 0829carousel | carousel | Prompt Engineering nâng cao: few-shot, chain-of-thought, JSON schema | - |
| 0830carousel | carousel | ETL nâng cao: incremental load, deduplication, schema validation | - |
| 0831carousel | carousel | SQL nâng cao: Subquery, CASE WHEN, EXPLAIN ANALYZE để tối ưu query | - |
| 0901carousel | carousel | AI API nâng cao: Function Calling, Pydantic & Structured Output | - |
| 0902carousel | carousel | AI Automation nâng cao: Multi-step workflow (Trigger + Orchestration + Action) | - |
| 0903carousel | carousel | Data Engineering nâng cao: DAG orchestration với Apache Airflow (extract_task >> transform_task >> load_task) | - |
| 0904carousel | carousel | Python nâng cao (vòng 2): Decorator & Context Manager | - |
| 0905carousel | carousel | Trực quan hoá nâng cao (vòng 2): Dashboard tương tác với Plotly + Streamlit | - |
| 0906carousel | carousel | AI Automation nâng cao (vòng 2): Webhook trigger + AI phân loại/soạn nháp + Slack action (human-in-the-loop) | - |
| 0907carousel | carousel | SQL nâng cao (vòng 3): Tối ưu hiệu năng với Index & EXPLAIN ANALYZE, tránh N+1 query | - |
| 0908carousel | carousel | Checkpoint nâng cao: ghép Airflow + decorator + Streamlit thành 1 pipeline thật (recap, idx 15 - vòng 2) | - |
| 0909carousel | carousel | AI Agent nâng cao (vòng 2): ReAct reasoning loop - agent tự gọi nhiều tool theo thứ tự | - |
| 0910carousel | carousel | ETL/Data Engineering nâng cao (vòng 2): Data quality check tự động (null/duplicate/alert) | - |
| 0911carousel | carousel | Prompt Engineering nâng cao (vòng 2): RAG cơ bản - embedding, vector search, generation | - |
| 0912carousel | carousel | Automation nâng cao (vòng 2): Retry (exponential backoff) + Alert Slack + giám sát | - |
| 0913carousel | carousel | Data Engineering nâng cao (vòng 2): Batch (Airflow) vs Streaming (Kafka) - khi nào cần real-time | - |
| 0914carousel | carousel | Pandas nâng cao (vòng 3): Vectorization vs .apply(), category dtype & chunksize cho file lớn | - |
| 0915carousel | carousel | Python nâng cao (vòng 3): Generator & yield - xử lý file log lớn không load hết vào RAM | - |
| 0916carousel | carousel | Trực quan hoá nâng cao (vòng 3): Dashboard Streamlit tương tác - filter động (st.multiselect) & cache dữ liệu với @st.cache_data | - |
| 0917carousel | carousel | SQL nâng cao (vòng 4): Recursive CTE (WITH RECURSIVE) - xử lý dữ liệu phân cấp (cây quản lý nhân viên nhiều cấp) | - |
| 0918carousel | carousel | AI Agent nâng cao (vòng 3): Orchestrator điều phối, Worker Agent chuyên biệt xử lý (route_request theo intent) | - |
| 0919carousel | carousel | Prompt Engineering nâng cao: Prompt Chaining - chia nhỏ nhiệm vụ phức tạp thành chuỗi prompt tuần tự | - |
| 0920carousel | carousel | Data Engineering nâng cao (vòng 3): Schema Evolution - xử lý khi cấu trúc dữ liệu nguồn thay đổi (set() so sánh schema, reindex() chuẩn hoá) | - |
| 0921carousel | carousel | AI API nâng cao (vòng 2): Streaming Response & Retry khi gặp Rate Limit (429) - stream=True nhận từng chunk, time.sleep(2**attempt) khi gặp RateLimitError | - |
| 0922carousel | carousel | AI Automation nâng cao (vòng 3): Idempotency - dùng message_id/request_id để chặn hành động trùng lặp khi webhook retry | - |
| 0923carousel | carousel | Automation nâng cao (vòng 3): Đóng gói script chuẩn với python-dotenv (.env) + argparse thay vì hardcode API key/đường dẫn | - |
| 0924carousel | carousel | Pandas nâng cao (vòng 4): resample('ME'), groupby().agg() nhiều hàm, MultiIndex - gom dữ liệu theo thời gian | - |
| 0925carousel | carousel | Python nâng cao (vòng 4): Type Hinting & @dataclass - bắt lỗi sai kiểu dữ liệu sớm, kiểm tra thêm bằng mypy | - |
| 0926carousel | carousel | Trực quan hoá nâng cao (vòng 4): Biểu đồ tương tác với Plotly (hover_data, fig.write_html) thay cho ảnh tĩnh matplotlib | - |
| 0927carousel | carousel | SQL nâng cao (vòng 5): Transaction & ACID (BEGIN/COMMIT/ROLLBACK) - đảm bảo an toàn khi cập nhật nhiều bảng cùng lúc | - |
| 0928carousel | carousel | AI Agent nâng cao (vòng 4): Agent Memory - lưu lịch sử hội thoại (messages list) để agent nhớ ngữ cảnh qua nhiều lượt hỏi | - |
| 0929carousel | carousel | Pipeline Python+SQL nâng cao (vòng 2): Context Manager & Transaction an toàn - engine.begin() tự commit/rollback, text() tham số hoá chống SQL Injection | - |
| 0930carousel | carousel | Prompt Engineering nâng cao (vòng 4): Chống Prompt Injection & Guardrail | - |
| 1001carousel | carousel | Data Engineering nâng cao (vòng 4): Broadcast Join trong PySpark - Tránh Shuffle 100GB qua mạng | 13 |
| 1006carousel | carousel | Data Engineering nâng cao: Data Skew & Key Salting trong PySpark | - |
| 1007carousel | carousel | AI Systems: KV Cache trong LLM Inference - Tăng tốc O(N) | - |
| 1008carousel | carousel | SQL Performance: Covering Index (INCLUDE) - 100% Index-Only Scan | - |
| 1009carousel | carousel | Data Engineering: CDC (Change Data Capture) vs Polling với Debezium/Kafka | - |
| 1010carousel | carousel | Python Performance: Vectorization vs Loop trong Pandas & NumPy | - |

