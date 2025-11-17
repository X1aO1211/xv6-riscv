// kernel/sieve.h
#ifndef SIEVE_H
#define SIEVE_H
#include "types.h"

enum { DEV_READS_MEM = 0, DEV_WRITES_MEM = 1 };

struct dma_event {
  uint64 seqno, ts_emit;
  uint16 dev_id;         // 1 = virtio-blk
  uint8  dir;            // DEV_READS_MEM / DEV_WRITES_MEM
  uint32 len;
  uint64 addr;           // kernel buffer address (optional but handy)
  int    pid;            // myproc()->pid at enqueue (or -1)
  char   proc_name[16];  // myproc()->name truncated
  uint32 blkno;          // block number (b->blockno)
};

// broker API used by virtio_disk.c
void   sieve_push(const struct dma_event *ev);
uint64 sieve_next_seq(void);

#endif

