/* switch_case: a dense switch over 0..8 returning constants.
 * Stresses: how GCC lowers a switch. x86-64 uses a jump table (jmp rax) at -O0/-O1
 * and a lookup table of the return values from -O2; either table lives in .rodata,
 * which is reported separately and excluded from the .text size. */
int switch_case(int x) {
    switch (x) {
        case 0: return 11;
        case 1: return 23;
        case 2: return 5;
        case 3: return 98;
        case 4: return 42;
        case 5: return 7;
        case 6: return 61;
        case 7: return 3;
        case 8: return 77;
        default: return -1;
    }
}
