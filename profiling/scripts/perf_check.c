#include <errno.h>
#include <linux/perf_event.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
int main(void){
 struct perf_event_attr a={0};a.size=sizeof(a);a.type=PERF_TYPE_HARDWARE;
 a.config=PERF_COUNT_HW_CACHE_MISSES;a.exclude_kernel=1;a.exclude_hv=1;
 int fd=syscall(__NR_perf_event_open,&a,0,-1,-1,0);
 if(fd<0){perror("perf_event_open cache-misses");return 1;}close(fd);puts("available");return 0;
}
