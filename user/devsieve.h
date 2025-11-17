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

#define EV_RING 256

static struct {
  struct spinlock lock;
  struct dma_event ev[EV_RING];
  uint32 head, tail;
  uint64 drops;
} sieve;

static int sieveread(int user_dst, uint64 dst, int n); // <-- forward declare

static void
sieveinit(void)
{
  static int inited;
  if (inited) return;
  inited = 1;

  initlock(&sieve.lock, "sieve");

  extern struct devsw devsw[];
  devsw[SIEVE].read  = sieveread;
  devsw[SIEVE].write = 0;
}

uint64
sieve_next_seq(void)
{
  static uint64 seq;
  return __sync_fetch_and_add(&seq, 1);
}

void
sieve_push(const struct dma_event *ev)
{
  sieveinit();
  acquire(&sieve.lock);
  if (sieve.tail - sieve.head >= EV_RING) {
    sieve.head++;
    sieve.drops++;
  }
  sieve.ev[sieve.tail % EV_RING] = *ev;
  sieve.tail++;
  wakeup(&sieve.head);
  release(&sieve.lock);
}

static int
sieveread(int user_dst, uint64 dst, int n)
{
  sieveinit();
  if (n < sizeof(struct dma_event))
    return -1;

  struct dma_event out;

  acquire(&sieve.lock);
  while (sieve.head == sieve.tail) {
    sleep(&sieve.head, &sieve.lock);  // block until an event arrives
  }
  out = sieve.ev[sieve.head % EV_RING];
  sieve.head++;
  release(&sieve.lock);

  if (either_copyout(user_dst, dst, (char*)&out, sizeof out) < 0)
    return -1;
  return sizeof out;
}

