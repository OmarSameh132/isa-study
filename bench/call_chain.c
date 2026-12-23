/* call_chain: one caller and two small callees.
 * leaf1 may be inlined; leaf2 is marked noinline so a real call always remains.
 * Stresses: calling convention cost: return-address handling (x86-64 call pushes it,
 * RISC-V jalr writes ra, which must then be saved), callee-saved registers, and
 * the auipc+jalr pair used for calls in an unlinked RISC-V object. */
long leaf1(long x) { return x * 3 + 1; }
__attribute__((noinline)) long leaf2(long x) { return x * x - 5; }
long call_chain(long x) { return leaf1(x) + leaf2(x + 1); }
