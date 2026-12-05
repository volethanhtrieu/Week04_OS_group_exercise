# Lab 4 — CPU and Thread Performance: Hướng dẫn chạy

> **Quan trọng:** Mọi lệnh trong hướng dẫn này đều phải chạy **bên trong thư mục `lab4_starter/`**. Hãy `cd` vào thư mục này trước (ví dụ `cd đường/dẫn/tới/lab4_starter`), rồi mới chạy demo.

## 1. Các file trong thư mục `lab4_starter/`

| File | Vai trò |
|---|---|
| `matmul.c` | Chương trình đã sửa: `run_work()` dùng POSIX threads (pthread) |
| `matmul_original.c` | Bản gốc tuần tự (giữ để đối chiếu, **không** được build) |
| `Makefile` | Giữ nguyên như đề cho (`-std=c11 -O2 -Wall -Wextra -Wpedantic -pthread`) |
| `verify.sh` | Kiểm tra checksum: mọi số thread phải ra cùng checksum |
| `run_experiments.sh` | Chạy thí nghiệm cho cấu hình VM **hiện tại** (1, 2, 4, 8 thread × 3 lần) |
| `collect_results.py` | Gom kết quả, tính median và speedup, ghi `results/results.csv` |
| `plot.py` | Vẽ đồ thị elapsed time theo số thread (mỗi đường là một cấu hình vCPU) |
| `results_template.csv` | Mẫu CSV của đề (`results/results.csv` có cùng định dạng) |

---

## 2. Cách chương trình chia việc (phần cần giải thích khi demo)

Chỉ sửa hàm `run_work()` và thêm một struct, một hàm worker. Hàm sinh input, `multiply_rows()`, checksum, phần đo thời gian và cờ biên dịch **giữ nguyên**.

```c
typedef struct { const problem_t *p; size_t first, last; } worker_arg_t;

static void *worker(void *arg) {           // hàm chạy trong mỗi thread
    const worker_arg_t *w = arg;
    multiply_rows(w->p, w->first, w->last); // tính các hàng [first, last) của C
    return NULL;
}
```

`run_work(p, workers)` làm như sau:

1. **`workers == 1`**: main thread tự gọi `multiply_rows(p, 0, n)`, giống bản gốc.
2. **`workers > 1`**: chia `n` hàng của C thành `workers` đoạn liên tiếp, không giao nhau:
   - `base = n / workers`, `rem = n % workers`
   - Thread `t` nhận `base + (t < rem ? 1 : 0)` hàng, bắt đầu từ chỗ thread trước kết thúc.
   - Ví dụ N = 65, 4 thread: 17, 16, 16, 16 hàng, tức `[0,17) [17,33) [33,49) [49,65)`. Mọi hàng đều được tính, và không hàng nào bị tính hai lần.
3. Tạo các thread bằng `pthread_create()`, mỗi thread nhận một `worker_arg_t` riêng (mảng `args[]`, không dùng chung biến).
4. Main thread **không tính toán**, chỉ chờ bằng `pthread_join()` cho đến khi **tất cả** thread xong, rồi mới trả về. Nhờ vậy `main()` dừng đồng hồ đo sau khi phép nhân hoàn tất.
5. Nếu `pthread_create()` lỗi, vẫn `join` các thread đã tạo rồi trả về `-1`.

**Vì sao không cần mutex?** Ma trận A và B chỉ được **đọc**. Mỗi thread chỉ **ghi** vào các hàng của C thuộc về nó, nên không có hai thread nào ghi cùng một vùng nhớ, tức không có race condition. Đồng bộ duy nhất cần có là `pthread_join()`.

---

## 3. Build và kiểm tra tính đúng đắn

```bash
make
./matmul 65 1
./matmul 65 4
```

Hai lệnh phải in cùng `checksum=09284bcb8d0d3932` (checksum tuần tự chuẩn của đề với N = 65).

Kiểm tra tự động với nhiều số thread (2, 3, 4, 5, 7, 8, 16, 32), kể cả trường hợp N không chia hết cho số thread:

```bash
chmod +x *.sh
./verify.sh          # N = 65, so với checksum chuẩn
./verify.sh 1536     # kiểm tra với kích thước dùng trong thí nghiệm
```

Kết quả mong đợi: dòng cuối là `=> All checksums MATCH.`

Ghi lại checksum tuần tự của N = 1536. Trên máy thử, nó là `b93dafc2091a2325`, trùng với ví dụ trong đề.

---

## 4. Ý nghĩa các dòng chương trình in ra

```
matrix_size=1536          # kích thước N
threads=4                 # số thread tính toán
checksum=b93dafc2091a2325 # "dấu vân tay" của kết quả; phải giống nhau với cùng N
elapsed_s=0.541333        # thời gian thực (wall-clock) của phần tính toán
cpu_s=2.158143            # tổng CPU time của cả process (cộng mọi thread)
voluntary_switches=2      # context switch tự nguyện (vd: main thread chờ trong pthread_join)
involuntary_switches=25   # context switch bị ép (scheduler hết time slice, giành CPU)
```

- Thời gian đo **bao gồm** tạo và join thread, **không gồm** khởi tạo ma trận và tính checksum.
- `cpu_s / elapsed_s` ≈ số thread **thực sự chạy song song** trung bình. Ví dụ ở trên: 2.16 / 0.54 ≈ 4, tức 4 thread chạy đồng thời trên 4 CPU.
- Số context switch chỉ tính cho chương trình này, không phải cho toàn hệ thống.

---

## 5. Chuẩn bị VM (làm 3 lần: 1, 2, 4 vCPU)

1. **Tắt hẳn VM** (Shut down, không dùng Save state hay Suspend).
2. Đổi số CPU trong phần mềm ảo hóa:
   - **VirtualBox**: Settings → System → Processor → *Processor(s)*
   - **VMware**: VM Settings → Hardware → Processors → *Number of processor cores*
3. Giữ nguyên RAM và các thiết lập khác. Đóng các ứng dụng không cần thiết trên cả máy host lẫn VM.
4. Bật VM, rồi kiểm tra:
   ```bash
   nproc
   lscpu
   ```
   `nproc` phải in đúng 1, 2 hoặc 4.

---

## 6. Chạy thí nghiệm

Trên **mỗi** cấu hình vCPU, chạy:

```bash
./run_experiments.sh 1536
```

Script sẽ:
- tự đọc số vCPU bằng `nproc`;
- chạy `./matmul 1536 t` với t = 1, 2, 4, 8, mỗi cấu hình 3 lần;
- lưu output đầy đủ vào `results/cpu<p>_thr<t>.txt` (ví dụ `results/cpu2_thr4.txt`) và thông tin `lscpu` vào `results/vm_cpu<p>_info.txt`;
- in tóm tắt từng lần chạy ra màn hình.

Sau 3 lần (1, 2, 4 vCPU), thư mục `results/` có đủ **12 cấu hình**:

| VM | 1 thread | 2 threads | 4 threads | 8 threads |
|---|---|---|---|---|
| 1 vCPU | cpu1_thr1 | cpu1_thr2 | cpu1_thr4 | cpu1_thr8 |
| 2 vCPU | cpu2_thr1 | cpu2_thr2 | cpu2_thr4 | cpu2_thr8 |
| 4 vCPU | cpu4_thr1 | cpu4_thr2 | cpu4_thr4 | cpu4_thr8 |

> **Lưu ý:**
> - Nếu chạy 1 thread mất **dưới khoảng 0.5 giây**, hãy tăng N (vd `./run_experiments.sh 2048`). Khi đã chọn N thì **phải dùng cùng N cho cả 12 cấu hình**.
> - Thư mục `results/` nằm trong VM. Nếu dùng cùng một VM thì file được giữ qua các lần đổi vCPU. Đừng xóa thư mục giữa các lần.
> - Muốn chạy 5 lần thay vì 3: `./run_experiments.sh 1536 5`

---

## 7. Tổng hợp kết quả và vẽ đồ thị

```bash
python3 collect_results.py
python3 plot.py
```

`collect_results.py`:
- tính **median** của elapsed, cpu và hai loại context switch qua các lần chạy;
- tính **speedup** so với chính 1 thread trên cùng VM: `S(p,t) = T(p,1) / T(p,t)`;
- kiểm tra mọi lần chạy có **cùng checksum** và **cùng N** hay không;
- ghi `results/results.csv` theo đúng mẫu `results_template.csv`;
- in bảng tóm tắt, có thêm cột `cpu/elap`:

```
vCPU thr elapsed(s)   cpu(s) cpu/elap    vol   invol speedup
------------------------------------------------------------
   1   1     ...
   ...
Checksum: all runs MATCH (b93dafc2091a2325)
```

`plot.py` vẽ đồ thị **median elapsed time theo số thread**, mỗi đường là một cấu hình vCPU:
- `results/elapsed_vs_threads.svg`: luôn được tạo, mở bằng trình duyệt (`xdg-open results/elapsed_vs_threads.svg`);
- `results/elapsed_vs_threads.png`: chỉ được tạo nếu có matplotlib (`sudo apt install python3-matplotlib`).

---

## 8. Hướng dẫn trả lời câu hỏi thảo luận

Trước khi chạy thí nghiệm, hãy viết **dự đoán**, rồi dùng bảng ở bước 7 để kiểm chứng.

### Câu 1: 1 vCPU, tăng từ 1 lên 4 thread
- **Xem:** elapsed, cpu/elap, involuntary_switches của `cpu1_thr1` so với `cpu1_thr4`.
- **Dự đoán:** elapsed gần như không đổi, có thể chậm hơn một chút. cpu/elap ≈ 1. involuntary_switches tăng.
- **Giải thích:** chỉ có 1 CPU nên 4 thread **không thể chạy đồng thời**. Linux chia sẻ thời gian (time-sharing): scheduler (CFS) cho mỗi thread chạy một time slice rồi ép nó nhường CPU (involuntary context switch). Tổng khối lượng công việc không đổi, chỉ cộng thêm chi phí context switch.

### Câu 2: 1 thread, tăng từ 1 lên 4 vCPU
- **Xem:** `cpu1_thr1`, `cpu2_thr1`, `cpu4_thr1`.
- **Dự đoán:** elapsed gần như bằng nhau.
- **Giải thích:** chương trình tuần tự chỉ có **một luồng thực thi**, nên tại mỗi thời điểm chỉ dùng được 1 CPU. Các vCPU còn lại để trống. Có thể nhanh hơn chút vì tiến trình nền chạy trên CPU khác nên ít bị chen ngang (involuntary giảm). Muốn dùng nhiều CPU, **chương trình** phải tự chia việc thành nhiều thread.

### Câu 3: 2 và 4 thread trên VM 2 vCPU và 4 vCPU
- **Xem:** speedup và cpu/elap của `cpu2_thr2`, `cpu2_thr4`, `cpu4_thr2`, `cpu4_thr4`.
- **Dự đoán:**
  - 2 vCPU: 2 thread có speedup ≈ 1.8–2. 4 thread không tốt hơn 2 thread.
  - 4 vCPU: 2 thread có speedup ≈ 2. 4 thread có speedup ≈ 3–4.
- **Giải thích:** song song thật sự chỉ xảy ra khi có **nhiều thread và nhiều vCPU**. Số thread chạy cùng lúc tối đa là `min(threads, vCPU)`.
- **Bằng chứng từ CPU time:** cpu_s gần như không đổi (cùng khối lượng việc) trong khi elapsed giảm, nên `cpu_s > elapsed_s`. Điều đó chỉ có thể xảy ra khi nhiều thread cùng chạy trên nhiều CPU. Trên 1 vCPU, cpu/elap luôn ≈ 1.

### Câu 4: 4 vCPU, 4 thread so với 8 thread
- **Xem:** elapsed, involuntary_switches của `cpu4_thr4` so với `cpu4_thr8`.
- **Dự đoán:** 8 thread **không nhanh hơn** 4 thread, có thể bằng hoặc chậm hơn một chút. involuntary_switches tăng.
- **Giải thích:** chỉ có 4 vCPU, nên tối đa 4 thread chạy cùng lúc. 4 thread còn lại phải chờ và luân phiên, sinh thêm context switch. Thêm thread **không phải lúc nào cũng** tăng hiệu năng.
- **Cẩn thận:** số context switch tăng **đi kèm** với chênh lệch thời gian nhưng **không chứng minh** đó là nguyên nhân. Các nguyên nhân khác có thể có nhưng **chưa được kiểm chứng**: tranh chấp cache hoặc băng thông bộ nhớ; vCPU không phải lõi vật lý riêng (có thể là hyper-thread, hoặc host đang chạy việc khác); chia việc lệch khi số thread không chia đều cho số CPU.

> Các nhóm không cần ra cùng một speedup. Host, phần mềm ảo hóa và kiến trúc CPU đều ảnh hưởng. Hãy phân biệt **điều số liệu cho thấy** với **giả thuyết giải thích**.

---

## 9. Mẹo khi demo trên lớp

- Chuẩn bị sẵn VM, `make`, và `results/` đã có đủ dữ liệu.
- Khi giảng viên yêu cầu đổi số thread, **dự đoán trước** (dựa vào `nproc` và bảng ở trên), rồi mới chạy, ví dụ:
  ```bash
  nproc
  ./matmul 1536 1
  ./matmul 1536 4
  ./matmul 1536 8
  ```
- Để xem nhanh hiệu ứng "ít CPU" mà không tắt VM, có thể ghim tiến trình vào 1 CPU: `taskset -c 0 ./matmul 1536 4`. Đây **chỉ để minh họa**. Số liệu chính thức phải lấy từ VM được cấu hình 1, 2, 4 vCPU.
- Chuẩn bị nộp: mã nguồn (`matmul.c`, `Makefile`), N và các cấu hình VM đã dùng, `results/results.csv`, đồ thị, và câu trả lời ngắn cho 4 câu hỏi thảo luận.
