# How one patch holds the ordinary and complementary products

## Invariant

For key $k$, let $r=8k/\|k\|$, append the first 33 coordinates of $(r+\operatorname{roll}_{17}r)/\sqrt{2}$, and apply $\exp(1.25i\cdot)$ to the resulting 97 real coordinates. Call this phase column $z$. Pack the 64 signs as $y=v_{0:32}+i v_{32:64}$. Every vector $u=[z;y]$ has squared norm 161.

HME's original aligned FFT pattern writes a column-reversed $uu^H$ after squared-norm compensation in exact arithmetic. The experiment uses a single aligned site with neither Hann taper nor decay. If $W$ is the physical 129 × 129 patch, define $F_{ab}=W_{a,(-b)\bmod 129}$. In ordinary consolidation, $F=M$ is Hermitian up to roundoff. The existing moment read explicitly projects onto that Hermitian part.

Define a real-linear packing map $\mathcal L(P,D)$ into a Hermitian matrix $S$. Use lower-triangular row order, traversing rows from 0 to 128, then ascending columns below the diagonal. The first 4,753 strict-lower entries contain the lower triangle of **complex symmetric** $P$ including its diagonal. The next 3,104 contain the rows of $D$. The opposite triangle holds the complex conjugates. Set unused entries to zero. $P$ is reconstructed by *transpose*, without conjugating its entries. The Hermitian symmetry pertains to $S$ alone.

For each item the in-place update, shown after reversing columns, is

$$
F\gets F+uu^H+i\left[\mathcal L(zz^T,yz^T)+e_0e_0^T\right].
$$

The code calls the pinned FFT write for $uu^H$. The [complementary write](field.py) uses direct array indexing. It forms the two ordinary outer products without conjugation, packs their entries into fixed positions and adds the resulting array to the patch. Only the original term uses the FFT. For each lower slot $(a,b)$ holding $t$, the physical additions are $it$ at $(a,-b\bmod129)$ and $i\bar t$ at $(b,-a\bmod129)$. The imaginary count at $(0,0)$ provides a consistency check. All increments use only the current pair. No item is admitted preferentially.

## Why the two parts separate

For feature and value columns $Z,Y$, define $G=ZZ^H$, $C=YZ^H$, $R=YY^H$, $P=ZZ^T$, $D=YZ^T$. After $n$ writes,

$$
F=M+iS,\quad
M=\begin{bmatrix}G&C^H\\C&R\end{bmatrix},\quad
S=\mathcal L(P,D)+ne_0e_0^T.
$$

Both $M$ and $S$ are Hermitian, so $F^H=M-iS$. It follows exactly that

$$
M=(F+F^H)/2,\qquad S=(F-F^H)/(2i).
$$

The original HME moment read returns $M$ divided by gain mass. The revised decoder restores that scale and reads the second projection from the raw patch. An original-only decoder sees the previous statistics, including $R$. The new channel holds actual sample products. No population estimate enters the solve.

## Capacity of the storage layout

There are $129\cdot128/2=8{,}256$ strict-lower complex positions in $S$. The complementary products require $97\cdot98/2+32\cdot97=7{,}857$ of them. There are 399 spare complex positions and 128 unused real diagonal entries after the count marker. A Hermitian 129-square matrix has 16,641 real degrees of freedom. The two projections together exactly parameterize the original 33,282 real scalar slots. The method does not allocate a second persistent patch. The counts refer to independent storage positions, not statistical independence.

The array occupies $129^2\cdot16=266{,}256$ bytes. Adding the 48-byte control gives 266,304 bytes. A 194-real packed symmetric Gram, a 64 by 194 cross matrix and one count occupy $8(194\cdot195/2+64\cdot194+1)=250{,}656$ bytes. The HME state uses 15,648 more bytes (6.24% relative to packed) and preserves the original $R$ block, which the real ridge solve does not require. This is a storage construction, not an extra source of recall capacity over the packed representation.

## Widely linear readout

With the same positive $\rho$ on both sides, the revised rule solves

$$
[A\ B]=[C\ D]\left(
\begin{bmatrix}G&P\\\bar P&\bar G\end{bmatrix}
+\rho n I_{194}\right)^{-1},
\quad
\hat y=Az_q+B\bar z_q .
$$

A linear system is solved without forming an inverse. Unpack the real and imaginary parts and score all 64 signs. For $X=[\Re Z;\Im Z]$, the augmented features equal $TX$ with $T=\left[\begin{smallmatrix}I&iI\\I&-iI\end{smallmatrix}\right]$ and $T^H T=2I$. Moving to real coordinates halves the ridge penalty. The reference uses $\rho n/2$ and direct cosine and sine features. It must agree in exact arithmetic. This is why both arms reuse the expanded reference's previously tuned $\rho=10^{-2.05}$. Rounding can change scores near zero. Every observed sign digest was compared in the experiment.

## Collision regression tests

The old 171-key collision uses 42 quartets of vectors with fixed norm 8 and three common keys. Coordinates 33–36 rotate four angles $(-3,-1,1,3)\pi/4$ by one position per item. Coordinates 37–42 supply the remaining norm using 42 distinct sign patterns. These coordinates are outside the mixed features. In quartet $t$, the features have form $b_t+i^j a$ and the packed labels are $(1+i)i^{-j}\mathbf{1}$ with $j=0,1,2,3$. The other history negates the grouped labels. Three common labels stay fixed.

The quartet's contribution to $C$ cancels, $G$ is unchanged and $R$ is invariant to sign reversal. The change in $D$ has maximum entry magnitude $336\sqrt{2}$. The old moments thus agree in exact arithmetic, even though 168 words differ. The new fields separate the two and recover all 171 clean words in each. A second two-key construction isolates $P$ through a $4i$ change in its diagonal entry at zero-based index 33. See validate.py for the exact arrays and evidence/validation.json for measured errors.

## Compatibility and limits

The prototype subclasses a pinned development adapter and accesses its private patch. It does not change the source files. Format WL1 uses the three existing reserved control bytes, a count marker and a raw little-endian patch. A legacy checkpoint lacks the products. Converting the old field into this state generally requires replaying the writes. The prototype intentionally rejects legacy snapshots. The existing mathematical moment is preserved, while the on-disk format differs. The raw 266,304-byte snapshot has no checksum framing. Use the supplied external SHA-256 manifest for the example.

The result assumes one aligned patch, squared-norm gain, fixed dimensions, no decay and no Hann window. It says nothing about overlapping spatial writes, default HME identity lookup, learned attention or GPT-OSS quality. Arbitrarily many updates at fixed precision have no numerical accuracy guarantee.
