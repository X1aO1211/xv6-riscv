#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/fcntl.h"
#include "user/user.h"

#define BSIZE 1024

static void
usage(void)
{
    printf("usage:\n");
    printf("  iogen write <blocks> [file]\n");
    printf("  iogen read  <blocks> [file]\n");
    printf("  iogen rw    <blocks> [file]\n");
    exit(1);
}

static void
fillbuf(char *buf, int n, int seed)
{
    int i;
    for (i = 0; i < n; i++)
    {
        buf[i] = 'A' + ((i + seed) % 26);
    }
}

static void
do_write(char *file, int blocks)
{
    int fd;
    int i, n;
    char buf[BSIZE];
    int start, end;

    unlink(file); // make sure we start fresh
    fd = open(file, O_CREATE | O_RDWR);
    if (fd < 0)
    {
        printf("iogen: open %s failed\n", file);
        exit(1);
    }

    start = uptime();

    for (i = 0; i < blocks; i++)
    {
        fillbuf(buf, BSIZE, i);
        n = write(fd, buf, BSIZE);
        if (n != BSIZE)
        {
            printf("iogen: short write at block %d (n=%d)\n", i, n);
            close(fd);
            exit(1);
        }
    }

    close(fd);
    end = uptime();

    printf("iogen write: file=%s blocks=%d bytes=%d ticks=%d\n",
           file, blocks, blocks * BSIZE, end - start);
}

static void
do_read(char *file, int blocks)
{
    int fd;
    int i, n;
    char buf[BSIZE];
    int start, end;
    int total = 0;

    fd = open(file, O_RDONLY);
    if (fd < 0)
    {
        printf("iogen: open %s failed\n", file);
        exit(1);
    }

    start = uptime();

    for (i = 0; i < blocks; i++)
    {
        n = read(fd, buf, BSIZE);
        if (n < 0)
        {
            printf("iogen: read failed at block %d\n", i);
            close(fd);
            exit(1);
        }
        if (n == 0)
        {
            break; // EOF
        }
        total += n;
    }

    close(fd);
    end = uptime();

    printf("iogen read:  file=%s req_blocks=%d bytes=%d ticks=%d\n",
           file, blocks, total, end - start);
}

int main(int argc, char *argv[])
{
    int blocks;
    char *mode;
    char *file;

    if (argc < 3)
        usage();

    mode = argv[1];
    blocks = atoi(argv[2]);
    if (blocks <= 0)
        usage();

    if (argc >= 4)
        file = argv[3];
    else
        file = "iogen.dat";

    if (strcmp(mode, "write") == 0)
    {
        do_write(file, blocks);
    }
    else if (strcmp(mode, "read") == 0)
    {
        do_read(file, blocks);
    }
    else if (strcmp(mode, "rw") == 0)
    {
        do_write(file, blocks);
        do_read(file, blocks);
    }
    else
    {
        usage();
    }

    exit(0);
}