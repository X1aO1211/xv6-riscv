#ifndef SIEVE_H
#define SIEVE_H
#include "types.h"

enum { DEV_READS_MEM = 0, DEV_WRITES_MEM = 1 };

//event structure
struct dma_event {
  uint64 seqno, ts_emit;
  uint16 dev_id;         // 1 = virtio-blk
  uint8  dir;            // DEV_READS_MEM / DEV_WRITES_MEM
  uint32 len;
  uint64 addr;           // kernel buffer address
  int    pid;            
  char   proc_name[16];  // myproc()->name
  uint32 blkno;          // block number
};

// broker API for virtio_disk.c
void   sieve_push(const struct dma_event *ev);
uint64 sieve_next_seq(void);

#endif

