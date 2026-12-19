#include <stdio.h>
#include "runtime_putint.h"

/*
 * Verification-only implementation of putint().
 * It prints the decimal value without a trailing newline (SysY convention)
 * and returns 0, matching the call sites emitted by the code generator.
 * This file is NOT part of the submitted compiler sources; it is only linked
 * into the generated IR (or the clang-compiled reference C program) while
 * checking execution semantics.
 */
int putint(int value)
{
    printf("%d", value);
    fflush(stdout);
    return 0;
}
