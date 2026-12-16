# Packed control with erasure correction

The packed real snapshot contains 15,795 cells of 16 bytes, including one padding float. The code adds 846 parity cells and reserves 48 protected bytes for the control header. This totals 266,304 bytes. A 1% loss of 16,641 cells erases 166 cells after rounding. A 5% loss erases 832. Both fit the guaranteed correction limit, even if any mixture of data and parity disappears. A larger loss exceeds the guarantee. The wrapper refuses more than 846 flagged erasures.

## How the code works

Each cell is split into eight 16-bit little-endian field elements. Every lane uses the same systematic Cauchy code over GF(2¹⁶). Field addition is XOR. The polynomial is $x^{16}+x^{12}+x^3+x+1$. The C module verifies that the generator 2 has period 65,535. Complex128 NumPy arrays in this control are containers for opaque data. Parity bytes can represent infinities or NaNs and must never be rounded, filtered or processed as floating-point numbers.

Let $D$ be the data coordinates 0 through 15,794, and $P$ the parity coordinates 15,795 through 16,640. In each lane, data $d_y$ determine the parity

$$
p_x = \sum_{y\in D}\frac{d_y}{x+y},\qquad x\in P.
$$

If $q$ data cells $J$ are missing, select any $q$ surviving parity cells $I$. They exist if at most 846 cells were erased. Subtract the known data contributions from those parity values to get residuals $r_x$. The remaining $q$ by $q$ coefficient matrix is Cauchy. Its determinant is nonzero because all coordinates in $I$ and $J$ are distinct. Its inverse can be applied without a cubic matrix solve.

$$
a_x=\frac{\prod_{y\in J}(x+y)}{\prod_{z\in I\setminus\{x\}}(x+z)},\qquad
b_y=\frac{\prod_{x\in I}(y+x)}{\prod_{z\in J\setminus\{y\}}(y+z)},\qquad
d_y=b_y\sum_{x\in I}\frac{a_x r_x}{x+y}.
$$

One way to obtain this formula is to multiply the rational function $\sum_{y\in J}d_y/(t+y)$ by $\prod_{y\in J}(t+y)$, interpolate the resulting polynomial of degree at most $q-1$ on $I$, then evaluate at each $y\in J$. All sums and products use the binary field.

## Which erasures are detectable?

The low-level `recover` function requires the erasure coordinates. In the experiment, the outer storage wrapper reserves an all-zero cell by applying one reversible XOR mask to each encoded cell. The implementation chooses a 64-bit key absent from the low half of every unmasked cell, then applies XOR to those low halves only. At least one of the 16,642 candidates 1 through 16,642 must be absent because the block contains only 16,641 cells. The key and its complement go in the protected control header. Exactly zero cells can then be located by testing all 16 bytes before undoing the XOR. This model assumes loss overwrites a complete cell with zero. It does not handle arbitrary silent corruption, partial-cell loss, or a damaged mask. Without that outer wrapper or a separate erasure indicator, numerical zero alone would be ambiguous.

Exact payload recovery preserves every intact decoder output. It does not raise intact capacity. The snapshot code incurs additional computation and temporary memory. It does not provide the same cost as an incremental field write. The byte budget counts persistent state only.

## Verification and cost

Run `python -B -m unittest -v test_erasure` in this folder on Linux with Python, NumPy and GCC available. The Python wrapper compiles the adjacent C file into a temporary shared library when imported. The seven tests include an independent polynomial-shift parity oracle, random byte inputs, legitimate zeros, special floating-point bit patterns, mixed erasures at the exact limit, and rejection above it. The oracle computes inverses by exponentiation without the C logarithm tables.

A local timing check on a shared host used NumPy's default generator seeded with 54888. Each trial drew 252,720 random bytes and a permutation of 16,641 coordinates. After two warmups, median wall times over 12 single-process trials were 66.5 ms to encode the full snapshot, 11.3 ms to recover 166 erasures and 57.1 ms to recover 832 erasures. These are indicative timings for the low-level wrapper only. They exclude compilation, obtaining erasure locations, the outer XOR mask, packing, fitting and querying.
