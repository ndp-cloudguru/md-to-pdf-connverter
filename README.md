# Hướng dẫn Quản lý và Chuyển đổi Báo cáo Markdown sang PDF (Multi-Report PDF Automation)

Tài liệu này hướng dẫn quy trình làm việc, tổ chức thư mục và tự động hóa chuyển đổi **tất cả các file báo cáo Markdown** (hiện tại và tương lai) sang định dạng PDF chuyên nghiệp.

---

## 🏗️ Kiến trúc Hệ thống & Tài liệu Đột phá (System Architecture & Documentation)

Dự án này lưu trữ Báo cáo Kiến trúc AWS Multi-Account và Tài liệu Quy trình Release:
- **Tài liệu Kiến trúc Chuẩn (Canonical Architecture Spec):** [`docs/architecture/GITLAB-SYNC-AND-OPS-RELEASE.md`](file:///Volumes/Data/WorkSpace/Report&Feedback/docs/architecture/GITLAB-SYNC-AND-OPS-RELEASE.md)
  - Mô hình Dual-GitLab (Public GitLab tại Account 4 là Nguồn Phát triển, Private GitLab tại Account 1 Tools VPC là Bản Release Tin cậy).
  - Đồng bộ hóa 1 chiều (One-Way Pull / Mirror) do Private GitLab chủ động khởi tạo qua kết nối outbound HTTPS 443.
  - Quy trình release do Operations quản lý thủ công (Manual Jenkins Trigger + Xác minh commit SHA mã hóa).
  - Khả năng kiểm toán (Audit Trail), xử lý sự cố (Failure Handling) và mô hình GitOps Rollback với Argo CD & EKS private.
- **Báo cáo Phân tích Tác động (Impact Analysis Report):** [`UPDATE-IMPACT-REPORT.md`](file:///Volumes/Data/WorkSpace/Report&Feedback/UPDATE-IMPACT-REPORT.md)

---

## 📁 Quy tắc Tổ chức Thư mục (Directory Structure Rules)

Hệ thống được cấu trúc theo dạng mô-đun hóa, phân tách rõ ràng giữa file nguồn Markdown và sản phẩm xuất ra PDF:

```text
Report&Feedback/
├── docs/                        # 📐 TÀI LIỆU KIẾN TRÚC MỞ RỘNG (ARCHITECTURE SPECS)
│   └── architecture/
│       └── GITLAB-SYNC-AND-OPS-RELEASE.md # Quy trình Dual-GitLab Sync & Ops Release
├── md-source/                   # 📥 CHỨA TẤT CẢ FILE MARKDOWN NGUỒN (SOURCE)
│   ├── ARCHITECTURE-REPORT.md   # Báo cáo mẫu tiếng Anh
│   ├── ARCHITECTURE-REPORT_VI.md# Báo cáo mẫu tiếng Việt
│   ├── ARCHITECTURE-REPORT_ZH.md# Báo cáo mẫu tiếng Trung
│   └── assets/                  # Hình ảnh sơ đồ dùng chung trong báo cáo
│       ├── aws-multi-account-architecture-a3.png
│       ├── aws-network-overview-a3.png
│       └── aws-routing-security-matrix-a3.png
├── pdf-output/                  # 📤 CHỨA TẤT CẢ FILE PDF ĐẦU RA (AUTOMATICALLY GENERATED)
│   ├── ARCHITECTURE-REPORT.pdf  # PDF kết quả tự động xuất
│   ├── ARCHITECTURE-REPORT_VI.pdf
│   └── ARCHITECTURE-REPORT_ZH.pdf
├── UPDATE-IMPACT-REPORT.md      # Báo cáo phân tích tác động tài liệu
├── md_to_pdf.py                 # Script Python xử lý tự động hàng loạt
├── requirements-md-to-pdf.txt   # Các thư viện Python phụ thuộc
└── README.md                    # Tài liệu hướng dẫn sử dụng
```

---

## ⚙️ 1. Cài đặt Môi trường Ban đầu (One-Time Setup)

### 🖥️ 1.1 Trên Windows (PowerShell / Command Prompt):
```cmd
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-md-to-pdf.txt
python -m playwright install chromium
```

### 🖥️ 1.2 Trên Linux / macOS (Terminal):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-md-to-pdf.txt
python3 -m playwright install chromium
```

---

## 🚀 2. Quy trình Biên dịch Hàng loạt (Batch Conversion Workflow)

Khi bạn **thêm mới**, **chỉnh sửa** hoặc **xóa** các file Markdown trong thư mục `md-source/`, chỉ cần chạy 1 câu lệnh duy nhất. Script sẽ tự động quét toàn bộ thư mục `md-source/` (bao gồm cả các thư mục con) và biên dịch tất cả thành file PDF trong `pdf-output/`.

### ⚡ Chuyển đổi TOÀN BỘ file Markdown trong `md-source/`:

* **Trên Windows:**
  ```powershell
  .\.venv\Scripts\python md_to_pdf.py md-source
  ```

* **Trên Linux / macOS:**
  ```bash
  ./.venv/bin/python3 md_to_pdf.py md-source
  ```

---

## 🎯 3. Quy trình Biên dịch Từng File Cụ thể (Single-File Conversion)

Nếu bạn chỉ muốn tạo PDF cho 1 file báo cáo nhất định trong `md-source/`:

* **Trên Windows:**
  ```powershell
  .\.venv\Scripts\python md_to_pdf.py md-source\FILE_NEU_CUA_BAN.md
  ```

* **Trên Linux / macOS:**
  ```bash
  ./.venv/bin/python3 md_to_pdf.py md-source/FILE_NEU_CUA_BAN.md
  ```

*(File PDF kết quả sẽ tự động lưu vào `pdf-output/FILE_NEU_CUA_BAN.pdf`).*

---

## 🛠️ 4. Tùy chỉnh Nâng cao khi Biên dịch (Advanced Options)

Bạn có thể truyền thêm các tham số tùy chỉnh khi cần:

| Thao tác | Câu lệnh mẫu (Linux/macOS) |
| --- | --- |
| **Xuất toàn bộ dạng Chiều ngang (Landscape):** | `./.venv/bin/python3 md_to_pdf.py md-source --landscape` |
| **Xuất khổ A3:** | `./.venv/bin/python3 md_to_pdf.py md-source --format A3` |
| **Xuất 1 file cụ thể sang tên khác:** | `./.venv/bin/python3 md_to_pdf.py md-source/report.md -o pdf-output/custom-name.pdf` |
| **Áp dụng CSS tuỳ chỉnh:** | `./.venv/bin/python3 md_to_pdf.py md-source --css custom.css` |

---

## 💡 5. Nguyên tắc Thêm Báo cáo Mới (Guidelines for New Reports)

1. **Thả file Markdown mới (`.md`) vào thư mục `md-source/`** (hoặc thư mục con bên trong `md-source/`).
2. **Nếu có hình ảnh mới**, hãy đặt hình ảnh vào `md-source/assets/` và liên kết tương đối trong Markdown:
   ```markdown
   ![Mô tả hình ảnh](assets/ten-hinhanh-moi.png)
   ```
3. **Chạy lệnh quét tự động:**
   ```bash
   ./.venv/bin/python3 md_to_pdf.py md-source
   ```
4. **Kiểm tra kết quả trong thư mục `pdf-output/`**.
