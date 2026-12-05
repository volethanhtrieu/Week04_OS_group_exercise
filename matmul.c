#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>

/* A and BT are read-only during computation. C stores the result. */
typedef struct {
    size_t n;
    const uint32_t *a;
    const uint32_t *bt;   /* B stored transposed for contiguous reads */
    uint32_t *c;
} problem_t;

/* Compute rows [first, last) of C = A * B. Do not change the kernel. */
static void multiply_rows(const problem_t *p, size_t first, size_t last)
{
    const size_t n = p->n;
    for (size_t i = first; i < last; ++i) {
        for (size_t j = 0; j < n; ++j) {
            uint32_t sum = 0;
            for (size_t k = 0; k < n; ++k)
                sum += p->a[i*n + k] * p->bt[j*n + k];
            p->c[i*n + j] = sum;
        }
    }
}

/* Upper bound on computing threads; main() already rejects THREADS > 32. */
#define MAX_WORKERS 32

/* Argument for one computing thread: it owns rows [first, last) of C. */
typedef struct {
    const problem_t *p;
    size_t first;
    size_t last;
} worker_arg_t;

/* Thread entry point: compute this thread's own block of rows. */
static void *worker(void *arg)
{
    const worker_arg_t *w = arg;
    multiply_rows(w->p, w->first, w->last);
    return NULL;
}

/* Divide the n rows of C into `workers` contiguous, disjoint ranges.
 * Every thread gets base = n / workers rows; the first rem = n % workers
 * threads get one extra row, so all n rows are covered exactly once even
 * when n is not divisible by workers (e.g. n = 65, workers = 4 gives
 * 17, 16, 16, 16 rows). The main thread only creates and joins the
 * computing threads; it does not take a row range itself.
 */
static int run_work(const problem_t *p, size_t workers)
{
    if (workers == 1) {                 /* sequential case: main thread computes */
        multiply_rows(p, 0, p->n);
        return 0;
    }
    if (workers > MAX_WORKERS || workers > p->n) {
        fprintf(stderr, "Invalid number of workers: %zu\n", workers);
        return -1;
    }

    pthread_t threads[MAX_WORKERS];
    worker_arg_t args[MAX_WORKERS];
    const size_t base = p->n / workers;
    const size_t rem = p->n % workers;
    size_t next = 0, created = 0;
    int status = 0;

    for (size_t t = 0; t < workers; ++t) {
        const size_t rows = base + (t < rem ? 1 : 0);
        args[t].p = p;
        args[t].first = next;
        args[t].last = next + rows;
        next += rows;

        int err = pthread_create(&threads[t], NULL, worker, &args[t]);
        if (err) {
            fprintf(stderr, "pthread_create failed for thread %zu: %s\n",
                    t, strerror(err));
            status = -1;
            break;                      /* still join the threads already started */
        }
        ++created;
    }

    /* Wait for every computing thread before the caller stops the timers. */
    for (size_t t = 0; t < created; ++t) {
        int err = pthread_join(threads[t], NULL);
        if (err) {
            fprintf(stderr, "pthread_join failed for thread %zu: %s\n",
                    t, strerror(err));
            status = -1;
        }
    }
    return status;
}

/* Provided input, timing and result checks. */
static double seconds_between(struct timespec a, struct timespec b)
{
    return (double)(b.tv_sec-a.tv_sec) + (double)(b.tv_nsec-a.tv_nsec)/1e9;
}

static int parse_size(const char *s, size_t low, size_t high, size_t *value)
{
    char *end;
    errno = 0;
    if (!s[0] || s[0] < '0' || s[0] > '9') return -1;
    unsigned long n = strtoul(s, &end, 10);
    if (errno || *end || n < low || n > high) return -1;
    *value = (size_t)n;
    return 0;
}

static uint64_t checksum(const uint32_t *c, size_t count)
{
    uint64_t h = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < count; ++i) {
        h ^= (uint64_t)c[i];
        h *= UINT64_C(1099511628211);
    }
    return h;
}

int main(int argc, char **argv)
{
    size_t n, workers;
    if (argc != 3 || parse_size(argv[1], 1, 4096, &n) ||
        parse_size(argv[2], 1, 32, &workers) || workers > n) {
        fprintf(stderr, "Usage: %s MATRIX_SIZE THREADS (1..4096, 1..32, THREADS <= MATRIX_SIZE)\n", argv[0]);
        return EXIT_FAILURE;
    }

    const size_t count = n*n;
    uint32_t *a = malloc(count*sizeof *a);
    uint32_t *bt = malloc(count*sizeof *bt);
    uint32_t *c = calloc(count, sizeof *c);
    if (!a || !bt || !c) {
        fprintf(stderr, "Allocation failed.\n");
        free(a); free(bt); free(c);
        return EXIT_FAILURE;
    }

    /* Deterministic inputs; every run with the same n uses the same matrices. */
    for (size_t i = 0; i < n; ++i)
        for (size_t j = 0; j < n; ++j) {
            a[i*n+j] = (uint32_t)((3*i+5*j+1)%16);
            bt[j*n+i] = (uint32_t)((7*i+11*j+3)%16);
        }
    const problem_t p = { n, a, bt, c };
    struct timespec wall0, wall1, cpu0, cpu1;
    struct rusage r0, r1;
    int status = EXIT_FAILURE;

    /* Measure the computation, including any thread creation and joins. */
    if (getrusage(RUSAGE_SELF, &r0) ||
        clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &cpu0) ||
        clock_gettime(CLOCK_MONOTONIC, &wall0)) {
        perror("Measurement start");
        goto cleanup;
    }
    if (run_work(&p, workers)) goto cleanup;
    if (clock_gettime(CLOCK_MONOTONIC, &wall1) ||
        clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &cpu1) ||
        getrusage(RUSAGE_SELF, &r1)) {
        perror("Measurement end");
        goto cleanup;
    }

    printf("matrix_size=%zu\nthreads=%zu\n", n, workers);
    printf("checksum=%016" PRIx64 "\n", checksum(c, count));
    printf("elapsed_s=%.6f\n", seconds_between(wall0, wall1));
    printf("cpu_s=%.6f\n", seconds_between(cpu0, cpu1));
    printf("voluntary_switches=%ld\n", r1.ru_nvcsw-r0.ru_nvcsw);
    printf("involuntary_switches=%ld\n", r1.ru_nivcsw-r0.ru_nivcsw);
    status = EXIT_SUCCESS;

cleanup:
    free(a); free(bt); free(c);
    return status;
}
