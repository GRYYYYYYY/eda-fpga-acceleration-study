// glibc-only accounting of requested malloc/calloc/realloc traffic.
#define _GNU_SOURCE
#include <stdatomic.h>
#include <stddef.h>
#include <stdio.h>
extern void *__libc_malloc(size_t);
extern void *__libc_calloc(size_t,size_t);
extern void *__libc_realloc(void*,size_t);
static _Atomic unsigned long long calls,bytes;
static void add(size_t n) {
    atomic_fetch_add_explicit(&calls,1,memory_order_relaxed);
    atomic_fetch_add_explicit(&bytes,n,memory_order_relaxed);
}
void *malloc(size_t n) {add(n); return __libc_malloc(n);}
void *calloc(size_t n,size_t k) {add(n*k);return __libc_calloc(n,k);}
void *realloc(void *p,size_t n) {add(n);return __libc_realloc(p,n);}
__attribute__((destructor)) static void report(void) {
    fprintf(stderr,"ALLOC_REQUESTS %llu REQUESTED_BYTES %llu\n",(unsigned long long)calls,(unsigned long long)bytes);
}
