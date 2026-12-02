#pragma once
extern "C" {
#define OBS __attribute__((weak))
void OBS p6_reset();
void OBS p6_owner(const void*, int, int);
void OBS p6_merge(const void*, const void*);
void OBS p6_begin(int, int);
void OBS p6_entry(int, int, double);
void OBS p6_node(int, const char*, double, double);
void OBS p6_edge(const void*, int, int, double, int);
}
extern "C" int OBS p6_detail();
extern "C" void OBS p6_lite(const double*,int);
