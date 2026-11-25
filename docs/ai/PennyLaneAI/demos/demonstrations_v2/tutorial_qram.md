<!-- 由 demo2md.py 从 tutorial_qram/demo.py 转换 -->

Intro to quantum random access memory (QRAM)

Many quantum algorithms that promise advantage or speedup (e.g., in `quantum machine learning <https://pennylane.ai/quantum-machine-learning>`__, [search](demos/tutorial_grovers_algorithm),
[linear algebra](demos/tutorial_intro_qsvt), `state preparation <https://pennylane.ai/blog/2025/10/state-preparation/>`__) implicitly assume that classical data can be efficiently and
cheaply loaded onto a quantum computer. For some time, this assumption has been justified by
pointing to Quantum Random Access Memory (QRAM) [^qram]. But in examining this assumption, it turns out that
exactly how you build QRAM directly changes the cost of data loading, in both circuit depth and
qubit count, before hardware or error correction overheads are even considered.

QRAM is an architectural abstraction, where an address register coherently selects a data item and
loads it into a target register. Unlike preparing one fixed input state or compiling a single lookup
table, QRAM asks the architectural question: how can classical memory be queried coherently, in
superposition?

This question is timely; a recent successful small-scale experimental demonstration indicates that
`QRAM is more feasible than previously thought <https://arxiv.org/abs/2506.16682>`\_\_ [^expBBQRAM].

We’ll use three implementations of QRAM in PennyLane to examine resource tradeoffs:

:class:`~.pennylane.SelectOnlyQRAM`, the direct select-style construction that is closest to
sequential [QROM](demos/tutorial_intro_qrom), :class:`~.pennylane.BBQRAM`, a bucket-brigade architecture that routes a bus qubit
through a binary tree, and :class:`~.pennylane.HybridQRAM`, which interpolates between the two by
combining a select prefix with a smaller bucket-brigade tree. Like classical virtual memory, this
enables querying a larger address space than the qubits allocated. For a collection of $N$
bitstrings $b_0, b_1, \\ldots, b\_{N-1}$ of length $m$, each construction implements the
same logical map:

# \\operatorname{QRAM} \\lvert i\\rangle \\lvert 0\\rangle^{\\otimes m}

\\lvert i\\rangle
\\lvert b_i\\rangle.

Our goal in this demo is to understand what tradeoff each one makes between qubit count, circuit
depth, and architectural complexity with executable examples in PennyLane.

The figure below presents a side-by-side conceptual comparison of three different constructions
included in this demo: (a) a direct address-controlled QRAM implementation for
:class:`~.pennylane.SelectOnlyQRAM`, (b) a binary routing tree for :class:`~.pennylane.BBQRAM`, and (c) a select-prefix plus
smaller tree for :class:`~.pennylane.HybridQRAM`.

## Select-only QRAM

We start with the most direct construction. :class:`~.pennylane.SelectOnlyQRAM` applies the
appropriate bit flips to the target register, controlled on the address register. Conceptually, this
is the QRAM analogue of the select-style QROM story: if the address is $i$, we apply the
gates that write $b_i$ into the target wires.

More concretely, for every stored record whose $j$-th data bit is $1$, the circuit
applies an address-controlled $X$ gate to target wire $j$. This address-controlled
operation is a multi-controlled $X$ gate: all address wires jointly control whether the
target bit is flipped. Repeating this over all addresses and target positions implements the full
lookup map.

This is the simplest way to think about data loading, and it is the closest construction to the [QROM demo](demos/tutorial_intro_qrom).
The drawback is that the controls are global: every address bit participates in the selection
logic for every stored record, so the circuit can require many costly multi-controlled operations.

The logical action is exactly what we want, but the implementation is still rather expensive. We can
inspect the decomposition at the gate level by compiling the circuit to a CNOT-based gate set and
then using PennyLane’s resource estimation tools.

## Bucket-brigade QRAM (BBQRAM)

The bucket-brigade idea reorganizes the problem. Instead of using one large global selection gadget,
it stores routing information in a binary tree [^selectqram]. At a high level, the query has three
stages:

1. **Address loading.** The address qubits are routed into the binary tree, where they set the

1. **Data retrieval.** A bus qubit is routed through the tree using the stored direction
   information. At the bottom of the tree, the circuit applies gates determined by the classical

1. **Address unloading.** The address-loading operation is reversed so that the routing tree is

In PennyLane, :class:`~.pennylane.BBQRAM` uses one bus wire plus three wires per internal node of
the routing tree:

- one direction wire,
- one left-port wire, and
- one right-port wire.

If the address register has $n$ wires, then the work register must contain

additional wires. For our 2-qubit address register, that means ten work wires.

Here, we present a bucket-brigade tree diagram for a 3-bit address, with one address entry
highlighted. The address qubits are routed into the QRAM tree and temporarily stored for data
retrieval in the subsequent step.

The tradeoff is now clear. :class:`~.pennylane.BBQRAM` replaces large multi-controlled target
updates with local routing operations, but it needs a substantial auxiliary memory architecture to
do so. This is precisely the kind of width-depth tradeoff that motivates QRAM design: depending on
the hardware model, extra qubits may be preferable to deeper control logic.

## Hybrid QRAM

:class:`~.pennylane.HybridQRAM` combines the previous two ideas. We split the address into a
select prefix of size $k$ and a bucket-brigade suffix of size $n-k$. The prefix
chooses one block of the classical data, and a smaller bucket-brigade tree is reused inside that
block. The PennyLane template follows the circuit-level select/bucket-brigade hybridization idea in
[^hybridqram], while hybrid QRAM also appears in hardware-oriented architectures such as
[^hardwareefficient].

This gives us a tunable family of constructions:

- small $k$ means more bucket-brigade behavior and a larger routing tree,
- large $k$ means more select-style behavior and less routing overhead.

Notably, both :class:`~.pennylane.SelectOnlyQRAM` and :class:`~.pennylane.BBQRAM` are two extreme cases of hybrid QRAM,
with $k=n$ and $k=0$, respectively.

For our 2-qubit address register, the only nontrivial choice is $k=1$: one address bit acts
as the select prefix, while the remaining bit routes through a depth-1 bucket-brigade tree.

The following figure illustrates the hybrid decomposition using a minimal $k=1, n=2$
example. The high-order address bit acts as a block selector, partitioning the memory into two
blocks, while the remaining address bits are routed through a shared bucket-brigade subtree.
Operationally, this construction can be viewed as reusing a smaller $n=2$ bucket-brigade
QRAM query twice, once for each block, with the $k=1$ selector determining which block
output is activated. This example makes explicit how the hybrid design trades replicated block-level
structure for a reusable intra-block QRAM query path.

Because :class:`~.pennylane.HybridQRAM` exposes the parameter $k$, it gives us a continuum
between the other two constructions. In larger examples, this can be a practical design knob: we can
spend more auxiliary qubits to shrink the effective routing problem, or keep the work register
smaller and accept a deeper bucket-brigade component.

The tunable parameter $k$ is more meaningful once the address register is larger. To keep
the demo lightweight, the next cell does not compile a larger circuit. It only uses the work-wire
formula

to show how the bucket-brigade part shrinks as more address bits are handled by the select prefix.
Full gate-level compilation is still useful, but for larger examples it can dominate the runtime of
a tutorial notebook.

## Comparing the three constructions

At the logical level, all three templates implement the same map. What changes is the mechanism used
to realize it, and therefore the asymptotic scaling. Let $N=2^n$ be the number of stored
records, where $n$ is the number of address wires, and let $m$ be the bitstring
length.

+------------------------+------------------------+------------------------+------------------------+
| Construction | Width scaling | Depth / gate-cost | Main tradeoff |
| | | intuition | |
+========================+========================+========================+========================+
| `SelectOnlyQRAM` | $O(n+m)$ | $O(2^n m)$ | Minimal width; |
| | | multi-controlled | exponential select |
| | | writes | cost |
+------------------------+------------------------+------------------------+------------------------+
| `BBQRAM` | $O(2^n+n+m)$ | Active routing path | Large width; local |
| | | length $O(n)$, | routing architecture |
| | | plus address | |
| | | load/unload overhead | |
+------------------------+------------------------+------------------------+------------------------+
| `HybridQRAM` | $O(2^{n-k}+n+m)$ | Select over | Tunable interpolation |
| | | $2^k$ blocks and | controlled by |
| | | route through a tree | $k$ |
| | | of depth $n-k$ | |
+------------------------+------------------------+------------------------+------------------------+

Here, “depth / gate-cost intuition” is meant asymptotically: exact compiled depths depend on the
target gate set, decomposition choices, and how much parallelism the hardware model allows. For our
toy example, we can still place the compiled resource counts side by side. These numbers should be
read as a small-instance comparison rather than an asymptotic benchmark: with only four records,
constant overheads can dominate, especially for the bucket-brigade and hybrid constructions.

Even in this small example, the qualitative pattern is already visible.
:class:`~.pennylane.SelectOnlyQRAM` keeps the qubit count low but leans on address-wide control
logic. :class:`~.pennylane.BBQRAM` introduces a dedicated memory architecture that can replace
some of that global control with local routing. :class:`~.pennylane.HybridQRAM` then turns this
into a tunable tradeoff through the parameter $k$. For very small tables, this extra
structure can look expensive; the purpose of the hybrid construction is to expose a design knob that
becomes more useful as the address space grows.

Select-only looks cheaper at $n=2$ because it is tailored to the specific data and omits
zero-valued writes, while the routing overhead of BBQRAM and HybridQRAM is already present before
their larger-scale parallelism becomes useful. After decomposing multi-controlled $X$ gates
through Toffoli gates to Clifford+T, the worst-case depths of Select-only, BBQRAM, and HybridQRAM
scale as $O(mn2^n)$, $O(nm+n)$, and
$O(2^k[m(n-k)+(n-k)+k])$, respectively. A small all-one, $m=3$ CNOT-based check already
shows the crossover:

+------------------------+--------------+--------------+
| Construction | $n=2$ | $n=3$ |
+========================+==============+==============+
| `SelectOnlyQRAM` | 134 | 1,071 |
+------------------------+--------------+--------------+
| `BBQRAM` | 456 | 730 |
+------------------------+--------------+--------------+

## Conclusion

QRAM is not a single circuit pattern, but a family of architectures for loading classical data into
quantum registers. :class:`~.pennylane.SelectOnlyQRAM`, :class:`~.pennylane.BBQRAM`, and :class:`~.pennylane.HybridQRAM` all implement the same
abstract operation,

\\lvert i\\rangle \\lvert 0\\rangle
\\mapsto
\\lvert i\\rangle \\lvert b_i\\rangle,

but they do so with different architectural tradeoffs. The direct select-style construction keeps
the width small, but pays for it with exponentially many address-wide controlled operations.
Bucket-brigade QRAM moves in the opposite direction: it spends $O(2^n)$ auxiliary wires on a
routing tree so that a query follows a local path through memory. Hybrid QRAM sits between these
extremes, using $k$ select-prefix bits to shrink the routing tree while increasing the
select-style part of the computation.

The main takeaway is that the logical data-loading task does not determine a unique circuit
architecture. Instead, QRAM design is a choice between different kinds of resource tradeoff: narrow
circuits with global controls, wide circuits with local routing, or hybrid circuits that interpolate
between the two. This is precisely why QRAM is an interesting topic for quantum software: once the
logical task is fixed, the implementation details become a question of architecture and resources
rather than correctness alone.

## References
