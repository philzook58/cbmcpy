#include <stdlib.h>

struct point
{
  int x;
  int y;
};

void swap(int *a, int *b)
{
  int t = *a;
  *a = *b;
  *b = t;
}

int swap_local(void)
{
  int x = 1, y = 2;
  swap(&x, &y);
  return x * 10 + y;
}

void move(struct point *p, int dx)
{
  p->x += dx;
}

int deref(int *p) { return *p; }

int get(int *a, int i) { return a[i]; }

void copy(char *dst, const char *src, int n)
{
  for(int i = 0; i < n; i++)
    dst[i] = src[i];
}

int *box(int v)
{
  int *p = malloc(sizeof(int));
  if(p)
    *p = v;
  return p;
}

int unbox(int v)
{
  int *p = box(v);
  if(!p)
    return 0;
  int r = *p;
  free(p);
  return r;
}

int low_byte(int x)
{
  unsigned char *b = (unsigned char *)&x;
  return b[0];
}

int local_array(void)
{
  int a[3] = {1, 2, 3};
  int *p = a + 1;
  return p[1];
}

int use_after_free(void)
{
  int *p = malloc(sizeof(int));
  if(!p)
    return 0;
  *p = 1;
  free(p);
  return *p;
}

int *dangling(void)
{
  int x = 1;
  return &x;
}

int read_dangling(void)
{
  int *p = dangling();
  return *p;
}

int norm1(struct point p) { return p.x + p.y; }

struct point make(int x, int y)
{
  struct point p = {x, y};
  p.y += 1;
  return p;
}
