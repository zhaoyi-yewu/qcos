<!-- 由 demo2md.py 从 tutorial_qldpc_codes/demo.py 转换 -->

When noise corrupts our bits, it creates an error vector $\\vec{e}$, where a `1`
at position $i$ means bit $i$ was flipped. The system identifies this
error by computing the syndrome $s = H\\vec{e} \\pmod{2}$, which flags the
parity checks that are violated. We can see this with an error on bit `0`:

Here, checks `0` and `2` fire because bit `0` participates in exactly those two rows of
$H$, visible as edges in the Tanner graph above. Crucially, as each check node only connects
to a handful of data nodes (and vice versa), these codes achieve linear-time decoding complexity.
This efficiency is possible because errors can be decoded using local message-passing algorithms
sharing probabilistic information along the edges of the Tanner graph until all parity constraints
are satisfied. This will come in handy when we learn about decoding, but before that, let's first
return to constructing qLDPC codes.

## Calderbank-Shor-Steane (CSS) construction

The key goal of qLDPC codes is to replicate this sparsity (and unlock linear-time decoding) in
the quantum realm, but this is a non-trivial task. Due to quantum no-go theorems, we cannot
directly read the state to perform standard parity checks. Furthermore, qubits suffer from phase
flips alongside standard bit flips—an error type with no classical analog. Therefore, to detect
errors, we must rely on measuring commuting multi-qubit Pauli operators that can identify both
types of flips.

The most elegant and widely used solution to build a series of such operators is the
Calderbank-Shor-Steane (CSS) code construction [^CSS]. CSS codes belong to the broader class of
stabilizer codes, where the codespace is defined as the `+1` eigenspace of a set of commuting
multi-qubit Pauli operators called *stabilizers*. A CSS code introduces these stabilizers as two
separate sets of parity checks: one containing only Pauli-Z operators to catch bit flips, and
another containing only Pauli-X operators to catch phase flips.

For a CSS code on $n$ qubits with $m_1$ X-checks and $m_2$ Z-checks, each
set is naturally represented as a classical parity-check matrix, $H_X$ and $H_Z$
respectively. Each defines a bipartite Tanner graph where check nodes connect to the qubit
nodes they act on. Since both graphs share the same $n$ qubit nodes, they can be combined
into a single unified hypergraph. This hypergraph is captured by its incidence matrix, where
$H^{ij}_P = 1$ for $P \\in {X, Z}$, if the $i^{th}$ $P$-type
check has support on the $j^{th}$ qubit, and $0$ otherwise. Both incidence
matrices pack naturally into a single $(m_1 + m_2) \\times 2n$ block matrix
$H = [0, H_Z;, H_X, 0]$ in the symplectic form, where each row directly
corresponds to one stabilizer generator. As an example, consider the following
CSS code known as the `Steane code <https://errorcorrectionzoo.org/c/steane>`_
$\[[7,1,3]\]$, constructed from the two $m=3$ Hamming codes:

For these codes, all stabilizers must commute, which is ensured by having each of the
$X - Z$ stabilizer pairs overlap on an even number of qubits. Mathematically, this is
equivalent to the symplectic orthogonality condition $H_X(H_Z)^T = 0 \\pmod{2}$,
which can easily be verified like so:

Finally, we can also confirm that our constructed matrix encodes exactly one logical qubit
by computing the code dimension ($k$), obtained by subtracting the linearly independent
stabilizer constraints from the total number of physical qubits.

## Hypergraph Product Codes

Finding a single sparse matrix for a classical code is straightforward. However,
for a quantum CSS code, we additionally need two sparse matrices that also commute
with each other. While this is still doable, coming up with the matrices that
simultaneously yield a constant encoding rate $k = \\Theta(n)$ and a growing
distance $d = \\Theta(n^\\alpha)$ for some $0 < \\alpha \\leq 1$, where
$n$ is the number of physical qubits, is notoriously difficult. This severely
limits the design space compared to classical codes, which is why it took decades
for researchers to discover families of good qLDPC codes. A foundational step in
this direction was the Hypergraph Product (HGP) construction [^HGP], which takes
two classical LDPC codes, $C_1$ ($[n_1, k_1, d_1]$)
and $C_2$ ($[n_2, k_2, d_2]$), with parity-check matrices $H_1$
($m_1 \\times n_1$) and $H_2$ ($m_2 \\times n_2$), respectively,
and produces a CSS code with the following parity-check matrices:

```
H_X = (H_1 \otimes I_{n_2} | I_{m_1} \otimes H_2^T),\\
H_Z = (I_{n_1} \otimes H_2 | H_1^T \otimes I_{m_2}).
```

Here, the algebraic properties of the tensor product ensure that $H_X$ and $H_Z$
satisfy the symplectic orthogonality condition. Furthermore, the transposed matrix $H_i^T$
defines the transpose code, which has its own parameters $[m_i, k_i^t, d_i^t]$, where
the superscript $t$ simply labels the dimension and distance of this new code.
For example, look at the following HGP code constructed from two $d_1=3$ and $d_2=3$
repetition codes, which is equivalent to a toric code $\[[13, 1, 3]\]$:

With the commutativity condition satisfied, we can look at the structure of these parity-check
matrices directly. For each matrix, each non-zero entry means that data qubit (column)
participates in the stabilizer. For geometrically local codes, non-zero entries would cluster
near the diagonal, but as we see below, the above HGP construction scatters them across the
entire qubit range:

This represents the non-local connectivity, which is the defining characteristic of
qLDPC codes. Next, we determine the code dimension, $k$, that follows directly
from the ranks of the seed matrices:

Finally, we determine the distance $d$ of our HGP code. We can compute
it by finding the classical distances of the constituent codes and their
transposes, and taking the minimum across them.

As shown above, the resulting quantum code $Q\[[n,k,d]\]$, encodes
$k = k_1k_2 + k_1^t k_2^t$ logical qubits into $n = n_1n_2 + m_1m_2$
physical qubits with distance $d=\\min(d_1,d_2,d_1^t,d_2^t)$. This means that
the HGP codes achieve a constant encoding rate $R=\\Theta(1)$, but their distance
grows only as $d=\\mathcal{O}(\\sqrt{n})$, matching the surface code scaling.
Note that the distance computed here is technically a classical distance, calculated
as the minimum of the classical distances of the seed codes and their transposes.
In general quantum code constructions, such a classical distance serves only as an
upper bound for the true quantum distance, which is inherently complex to compute as
it requires finding the minimum weight of an error that goes undetected by the checks
but is not a stabilizer. However, for HGP codes specifically, it has been rigorously
proven that this computed classical distance is exactly equal to the true quantum
distance [^HGP]. This exact equivalence is a special feature of HGP codes; for other
code families, the two can diverge significantly, and numerical estimation is needed
to find the true value.

## Modern qLDPC Codes

To build truly scalable quantum computation devices, we need to at least achieve a linear
distance scaling, i.e., $d=\\Theta(n)$. In recent years, there has been some progress
towards this goal, primarily through a series of breakthroughs, some of which are:

1. **Lifted Product (LP) Codes:** To overcome the $\\mathcal{O}(\\sqrt{n})$ distance barrier

1. **Quantum Tanner (QT) Codes:** Seeking to maximize both storage density and error-correcting
   power, these codes are constructed by placing qubits on the squares of a left-right Cayley
   complex, i.e., a 2D structure built from two Cayley graphs of a finite group with high

   $d = \\Theta(n)$, meeting the quantum Gilbert-Varshamov bound.

1. **Bivariate Bicycle (BB) Codes:** These codes bridge the gap between the abstract algebra of

   $x$ and $y$ generate cyclic shifts along the two axes of an $\\ell \\times m$
   torus. This ensures that physical qubits can be laid out in a quasi-2D architecture with

To see why these modern constructions are so powerful, let us look at a simplified construction
of the QT codes. The function `tanner_code` below takes the base parity-check matrices of
an HGP code and iteratively applies a row-and-column elimination procedure to enforce the
local-code structure of the Tanner graph, which removes the inter-block redundancies in the
HGP parity-checks.

## Decoding qLDPC Codes

As mentioned earlier, Tanner graphs constructed using the parity-check matrix of the code
can be used for decoding errors efficiently using an iterative message-passing algorithm
like [Belief Propagation (BP)](demos/tutorial_bp_catalyst) [^BProp].
This decoding process can be thought of as a collaborative exercise, where the variable nodes
(qubits) and check nodes (parity rules) act like detectives passing *messages* back and forth.
A variable node sends a confidence level message, *"I am 84% sure that I have an error"*. The
check node looks at the notes from all connected qubits, applies the parity rule, and replies
*"Based on the group's evidence, adjust your confidence to 96%"*. Mathematically, these messages
are Log-Likelihood Ratios (LLRs), which are updated iteratively until all parity rules are
satisfied (consensus) or a fixed number of iterations is reached, making the whole process
executable in polynomial time.

For classical codes, BP is near-optimal and runs in $\\mathcal{O}(\\log n)$ iterations.
However, quantum codes suffer from degeneracy, where multiple different error patterns trigger
the exact same syndrome. This leads to ambiguity in the BP decoder, causing it to endlessly
flip-flop without reaching a consensus. When BP fails to converge, we use Ordered Statistics
Decoding (OSD) with order-0 as a fallback [^OSD0]. One can think of OSD-0 as a tie-breaker,
which takes the final, unresolved LLRs from BP and ranks the qubits from most to least confident.
It locks in the most confident qubits as absolute truth, and then uses Gaussian elimination to
mathematically force a valid parity solution for the remaining uncertain qubits. Let us define
a decoder class that implements this, where the BP is implemented using the `tanh` product rule
and the OSD-0 uses :func:`~.pennylane.math.binary_finite_reduced_row_echelon` to perform
`Gaussian elimination <https://en.wikipedia.org/wiki/Gaussian_elimination>`\_.

Let us test our decoder on the HGP code constructed from the repetition codes
with distance $3$. We will intentionally inject a specific weight-$2$
bit-flip error, compute its syndrome, and ask the decoder to find a correction.

As multiple physical error patterns map to the exact same syndrome, the decoder
might find an alternative, equally valid path. When we apply its guessed
correction to our system, we are essentially creating a *residual* error,
$E\_{residual} = (E\_{injected} + E\_{decoded}) \\pmod{2}$. This will be a null
vector, if the guessed correction is exact. Alternatively, it can happen to be
a valid $X$-stabilizer, which means that the combined effect of the noise and
our guessed correction simply applied a stabilizer to the code block. Since stabilizers
inherently leave the logical codespace perfectly untouched, our quantum information is
successfully preserved, even though the decoder guessed a completely different physical
path! We can see this by adding it as a new row to the $H_X$ parity-check matrix
and checking if it increases its $\\mathbb{Z}\_2$ rank, as shown below.

In particular, even though the decoder did not perfectly undo the error,
the logical state of the qubit is perfectly preserved because any residual
that is a stabilizer acts as the identity on the codespace. It is worth noting that
the decoder above assumes a **code-level noise model**, where errors act directly on
data qubits and syndromes are read perfectly. In practice, both stabilizer measurements
and syndrome readout introduce faults, requiring a circuit-level noise model and a
corresponding extension of the decoder to handle imperfect syndrome extraction.

## Logical Gates for qLDPC Codes

Beyond just storing information safely, a practical quantum computer must also perform logic
operations on encoded qubits. This is done using logical operators, which are the specific
combinations of physical single-qubit gates that act on the encoded logical qubits. The most
fundamental of these are the logical Pauli operators. To be valid, a logical operator must
commute with all of the code's stabilizers, ensuring it does not trigger an error syndrome.
However, it must not be a member of the stabilizer group itself; instead, it must act
nontrivially on the encoded logical state rather than as the identity.

For general CSS codes, including qLDPC code families, we can systematically construct a
canonical basis of $k$ logical operator pairs ${(L_X^{(i)}, L_Z^{(i)})}_{i=1}^{k}$
using linear algebra over $\\mathbb{F}_2$. The algorithm requires two sequential passes
of `Gaussian elimination <https://en.wikipedia.org/wiki/Gaussian_elimination>`_, first on
$H_X$, then on the remaining free columns of $H_Z$, to identify the logical
sector. By doing this, we natively guarantee the canonical anticommutation condition
$L_X^{(i)} \\cdot L_Z^{(j)} = \\delta_{ij} \\pmod{2}$, where $\\delta\_{ij}$ is the
Kronecker delta. For example, below we construct logical operators for a simple toric code.

We can now verify the obtained logical operators by checking the following
anticommutation relations:

## Transversal Gates for qLDPC Codes

Transversal gates are logical operations realized by applying gates independently
to corresponding qubits across code blocks, with no interactions within a single
code block. For a single logical qubit, this means independent single-qubit gates
applied in parallel across all physical qubits. Because each physical qubit
is acted on by at most one gate, errors cannot spread within the block, making them
inherently fault-tolerant. For example, a transversal $T^\\dagger$ gate in the
$\[[15, 1, 3]\]$ quantum `Reed-Muller code <https://errorcorrectionzoo.org/c/stab_15_1_3>`\_
corresponds to applying the :class:`~.pennylane.T` gate on all physical qubits, i.e.,
$T^\\dagger_L = T^{\\otimes 15}$.

However, the `Eastin-Knill theorem <https://en.wikipedia.org/wiki/Eastin%E2%80%93Knill_theorem>`\_
restricts the set of logical unitary product operators that can be applied transversally for
any nontrivial local-error-detecting quantum code to be non-universal. For most stabilizer codes,
the transversal gate set is limited to the Clifford group. The non-Clifford gates such as
:class:`~.pennylane.T` must instead be realized indirectly, for example via `magic state injection <https://pennylane.ai/glossary/what-are-magic-states>`\_\_ [^Transversal].

A notable property of certain qLDPC code families is their native support for transversal
non-Clifford gates, such as the :class:`~.pennylane.CCZ` gate. While this property
depends on the specific algebraic structure of the code rather than being a consequence of the
low-density parity check construction alone, it substantially reduces the hardware overhead
needed for universal quantum computing. We can test if any given operation is transversal
for a given code by testing if (i) it preserves its *codespace*, i.e., the subspace
stabilized by all stabilizer generators, and (ii) maps logical operators to valid
logical operators. For example, we can check whether the :class:`~.pennylane.SWAP` gate is
transversal for the previously constructed toric code by first verifying condition (i).

Next, we verify condition (ii), which requires the mapped logical operators
$L_X$ and $L_Z$ to be consistent, i.e., they commute with all stabilizers
but do not collapse into one themselves. A gate that passes only the first condition
preserves the codespace, but it may act trivially or incoherently on the encoded qubit.
Consequently, the second condition serves as the definite test of logical correctness
as we will see below.

In addition to the gate operations being transversal, there's active work being done to develop
efficient frameworks to perform logical Pauli measurements [^LMHM], which is another
critical requirement for the practical utility of these codes.

## Conclusion

The journey to fault-tolerant quantum computing hinges on managing errors without requiring an
astronomical number of physical qubits. By relaxing the strict nearest-neighbor constraints of
topological codes, quantum low-density parity-check (qLDPC) codes offer a profound paradigm
shift: they trade massive qubit overheads for more complex hardware connectivity. While this
adds challenges in superconducting qubit platforms, it is a natural fit for photonic platforms.
In this demo, we explored the fundamentals of these codes, including their construction,
decoding mechanisms, and key properties like their transversal gate sets.

While recent breakthroughs in qLDPC codes, such as lifted product and quantum Tanner codes,
have achieved linear distance scaling, their physical construction remains quite involved in
practice. Furthermore, other promising candidates for
low-overhead quantum memory, like bivariate bicycle codes, still exhibit asymptotic badness,
as their distance scales sub-linearly as the number of physical qubits increases. Beyond these
structural challenges, more work is needed to design transversal gates that allow for complex
logical operations. We also need to improve general-purpose BP-OSD decoders so they can better
exploit the specific structure of the code for real-time error correction.

Fortunately, advancements in dynamically reconfigurable and modular architectures are beginning
to turn these highly connected codes into a physical reality. While many engineering hurdles
remain, particularly in designing universal transversal gate sets and executing efficient logical
measurements, things look promising. Supported by fast, linear-time decoding algorithms and
increasingly flexible hardware, qLDPC codes have evolved past elegant mathematical formalism.
They are rapidly progressing toward practicality, offering a compelling, high-performance
alternative to traditional surface or toric codes.

## References

```
N. P. Breuckmann, J. N. Eberhardt,
"Quantum Low-Density Parity-Check Codes",
`PRX Quantum 2, 040101 <https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.040101>`__, 2021.


T. Rakovszky, V. Khemani,
"The Physics of (good) LDPC Codes I. Gauging and dualities",
`arXiv:2310.16032 <https://arxiv.org/abs/2310.16032>`__, 2023.


J.-P. Tillich, G. Zémor,
"Quantum LDPC Codes With Positive Rate and Minimum Distance Proportional to the $n^\frac{1}{2}$",
`IEEE Transactions on Information Theory 60(1), 119–136 <https://ieeexplore.ieee.org/document/6671468>`__, 2014.


F. G. Jeronimo, T. Mittal, R. O'Donnell, P. Paredes, M. Tulsiani,
"Explicit Abelian Lifts and Quantum LDPC Codes",
`arXiv:2112.01647 <https://arxiv.org/abs/2112.01647>`__, 2021.


A. Leverrier, G. Zémor,
"Quantum Tanner codes",
`arXiv:2202.13641 <https://arxiv.org/abs/2202.13641>`__, 2022.


S. Bravyi, A. W. Cross, J. M. Gambetta, D. Maslov, P. Rall, T. J. Yoder,
"High-threshold and low-overhead fault-tolerant quantum memory",
`Nature <https://www.nature.com/articles/s41586-024-07107-7>`__, 2024.


J. Old, M. Rispler,
"Generalized Belief Propagation Algorithms for Decoding of Surface Codes",
`Quantum 7, 1037 <https://quantum-journal.org/papers/q-2023-06-07-1037/>`__, 2023.


J. Valls, F. Garcia-Herrero, N. Raveendran, B. Vasic,
"Syndrome-Based Min-Sum vs OSD-0 Decoders: FPGA Implementation and Analysis for Quantum LDPC Codes",
`IEEE Access <https://ieeexplore.ieee.org/document/9562513>`__, 2021.


H. Leitch, A. Kay,
"Transversal Gates for Highly Asymmetric qLDPC Codes",
`arXiv:2506.15905 <https://arxiv.org/abs/2506.15905>`__, 2025.


B. Ide, M. G. Gowda, P. J. Nadkarni, G. Dauphinais,
"Fault-tolerant logical measurements via homological measurement",
`Phys. Rev. X 15, 021088 <https://journals.aps.org/prx/abstract/10.1103/PhysRevX.15.021088>`__, 2024.
```
