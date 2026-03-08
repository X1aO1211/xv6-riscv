// kernel/sieve.h
#ifndef SIEVE_H
#define SIEVE_H

#include "types.h"

enum {
  DEV_READS_MEM = 0,
  DEV_WRITES_MEM = 1,
};

enum {
  DMA_ISSUE = 0,
  DMA_COMPLETE = 1,
};

struct dma_event {
  uint64 seqno;
  uint64 ts_emit;
  int    pid;
  char   proc_name[16];
  int    dir;
  uint   blkno;
  uint   len;
  uint64 addr;
  int    etype;   // ISSUE or COMPLETE
};

void   sieve_push(const struct dma_event *ev);
uint64 sieve_next_seq(void);

#endif

