/* Filter the Common Crawl domain graph. argv: node_count targets.txt outdeg.bin
   stdin: "from\tto" lines. stdout: edges that point at a target. outdeg.bin: uint32 links-out per node. */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdint.h>
static char buf[1 << 24];
int main(int c, char **v) {
  uint32_t n = strtoul(v[1], 0, 10), x, a = 0, b = 0; int second = 0; ssize_t r;
  uint8_t *want = calloc(n, 1); uint32_t *deg = calloc(n, 4);
  FILE *f = fopen(v[2], "r"); while (fscanf(f, "%u", &x) == 1) if (x < n) want[x] = 1; fclose(f);
  static char out[1 << 20]; setvbuf(stdout, out, _IOFBF, sizeof out);
  while ((r = read(0, buf, sizeof buf)) > 0)
    for (ssize_t i = 0; i < r; i++) { char ch = buf[i];
      if (ch >= '0' && ch <= '9') { if (second) b = b * 10 + ch - '0'; else a = a * 10 + ch - '0'; }
      else if (ch == '\t') second = 1;
      else if (ch == '\n') { if (a < n) deg[a]++; if (b < n && want[b]) printf("%u\t%u\n", a, b); a = b = 0; second = 0; } }
  f = fopen(v[3], "wb"); fwrite(deg, 4, n, f); fclose(f); return 0;
}
