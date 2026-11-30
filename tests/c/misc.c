#include <stdlib.h>

struct point
{
  int x;
  int y;
};

int norm1(struct point p) { return p.x + p.y; }

int *alloc(void) { return malloc(sizeof(int)); }

int global_counter;

void tick(void) { global_counter++; }
