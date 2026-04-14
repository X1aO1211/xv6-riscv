#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/fcntl.h"
#include "user/user.h"

#define BSIZE 1024

static void
usage(void)
{
    printf("usage:\n");
    printf("  iogen write <blocks> [file] [repeat]\n");
    printf("  iogen read  <blocks> [file] [repeat]\n");
    printf("  iogen rw    <blocks> [file] [repeat]\n");
    exit(1);
}

static void
fillbuf(char *buf, int n, int seed)
{
    int i;
    for (i = 0; i < n; i++)
        buf[i] = 'A' + ((i + seed) % 26);
}

static void
print_result(char *phase, char *file, int blocks_req, int bytes_done, int start, int end, int iter)
{
    printf("IOGEN phase=%s iter=%d file=%s blocks=%d bytes=%d start=%d end=%d ticks=%d\n",
           phase, iter, file, blocks_req, bytes_done, start, end, end - start);
}

static void
do_write_once(char *file, int blocks, int iter)
{
    int fd;
    int i, n;
    int start, end;
    char buf[BSIZE];

    unlink(file);   // start fresh each time
    fd = open(file, O_CREATE | O_RDWR);
    if (fd < 0) {
        printf("iogen: open %s failed\n", file);
        exit(1);
    }

    start = uptime();

    for (i = 0; i < blocks; i++) {
        fillbuf(buf, BSIZE, i);
        n = write(fd, buf, BSIZE);
        if (n != BSIZE) {
            printf("iogen: short write at block %d (n=%d)\n", i, n);
            close(fd);
            exit(1);
        }
    }

    close(fd);
    end = uptime();

    print_result("write", file, blocks, blocks * BSIZE, start, end, iter);
}

static void
do_read_once(char *file, int blocks, int iter)
{
    int fd;
    int i, n;
    int start, end;
    int total = 0;
    char buf[BSIZE];

    fd = open(file, O_RDONLY);
    if (fd < 0) {
        printf("iogen: open %s failed\n", file);
        exit(1);
    }

    start = uptime();

    for (i = 0; i < blocks; i++) {
        n = read(fd, buf, BSIZE);
        if (n < 0) {
            printf("iogen: read failed at block %d\n", i);
            close(fd);
            exit(1);
        }
        if (n == 0)
            break;   // EOF
        total += n;
    }

    close(fd);
    end = uptime();

    print_result("read", file, blocks, total, start, end, iter);
}

int
main(int argc, char *argv[])
{
    int blocks;
    int repeat = 1;
    int i;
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

    if (argc >= 5) {
        repeat = atoi(argv[4]);
        if (repeat <= 0)
            usage();
    }

    if (strcmp(mode, "write") == 0) {
        for (i = 1; i <= repeat; i++)
            do_write_once(file, blocks, i);
    } else if (strcmp(mode, "read") == 0) {
        for (i = 1; i <= repeat; i++)
            do_read_once(file, blocks, i);
    } else if (strcmp(mode, "rw") == 0) {
        for (i = 1; i <= repeat; i++) {
            do_write_once(file, blocks, i);
            do_read_once(file, blocks, i);
        }
    } else {
        usage();
    }

    exit(0);
}