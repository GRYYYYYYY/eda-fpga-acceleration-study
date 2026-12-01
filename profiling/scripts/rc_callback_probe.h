#pragma once
#include <cstdint>
#include <cstdio>
#include <ctime>

// Each site uses a deterministic uniform sample of roughly 1/64 calls.
struct CallbackCounter {
    const char* name;
    std::uint32_t rng;
    std::uint64_t calls = 0, observed = 0, nanoseconds = 0;
    ~CallbackCounter() {
        std::fprintf(stderr,"RC_CALLBACK %s %llu %llu %llu\n",name,
                     (unsigned long long)calls,(unsigned long long)observed,
                     (unsigned long long)nanoseconds);
    }
};
struct CallbackTimer {
    CallbackCounter& site;
    std::uint64_t start = 0;
    static std::uint64_t now() {
        timespec t{};
        clock_gettime(CLOCK_MONOTONIC,&t);
        return std::uint64_t(t.tv_sec)*1000000000+t.tv_nsec;
    }
    explicit CallbackTimer(CallbackCounter& s): site(s) {
        ++site.calls;
        site.rng = site.rng * 1664525u + 1013904223u;
        if ((site.rng >> 26)==0) { ++site.observed; start=now(); }
    }
    ~CallbackTimer() { if (start) site.nanoseconds += now()-start; }
};
static CallbackCounter measure_site{"measureRC",12345}, store_site{"computeAndStoreRC",54321},
                       diag_site{"measureDiagOU",631}, resistance_site{"computeResDist_call",811};
