/* Scalar functions for the z3 interpreter tests (no pointers). */
#include <stdint.h>

int max(int a, int b) { return a > b ? a : b; }

int abs_int(int x) { return x < 0 ? -x : x; }

int clamp(int x, int lo, int hi)
{
  if(x < lo)
    return lo;
  if(x > hi)
    return hi;
  return x;
}

/* Overflow-free floor average of two signed ints. */
int avg(int a, int b) { return (a & b) + ((a ^ b) >> 1); }

unsigned popcount(unsigned x)
{
  unsigned n = 0;
  while(x)
  {
    x &= x - 1;
    n++;
  }
  return n;
}

int sumn(int n)
{
  int sum = 0;
  for(int i = 1; i <= n; i++)
    sum += i;
  return sum;
}

unsigned wrap(unsigned a, unsigned b) { return a - b; }

int sdiv(int a, int b) { return a / b; }
int smod(int a, int b) { return a % b; }
unsigned udiv(unsigned a, unsigned b) { return a / b; }

int8_t narrow(int x) { return (int8_t)x; }
long widen(int x) { return x; }
unsigned long widen_u(unsigned x) { return x; }
int sar(int x, int k) { return x >> k; }
unsigned shl(unsigned x, unsigned k) { return x << k; }
_Bool nonzero(int x) { return x; }

int arr_sum(void)
{
  int a[4] = {1, 2, 3, 4};
  a[2] = 10;
  return a[0] + a[1] + a[2] + a[3];
}

int twice(int x) { return x + x; }
int call_twice(int x) { return twice(x) + 1; }
