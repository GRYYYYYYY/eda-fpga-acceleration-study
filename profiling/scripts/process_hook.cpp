// Sample an entire single-worker PIE executable. Run separately from timings.
extern "C" int profile_begin();
extern "C" int profile_end(const char*);
__attribute__((constructor)) static void begin_capture() { profile_begin(); }
__attribute__((destructor)) static void end_capture() { profile_end("process.pc"); }
