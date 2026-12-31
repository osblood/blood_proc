/* What glibc has and macOS does not, under the same names: see box.blood. */
#ifdef __APPLE__
#include <malloc/malloc.h>
#include <stddef.h>

/* Its heaps are not one for each thread. */
int mallopt(int what, int value) { (void)what; (void)value; return 1; }
int malloc_trim(size_t keep) { (void)keep; return malloc_zone_pressure_relief(NULL, 0) > 0; }
#endif
