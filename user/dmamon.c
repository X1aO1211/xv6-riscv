#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/sieve.h"
#include "user/user.h"
#include "kernel/fcntl.h"

int main(void)
{
  int fd = open("dev/sieve", O_RDONLY);
  if (fd < 0)
  {
    fprintf(2, "dmamon: open dev/sieve failed\n");
    exit(1);
  }

  while (1)
  {
    struct dma_event ev;
    int n = read(fd, &ev, sizeof(ev));
    if (n != sizeof(ev))
    {
      fprintf(2, "dmamon: short read %d\n", n);
      break;
    }

    if (strcmp(ev.proc_name, "dmamon") == 0)
      continue;

    printf("seq=%ld ts=%ld pid=%d name=%s type=%s dir=%s blk=%d len=%d addr=0x%lx\n",
           ev.seqno,
           ev.ts_emit,
           ev.pid,
           ev.proc_name,
           ev.etype == DMA_ISSUE ? "ISSUE" : "COMPLETE",
           ev.dir == DEV_READS_MEM ? "READS_MEM" : "WRITES_MEM",
           ev.blkno,
           ev.len,
           ev.addr);
  }

  close(fd);
  exit(0);
}
