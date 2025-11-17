#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"
#include "kernel/sieve.h"

int main(void) {
  int fd = open("dev/sieve", 0);
  if (fd < 0) { fprintf(2, "dmamon: open dev/sieve failed\n"); exit(1); }

  struct dma_event ev;
  while (read(fd, &ev, sizeof ev) == sizeof ev) {
    printf("seq=%d ts=%d pid=%d name=%s dir=%s blk=%d len=%d addr=%p\n",
           (int)ev.seqno,                 // cast: xv6 printf lacks %ld
           (int)ev.ts_emit,
           ev.pid,
           ev.proc_name,                  // <-- plain %s (NO %-16s)
           ev.dir == DEV_READS_MEM ? "READS_MEM" : "WRITES_MEM",
           ev.blkno,
           ev.len,
           (void*)(uint64)ev.addr);       // cast to void* for %p
  }
  close(fd);
  exit(0);
}

