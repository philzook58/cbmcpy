int inc(int x)
__CPROVER_requires(x < 100)
__CPROVER_ensures(__CPROVER_return_value == x + 1)
{
  return x + 1;
}

void bump(int *p)
__CPROVER_requires(__CPROVER_rw_ok(p, sizeof(int)))
__CPROVER_assigns(*p)
{
  *p = *p + 1;
}
