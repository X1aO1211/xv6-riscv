// kernel/devsieve.c
// driver
#include "types.h"
#include "param.h"
#include "spinlock.h"
#include "sleeplock.h"
#include "fs.h"
#include "file.h"
#include "riscv.h"
#include "defs.h"
#include "proc.h"
#include "sieve.h"

#define EV_RING  1024  // number of buffered events

static int sieveread(int user_dst, uint64 dst, int n);

static struct {
  struct spinlock lock;
  struct dma_event ev[EV_RING];
  uint32 head;   // next to read
  uint32 tail;   // next to write
  uint64 drops;  // how many we dropped due to full ring
} sieve;

static int inited = 0;

//similar to console.c
static void
sieveinit(void)
{
  if (inited) return;
  initlock(&sieve.lock, "sieve");
  inited = 1;

  // register read handler in devsw
  extern struct devsw devsw[];
  devsw[SIEVE].read  = sieveread;
  devsw[SIEVE].write = 0;
}

// generate next seq num
uint64
sieve_next_seq(void)
{
  static uint64 seq;
  return __sync_fetch_and_add(&seq, 1);
}

// push a new event into the ring
// sleep if buffer empty
void
sieve_push(const struct dma_event *ev)
{
  if (!inited) sieveinit();

  acquire(&sieve.lock);
  uint32 n = sieve.tail - sieve.head;
  //check if buffer is full
  if (n >= EV_RING) {
    // drop the oldest one
    sieve.head++;
    sieve.drops++;
  }
  sieve.ev[sieve.tail % EV_RING] = *ev;
  sieve.tail++;
  wakeup(&sieve.head);   // wake readers waiting in sieveread()
  release(&sieve.lock);
}

// Copy one event to user (blocking until available).
int
sieveread(int user_dst, uint64 dst, int n)
{
  if (!inited) sieveinit();

  if (n < sizeof(struct dma_event))
    return -1;

  struct dma_event out;

  acquire(&sieve.lock);
  while (sieve.head == sieve.tail) {
    // nothing to read: sleep until someone pushes
    sleep(&sieve.head, &sieve.lock);
  }
  out = sieve.ev[sieve.head % EV_RING];
  sieve.head++;
  release(&sieve.lock);

  // copy exactly one event to user buffer
  if (either_copyout(user_dst, dst, (char*)&out, sizeof(out)) < 0)
    return -1;
  return sizeof(out);
}

