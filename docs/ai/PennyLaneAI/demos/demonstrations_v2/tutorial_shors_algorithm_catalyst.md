<!-- 由 demo2md.py 从 tutorial_shors_algorithm_catalyst/demo.py 转换 -->

If you saw this code out of context, would it even occur to you that it's for
a quantum algorithm? There are no quantum circuits in sight, and the only "q"
is a variable name!

As quantum hardware continues to scale up, the way we reason about quantum
programming is evolving in tandem. Writing circuits gate-by-gate for
algorithms with hundreds or thousands of qubits is unsustainable. More
fundamentally, we should consider whether programmers really need deep
knowledge of quantum computing at all, if the software library can generate
and compile appropriate quantum code (though, they should probably have at
least some awareness, since the output of `guess_order` is probabilistic!).
This raises the important questions of what gets compiled, and where, when,
and how compilation happens.

In PennyLane, classical and quantum code can be compiled *together*, as a
single workflow, using the `Catalyst <https://docs.pennylane.ai/projects/catalyst/en/latest/index.html>`\_
library. This demo leverages their integration to implement Shor's factoring
algorithm using just-in-time compilation from beginning to end, i.e., classical
control structure and all. Even better, compilation happens only once per
distinct *bit-width* of the factored integers, which can lead to huge savings
in compilation time for realistic problem sizes.

## Compilation

Classical compilation
^^^^^^^^^^^^^^^^^^^^^

Compilation is the process of translating operations expressed in a high-level
language to a low-level language. In compiled languages like C and C++, compilation
happens offline prior to code execution. A compiler takes a program as input
and sends it through a sequence of *passes* that perform tasks such as syntax
analysis, code generation, and optimization. The compiler outputs a new
program in assembly code, which gets passed to an assembler. The assembler
translates this code into a machine-executable program that we can feed inputs
to, then run [^PurpleDragonBook].

Compilation is not the only way to execute a program. Python, for example, is
an *interpreted* language. Both a source program and inputs are fed to the
interpreter, which processes them line by line and directly yields the program
output [^PurpleDragonBook].

Compilation and interpretation each have strengths and weaknesses. Compilation
generally leads to faster execution, because optimizations can consider
the overall structure of a program. However, the executable code is not
human-readable and thus harder to debug. Interpretation is slower, but
debugging is often easier because execution can be paused to inspect
the program state or view diagnostic information [^PurpleDragonBook].

In between these extremes lies *just-in-time compilation*. Just-in-time (JIT)
compilation happens *during* execution. If a programmer specifies a function
should be JIT compiled, the first time the interpreter sees it, it will spend
a little more time to construct and cache a compiled version of that
function. The next time that function is executed, the compiled version can be
reused, provided the structure of the inputs hasn't changed [^JAXJIT].

![](../_static/demonstration_assets/shor_catalyst/compilation_comparison.png)

The spectrum of compilation techniques, from ahead-of-time to interpretation.

Quantum compilation
^^^^^^^^^^^^^^^^^^^
Quantum compilation, like its classical counterpart, lowers an algorithm from
high-level instructions to low-level instructions. The bulk of
this process involves converting a circuit expressed as generic, abstract gates
to a sequence of gates that satisfy the constraints of a particular
hardware device. Quantum compilation also involves multiple passes through
one or more intermediate representations, and both
machine-independent and dependent optimizations, as depicted below.

![](../_static/demonstration_assets/shor_catalyst/compilation-stack.svg)

High-level overview of the quantum compilation stack. Each step contains

Developing automated compilation tools is an active area of quantum software
research. Even if a library contains built-in implementations of quantum
circuits (e.g., the Fourier transform, or a multi-controlled operation),
without a proper compiler a user would be left to optimize and map them to
hardware by hand. This is a laborious (and error-prone!) process, and
furthermore, is unlikely to be optimal.

Suppose we want to compile and optimize quantum circuits for Shor's algorithm
to factor an integer $N$. Recalling the pseudocode above, let's break
the algorithm down into a few distinct steps to identify where quantum
compilation happens (for a full description of Shor's algorithm, the
interested reader is referred to the `PennyLane Codebook <https://pennylane.ai/codebook/10-shors-algorithm/>`\_).

- Randomly select an integer, $a$, between 2 and
  $N-1$ (double check we didn't get lucky and $a$ has a common factor with $N$)
- Using $N$ and $a$, generate a circuit for *order finding* on a quantum computer. Execute it, and use the measurement results to obtain a candidate non-trivial square root
- If the square root is non-trivial, test for valid factors. Otherwise, take more measurement shots, or try a different $a$.

The key thing to note is that for every $N$ and $a$, a different
quantum circuit must be generated, compiled and optimized. Even with a good
compiler, this will lead to a huge computational overhead! Recall also that in
a cryptographic context, $N$ relates to a public key that is unique for
every entity. Moreover, for sizes of cryptographic relevance, $N$ will
be a 2048-bit integer (or larger)! It would be ideal if we could reuse and
share some of this work across different $a$ and $N$. To that end,
JIT compilation is a worthwhile option to explore.

Quantum just-in-time compilation
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

In standard PennyLane, quantum circuit execution can be JIT compiled with
JAX. To learn more, check out the JAX documentation [^JAXJIT] and the
[PennyLane demo](demos/tutorial_jax_transformations) on the
subject. But this only compiles a single circuit. What about all the other
code around it? What if you also wanted to optimize that quantum circuit,
based on contextual information?

This is where Catalyst comes in. Catalyst enables quantum JIT (QJIT)
compilation of the *entire* algorithm from beginning to end. On the surface, it
looks to be as simple as the following:

In practice, it is not so simple, and requires some special-purpose functions
and data manipulation. But ultimately, we will show how to QJIT the most
important parts such that the signature can be as minimal as this:

Furthermore, along the way we'll leverage the structure of $a$ to
construct more optimal quantum circuits in the QJITted function.

## QJIT compiling Shor's algorithm

Quantum subroutines
^^^^^^^^^^^^^^^^^^^

The implementation of the classical portion of Shor's algorithm is
near-identical to the pseudocode at the beginning, and can be JIT compiled
essentially as-is. The quantum aspects are where challenges arise.

This section outlines the quantum circuits used in the order-finding
subroutine. The presented implementation is based on that of Beauregard
[^Beauregard2003]. For an integer $N$ with an $n = \\lceil \\log_2
N \\rceil$-bit representation, we require $2n + 3$ qubits, where $n

- 1$ are for computation and $n + 2$ are auxiliary.

Order finding is an application of *quantum phase estimation*
([QPE](demos/tutorial_qpe)) for the operator

```
U_a \vert x \rangle = \vert ax \pmod N \rangle,
```

where $\\vert x \\rangle$ is the binary representation of integer
$x$, and $a$ is the randomly-generated integer discussed
above. The full QPE circuit for producing a $t$-bit estimate of a
phase, $\\theta$, is presented below.

![](../_static/demonstration_assets/shor_catalyst/qpe_full.svg)

Initial circuit for order finding with quantum phase estimation (QPE).

This high-level view hides the circuit's complexity; the implementation
details of $U_a$ are not shown, and auxiliary qubits are omitted. In
what follows, we'll leverage shortcuts afforded by Catalyst and the hybrid
nature of computation. Specifically, with mid-circuit measurement and reset, we
can reduce the number of estimation wires to $t=1$. Most arithmetic will
be performed in the Fourier basis. Finally, with Catalyst, we can vary circuit
structure based on $a$ to save resources, *even though its value isn't
known until runtime*.

First, we'll use our classical knowledge of $a$ to simplify the
implementation of the controlled $U_a^{2^k}$. Naively, it looks like we
must apply the controlled $U_a$ operations $2^k$ times. However,
note

```
U_a^{2^k}\vert x \rangle = \vert (a \cdot a \cdots a) x \pmod N \rangle = \vert a^{2^k}x \pmod N \rangle = U_{a^{2^k}} \vert x \rangle.
```

Since $a$ is known, we can classically evaluate $a^{2^k} \\pmod
N$ and implement controlled-$U\_{a^{2^k}}$ instead.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power.svg)

Leveraging knowledge of $a$ allows us to precompute powers for the

However, there is a tradeoff. The implementation of $U\_{a^{2^k}}$ will
be different for each power of $a$, so we
must compile and optimize more than one circuit. On the other hand, we now run
only $t$ controlled operations instead of $1 + 2 + 4 + \\cdots +
2^{t-1} = 2^t - 1$. The additional compilation time is likely to be outweighed
by the reduced number of function calls, especially if we can JIT compile the
circuit construction.

Next, let's zoom in on an arbitrary controlled $U_a$.

![](../_static/demonstration_assets/shor_catalyst/c-ua.svg)

Implementing a controlled $U_a$ with modular arithmetic
[^Beauregard2003].

The control qubit, $\\vert c\\rangle$, is an estimation qubit. The
register $\\vert x \\rangle$ and the auxiliary register contain $n$
and $n + 1$ qubits respectively, for reasons described below.

$M_a$ multiplies the contents of one register by $a$ and adds it to
another register, in place and modulo $N$,

```
M_a \vert x \rangle \vert b \rangle \vert 0 \rangle =  \vert x \rangle \vert (b + ax) \pmod N \rangle \vert 0 \rangle.
```

Ignoring the control qubit, we can validate that this circuit implements
$U_a$:

```
\begin{eqnarray}
  M_a \vert x \rangle \vert 0 \rangle^{\otimes n + 1} \vert 0 \rangle &=&  \vert x \rangle \vert ax \rangle \vert 0 \rangle \\
 SWAP (\vert x \rangle \vert ax \rangle ) \vert 0 \rangle &=&  \vert ax \rangle \vert x \rangle \vert 0 \rangle \\
M_{a^{-1}}^\dagger \vert ax \rangle \vert x \rangle  \vert 0 \rangle &=& \vert ax\rangle \vert x - a^{-1}(ax) \rangle \vert 0 \rangle \\
 &=& \vert ax \rangle \vert 0 \rangle^{\otimes n + 1} \vert 0 \rangle,
\end{eqnarray}
```

where we've omitted the "mod $N$" for readability, and used the fact
that the adjoint of addition is subtraction.

A high-level implementation of a controlled $M_a$ is shown below.

![](../_static/demonstration_assets/shor_catalyst/doubly-controlled-adder-with-control.svg)

Circuit for controlled multiplication of $ax$. The circuit element labeled $\\Phi\_+$

[^Beauregard2003].

First, note that the controls on the quantum Fourier transforms (QFTs) are not
needed. If we remove them and $\\vert c \\rangle = \\vert 1 \\rangle$, the
circuit works as expected. If $\\vert c \\rangle = \\vert 0 \\rangle$, they
run, but cancel each other out since none of the operations in between will
execute (this optimization is broadly applicable to controlled operations, and
quite useful!).

![](../_static/demonstration_assets/shor_catalyst/doubly-controlled-adder-with-control-not-on-qft.svg)

The controls on the QFT can be removed without altering the effect of the circuit
[^Beauregard2003].

At first glance, it's not clear how this produces $a x$. The qubits in
register $\\vert x \\rangle$ control operations that depend on $a$
multiplied by various powers of 2. There is a QFT before and after, whose
purpose is unclear, and we have yet to define the gate labelled $\\Phi\_+$.

The operation, $\\Phi\_+$, performs addition modulo $N$ in the
*Fourier basis* [^Draper2000]. This is another trick that leverages
prior knowledge of $a$. Rather than performing addition on bits in
computational basis states, we apply a QFT, adjust the phases based on the
bits of the number being added, and then an inverse QFT to obtain the result
in the computational basis.

To understand how Fourier addition works, let's begin with the simpler case of
non-modular addition. The regular addition circuit, denoted by $\\Phi$,
is shown below.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder.svg)

Circuit for addition in the Fourier basis [^Draper2000]. Calligraphic

Fourier addition of two $n$-bit numbers uses $n+1$ qubits, as it
accounts for the possibility of *overflow* during addition (this constitutes one
of our auxiliary qubits). The $\\mathbf{R}\_k$ are rotations that depend
on the binary representation of $a$,

```
\mathbf{R}_k = \begin{pmatrix} 1 & 0 \\ 0 & e^{2\pi i\sum_{\ell=0}^{k} \frac{a_\ell}{2^{\ell+1}}} \end{pmatrix}.
```

A detailed derivation of this circuit is included in the
:ref:`Appendix <appendix_fourier_adder>`.

Next, we must augment Fourier addition to work modulo $N$ (i.e.,
$\\Phi\_+$). This can be done by adding an auxiliary qubit and a sequence
of operations to compensate for any overflow that occurs during addition. A
full explanation of Fourier addition modulo $N$ is also provided in the
:ref:`Appendix <appendix_fourier_adder_modulo_n>`.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_modulo_n.svg)

Circuit for doubly-controlled Fourier addition modulo $N$
[^Beauregard2003]. Calligraphic letters indicate basis states converted to

This completes our implementation of the controlled $U\_{a^{2^k}}$. The
full circuit, shown below, uses $t + 2n + 2$ qubits.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_combined_multi_est_wires.svg)

Initial circuit for order finding with QPE, and decompositions of its

Taking advantage of classical information

```

Above, we incorporated information about $a$ in the controlled
$U_a$ and the Fourier adder. In what follows, we identify a few other
places where classical information can be leveraged.

First, consider the controlled $U_{a^{2^0}} = U_a$ at the beginning of
the algorithm. The only basis state this operation applies to is $\vert
1 \rangle$, which gets mapped to $\vert a \rangle$. This is effectively
just controlled addition of $a - 1$ to $1$. Since $a$
is selected from between $2$ and $N-2$ inclusive, the addition is
guaranteed to never overflow. This means we can simply do a controlled Fourier
addition, and save a significant number of resources!

We can also make some optimizations to the end of the algorithm by keeping
track of the powers of $a$. If, at iteration $k,$ we have
$a^{2^k} = 1$, no further multiplication is necessary because we would
be multiplying by $1.$ In fact, we can terminate the algorithm early because
we've found the order of $a$ is simply $2^k$.

There are also less-trivial optimizations we can make. Consider the
sequence of doubly-controlled adders in the controlled $M_a$. Below, we
show the initial instance where the auxiliary register is in state
$\vert 0 \rangle$.

![](../_static/demonstration_assets/shor_catalyst/doubly-controlled-adder-simplified.svg)

The doubly-controlled adders are each controlled on an estimation qubit and a
qubit in the target register. Consider the state of the system after the
initial controlled-$U_a$ (or, rather, controlled addition of
$a-1$),


    \begin{equation*}
    \vert + \rangle ^{\otimes (t - 1)} \frac{1}{\sqrt{2}} \left( \vert 0 \rangle \vert 1 \rangle + \vert 1 \rangle \vert a \rangle \right).
    \end{equation*}

The next controlled operation is controlled $U_{a^2}$. Since the only
two basis states present are $\vert 1 \rangle$ and $\vert a
\rangle$, the only doubly-controlled $\Phi_+$ that trigger are the first
one (with the second control on the bottom-most qubit) and those controlled
on qubits that are $1$ in the binary representation of $a$. Thus,
we only need doubly-controlled operations on qubits where the logical OR of
the bit representations of $1$ and $a$ are $1!$ We present here an example
for $a = 5$.

![](../_static/demonstration_assets/shor_catalyst/doubly-controlled-adder-simplified-states.svg)

   Leveraging knowledge of $a$ to eliminate unnecessary doubly-controlled additions.

Depending on $a$, this could be major savings, especially at the
beginning of the algorithm where very few basis states are involved. The same
trick can be used after the controlled SWAPs, as demonstrated below.

![](../_static/demonstration_assets/shor_catalyst/c-ua-basis-states-optimization.svg)

   Doubly-controlled operations can be removed from controlled multiplications


Eventually we expect diminishing returns because each controlled
$U_{a^{2^k}}$ contributes more terms to the superposition. Before the
$k-$ th iteration, the control register contains a superposition of
$\{ \vert a^j \rangle \}, j = 0, \ldots, 2^{k - 1}$ (inclusive), and after the
controlled SWAPs, the relevant superposition is $\{ \vert a^j \rangle \}, j =
2^{k-1}+1, \ldots, 2^{k} - 1$.

The "single-qubit" QPE
~~~~~~~~~~~~~~~~~~~~~~

The optimizations in the previous section focus on reducing the number of
operations (circuit depth). The number of qubits (circuit width) can be reduced
using a well-known trick for the QFT. Let's return to the QPE circuit and
expand the final inverse QFT.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft.svg)

Consider the bottom estimation wire. After the final Hadamard, this qubit only
applies controlled operations. Rather than preserving its state, we can make a
measurement and apply rotations classically controlled on the outcome
(essentially, the reverse of the deferred measurement process). The same can
be done for the next estimation wire; rotations applied to the remaining
estimation wires then depend on the previous two measurement outcomes. We can
repeat this process for all remaining estimation wires. Moreover, we can
simply reuse the *same* qubit for *all* estimation wires, provided we keep
track of the measurement outcomes classically, and apply an appropriate
$RZ$ rotation,


    \mathbf{M}_{k} = \begin{pmatrix} 1 & 0 \\ 0 & e^{-2\pi i\sum_{\ell=0}^{k}  \frac{\theta_{\ell}}{2^{k + 2 - \ell}}} \end{pmatrix}.

This allows us to reformulate the QPE algorithm as:

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-7.svg)

A step-by-step example is included in the :ref:`Appendix <appendix_single_qubit_qpe>`.

The final Shor circuit
~~~~~~~~~~~~~~~~~~~~~~
Replacing the controlled-$U_a$ with the subroutines derived above, we
see Shor's algorithm requires $2n + 3$ qubits in total, as summarized in
the graphic below.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_combined.svg)

From this, we see some additional optimizations are possible. In particular,
the QFT and inverse QFT are applied before and after each $M_a$ block,
so we can remove the ones that occur between the different controlled
$U_a$ (the only ones remaining are the very first and last, and
those before and after the controlled SWAPs).

We also require a few helper functions for phase estimation.

Below, we have the implementations of the arithmetic circuits derived in the
previous section.

Finally, let's put it all together in the core portion of Shor's algorithm,
under the ``@qp.qjit`` decorator.

Let's ensure the algorithm can successfully factor a small case, $N =
15$. We will randomly generate $a$ within the function, and do 100 shots
of the phase estimation procedure to get an idea of the success probability.

Performance and validation
^^^^^^^^^^^^^^^^^^^^^^^^^^

Next, let's verify QJIT compilation is happening properly. We will run the
algorithm for different $N$ with the same bit width, and different values of
$a$. We expect the first execution, for the very first $N$ and $a$, to
take longer than the rest.

This plot demonstrates exactly what we suspect: changing $N$ and
$a$ does not lead to recompilation of the program! This will be
particularly valuable for large $N$, where traditional circuit
processing times can grow very large.

To show this more explicitly, let's fix $a = 2$, and generate Shor
circuits for many different $N$ using both the QJIT version, and the
plain PennyLane version below. Note the standard PennyLane version makes use
of many of the same subroutines and optimizations, but due to limitations on
how PennyLane handles mid-circuit measurements, we must use ``qp.cond`` and
explicit ``qp.PhaseShift`` gates.

Let's do the same experiment as before, with three different choices of
$a$ for each $N$.

Without QJIT, different values of $a$ for the same $N$ can have
wildly different execution times! This is largely due to the
$a$-specific optimizations. When we use QJIT, we get the benefits of
that optimization *and* comparable performance across any choice of $a$.

Finally, let's compare different values of N with same choice of $a$.

Here we observe that without QJIT, the runtime for different $N$,
even with the same bit width, may differ greatly. QJIT enables more consistent
performance, and greatly benefits from reuse of the cached program.
Preliminary experiments show this to be true even for larger problem sizes!

## Conclusions

The ability to leverage a tool like Catalyst means we can quickly generate,
compile, and optimize very large circuits, even within the context of a larger
workflow. As a bonus, using JIT compilation means that after the first
execution, these optimizations come at no extra cost, even though they depend
on runtime values!

There is still much work to be done, however. For one, the generated
circuits are not optimized at the individual gate level, so the resource
counts will be large and impractical. One also observes that, even though
"higher-level" optimizations become possible, there is still a significant
amount of manual labour involved in implementing them. Compilation tools that
can automatically determine how subroutines can be simplified based on
classical information or on the input quantum superposition would be valuable
to develop, as they would enable co-optimization of the classical and quantum
parts of workflows.

*Acknowledgements*: The author thanks the Catalyst team for their support and
for developing the features needed to carry out this project. Thanks
especially to David Ittah for developing JIT-compatible implementations of
utility functions needed for modular exponentiation and phase estimation.


## References


    Peter W. Shor (1997) *Polynomial-Time Algorithms for Prime Factorization

    Vol. 26, Iss. 5.


    Alfred V Aho, Monica S Lam, Ravi Sethi, Jeffrey D Ullman (2007)
    *Compilers: Principles, Techniques, And Tools*. Pearson Education, Inc.


   The JAX Authors (2024) *Just-in-time compilation.* `JAX Documentation
   <https://docs.jax.dev/en/latest/jit-compilation.html>`_.


    Stephane Beauregard (2003) *Circuit for Shor's algorithm using 2n+3 qubits.*
    Quantum Information and Computation, Vol. 3, No. 2 (2003) pp. 175-185.


    Thomas G. Draper (2000) *Addition on a Quantum Computer.* arXiv preprint,
    arXiv:quant-ph/0008033.


## Appendix: fun with Fourier transforms

This appendix provides a detailed derivation of the circuits for addition and
subtraction in the Fourier basis (both the generic and the modulo $N$
case), as well as the full explanation of the one-qubit QPE trick.


Standard Fourier addition
^^^^^^^^^^^^^^^^^^^^^^^^^

We recall the circuit from the main text.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder.svg)

   Circuit for addition in the Fourier basis [^Draper2000].

In the third circuit, we've absorbed the Fourier transforms into the basis
states, and denoted this by calligraphic letters. The $\mathbf{R}_k$ are
phase shifts based on $a$, and will be described below.

To understand how Fourier addition works, we begin by revisiting the QFT.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_explanation-1.svg)

   Circuit for the quantum Fourier transform. Note the big-endian qubit ordering with


In this circuit we define the phase gate


    R_k = \begin{pmatrix} 1 & 0 \\ 0 & e^{\frac{2\pi i}{2^k}} \end{pmatrix}.

The qubits are ordered using big endian notation. For an $n$-bit integer
$b$, $\vert b\rangle = \vert b_{n-1} \cdots b_0\rangle$ and
$b = \sum_{k=0}^{n-1} 2^k b_k$.

Suppose we wish to add $a$ to $b$. We can add a new register
prepared in $\vert a \rangle$, and use its qubits to control the
addition of phases to qubits in $\vert b \rangle$ (after a QFT is
applied) in a very particular way:

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_explanation-2.svg)

   Fourier addition of $a$ to $b$. The bit values of $a$


Each qubit in $\vert b \rangle$ picks up a phase that depends on the
bits in $a$. In particular, the $k$'th bit of $b$
accumulates information about all the bits in $a$ with an equal or lower
index, $a_0, \ldots, a_{k}$. This adds $a_k$ to $b_k$, and
the cumulative effect adds $a$ to $b$, up to an inverse QFT.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_explanation-3.svg)

However, we must be careful. Fourier basis addition is *not* automatically
modulo $N$. If the sum $b + a$ requires $n+ 1$ bits, it will
overflow. To handle that, one extra qubit is added to the $\vert
b\rangle$ register (initialized to $\vert 0 \rangle$). This is the
source of one of the auxiliary qubits mentioned earlier.

In our case, a second register of qubits is not required. Since we know
$a$ in advance, we can precompute the amount of phase to apply: qubit
$\vert b_k \rangle$ must be rotated by $\sum_{\ell=0}^{k}
\frac{a_\ell}{2^{\ell+1}}$. We'll express this as a new gate,


    \mathbf{R}_k = \begin{pmatrix} 1 & 0 \\ 0 & e^{2\pi i\sum_{\ell=0}^{k} \frac{a_\ell}{2^{\ell+1}}} \end{pmatrix}.

The final circuit for the Fourier adder is

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_explanation-4.svg)

As one may expect, $\Phi^\dagger$ performs subtraction. However, we must
also consider the possibility of underflow.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_adjoint.svg)

Doubly-controlled Fourier addition modulo $N$
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Let's analyze below circuit, keeping in mind $a < N$ and $b < N$,
and the main register has $n + 1$ bits.

![](../_static/demonstration_assets/shor_catalyst/fourier_adder_modulo_n.svg)

   Circuit for doubly-controlled Fourier addition modulo $N$
   [^Beauregard2003]. Calligraphic letters indicate states already


Suppose both control qubits are $\vert 1 \rangle$. We add $a$ to
$b$, then subtract $N$. If $a + b \geq N$, we get overflow
on the top qubit (which was included to account for precisely this), but
subtraction gives us the correct result modulo $N$. After shifting back
to the computational basis with the $QFT^\dagger$, the topmost qubit is
in $\vert 0 \rangle$ so the CNOT does not trigger. Next, we subtract
$a$ from the register, in state $\vert a + b - N \pmod N \rangle$,
to obtain $\vert b - N \rangle$. Since $b < N$, there is
underflow. The top qubit, now in state $\vert 1 \rangle$, does not
trigger the controlled-on-zero CNOT, and the auxiliary qubit is untouched.

If instead $a + b < N$, we subtracted $N$ for no reason, leading
to underflow. The topmost qubit is $\vert 1 \rangle$, the CNOT will
trigger, and $N$ gets added back. The register then contains
$\vert b + a \rangle$. Subtracting $a$ puts the register in state
$\vert b \rangle$, which by design will not overflow; the
controlled-on-zero CNOT triggers, and the auxiliary qubit is returned to
$\vert 0 \rangle$.

If the control qubits are not both $\vert 1 \rangle$, $N$ is
subtracted and the CNOT triggers (since $b < N$), but $N$ is
always added back. By similar reasoning, the controlled-on-zero CNOT always
triggers and correctly uncomputes the auxiliary qubit.

Recall that $\Phi_+$ is used in $M_a$ to add $2^{k}a$ to
$b$ (controlled on $x_{k}$) in the Fourier basis.  In total, we
obtain (modulo $N$)


    \begin{equation*}
    b + x_{0} \cdot 2^0 a + x_{1} \cdot 2^1 a + \cdots x_{n-1} \cdot 2^{n-1} a  = b + a \sum_{k=0}^{n-1} x_{k} 2^k =  b + a x.
    \end{equation*}


QPE with one estimation wire
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Here we show how the inverse QFT in QPE can be implemented using a single
estimation wire when mid-circuit measurement and feedforward are available.
Our starting point is the full algorithm below.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft.svg)

Look carefully at the qubit in $\vert \theta_0\rangle$. After the final
Hadamard, it is used only for controlled gates. Thus, we can just measure it
and apply subsequent operations controlled on the classical outcome,
$\theta_0$.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-2.svg)

However, we can do better if we can directly modify the circuit based on the
measurement outcomes. Instead of applying controlled $R^\dagger_2$, we
can apply $R^\dagger$ where the rotation angle is 0 if $\theta_0 =
0$, and $-2\pi i/2^2$ if $\theta_0 = 1$, i.e., $R^\dagger_{2
\theta_0}$.  The same can be done for all other gates controlled on
$\theta_0$.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-3.svg)

We'll leverage this trick again with the second-last estimation
qubit. Moreover, we can make a further improvement by noting that once the
last qubit is measured, we can reset and repurpose it to play the role of the
second-last qubit.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-4.svg)

Next, we adjust rotation angles based on measurement values, removing
the need for classical controls.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-5.svg)

We can do this for all remaining estimation qubits, adding more rotations
depending on previous measurement outcomes.

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-6.svg)

Finally, since these are all $RZ$, we can merge them. Let


    \mathbf{M}_{k} = \begin{pmatrix} 1 & 0 \\ 0 & e^{-2\pi i\sum_{\ell=0}^{k}  \frac{\theta_{\ell}}{2^{k + 2 - \ell}}} \end{pmatrix}.

With a bit of index gymnastics, we obtain our final QPE algorithm with a single estimation qubit:

![](../_static/demonstration_assets/shor_catalyst/qpe_full_modified_power_with_qft-7.svg)
```
