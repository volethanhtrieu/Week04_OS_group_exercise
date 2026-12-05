# Lab 4: CPU and Thread Performance

## Objective

Parallelize a matrix multiplication program (C = A × B) with **POSIX threads** and
measure how performance changes with:

- the **number of threads** (1, 2, 4, 8), and
- the **number of vCPUs** given to the virtual machine (1, 2, 4).

The goal is to see when threads actually run in parallel, and when adding threads
only adds scheduling overhead.

## How it works

`run_work()` in `matmul.c` splits the N rows of C into equal, non-overlapping blocks,
one per thread. When N is not divisible by the thread count, the first `N % threads`
threads each take one extra row.

```
N = 65, 4 threads  ->  [0,17)  [17,33)  [33,49)  [49,65)
```

Each thread calls `multiply_rows()` on its own block. The main thread waits with
`pthread_join()`. No mutex is needed: A and B are only read, and each thread writes
only to its own rows of C.

The input data, multiplication kernel, checksum, timing code and compiler flags are
unchanged from the starter code.

## Project structure

```
lab4_starter/
├── matmul.c               # Multi-threaded program (the main work of this lab)
├── matmul_original.c      # Original sequential version, kept for reference
├── Makefile               # Builds ./matmul (gcc, -O2, -pthread)
├── verify.sh              # Checks that every thread count gives the same checksum
├── run_experiments.sh     # Runs 1/2/4/8 threads x 3 trials on the current VM
├── collect_results.py     # Computes medians and speedup, writes results/results.csv
├── plot.py                # Plots elapsed time vs. threads (SVG, plus PNG with matplotlib)
├── results_template.csv   # Required CSV format
├── HUONG_DAN.md           # Detailed guide in Vietnamese (setup, demo, discussion)
└── results/               # Generated output (ignored by git)
```

## Quick start

> Run all commands from **inside the `lab4_starter/` folder**.

```sh
make                       # build
./matmul 65 4              # usage: ./matmul MATRIX_SIZE THREADS
./verify.sh                # correctness check (expects checksum 09284bcb8d0d3932 for N=65)
```

The program prints:

| Field | Meaning |
|---|---|
| `checksum` | Fingerprint of the result; it must be the same for any thread count |
| `elapsed_s` | Wall-clock time of the computation |
| `cpu_s` | Total CPU time of all threads (`cpu_s / elapsed_s` ≈ threads running in parallel) |
| `voluntary_switches` / `involuntary_switches` | Context switches of this program |

## Running the experiments

1. Set the VM to 1 vCPU, boot it, and run `./run_experiments.sh 1536`.
2. Repeat for 2 and 4 vCPUs. Use the same N every time.
3. Summarize the results and plot them:

```sh
python3 collect_results.py   # -> results/results.csv
python3 plot.py              # -> results/elapsed_vs_threads.svg
```

Speedup is measured against 1 thread on the same VM: `S = T(1 thread) / T(t threads)`.

See `HUONG_DAN.md` for VM setup, demo tips and guidance on the discussion questions.
