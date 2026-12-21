<!-- 由 demo2md.py 从 tutorial_constant_depth_mps_prep/demo.py 转换 -->

Sequential preparation circuit

```

An MPS like the one above can be prepared in linear depth using an established technique
by Schön et al. [^schoen]. We introduce this technique here because the new
constant-depth construction uses it as a (parallelized) subroutine, and because we will
later compare the two approaches.

The MPS $|\Psi\rangle$ above is given by the rank-3 tensor $A.$
We can think of this as an operator that acts on a bond site and simultaneously *creates*
a physical site. However, a unitary quantum circuit is not allowed to
create qudits out of nowhere. To fix this, we construct a unitary operation
from $A$ that already takes a physical site as input.
This means that we build a new rank-4 tensor $U$ with an additional
axis of dimension $d.$ Then we demand that $U$ acts like $A$ if this
new physical input axis is in the state $|0\rangle.$ That is, after applying $U$
to a physical site in $|0\rangle$ and a bond site, we obtain the same result as
applying $A$ to the bond site alone.

We leave the action of $U$ on other physical input states undefined, and only require
it to make $U$ unitary overall.
In short, our construction can be written as


    U = \sum_m A^m \otimes |m\rangle\!\langle 0| + C_\perp,

where $C_\perp$ can be any operator making $U$ unitary.

In the definition of the MPS, the bond site is passed on between copies of $A,$
sequentially creating physical sites. Likewise, we will apply our unitary $U$ to
a sequence of physical sites (each in the initial state $|0\rangle$) while passing
on a single bond site. This way, we chain up the unitaries on the bond site like beads
on a string.


Alongside the correspondence between $U$ acting on $|0\rangle$ and $A,$
these steps are visualized in the sketch above.
Note that the sketch deviates from standard circuit diagrams:
Usually each wire corresponds to one qudit in the algorithm and the position of
the qudits is fixed through the wire position. Here, the two bond qudits start as
the top two wires, and one of them is moved to the bottom throughout the circuit.

The sequential preparation circuit now consists of the following steps.

#. Start in the state $|\psi_0\rangle = |0\rangle^{\otimes N}\otimes |00\rangle_D.$
   The last two sites are non-physical bond sites, encoded by $D$-dimensional qudits.

#. Entangle the bond qudits into the state
   $|I\rangle = \frac{1}{\sqrt{D}}\sum_j |jj\rangle_D.$

#. Apply the unitary $U$ to each of the $N$ physical sites, with the
   $D$-dimensional tensor factor always acting on the first bond qudit.
   Denoting $U$ acting on the $i$\ -th physical site and the first bond site


       |\psi_1\rangle
       &= \prod_{i=N}^{1} U^{(i)} |0\rangle^{\otimes N} \frac{1}{\sqrt{D}} \sum_j|jj\rangle _D\\
       &= \frac{1}{\sqrt{D}} \sum_j \prod_{i=N-1}^{1} U^{(i)}
       \sum_{m_N=0}^{d-1} |0\rangle^{\otimes N-1}|m_N\rangle A^{m_N}|jj\rangle _D\\
       &= \frac{1}{\sqrt{D}} \sum_j
       \sum_{\vec{m}} |\vec{m}\rangle A^{m_1} A^{m_2}\cdots A^{m_N}|jj\rangle_D\\
       &= \frac{1}{\sqrt{D}} \sum_{j,k}
       \sum_{\vec{m}} |\vec{m}\rangle \langle j|A^{m_1} A^{m_2}\cdots A^{m_N}|k\rangle |jk\rangle_D

   We can see how each $U^{(i)}$ contributes a factor of $A$ and a corresponding


#. Measure the two bond qudits in the (generalized) Bell basis and postselect on the outcome


       |\psi_2\rangle
       = \sum_{\vec{m}} \operatorname{tr}[A^{m_1}A^{m_2}\cdots A^{m_N}]|\vec{m}\rangle
       = |\Psi\rangle.

   Note that this step is *probabilistic* and we only succeed to produce the state if we measure


We see that we prepared $|\Psi\rangle$ with an entangling operation on the bond qudits, one unitary per
physical qubit, and a final basis change to measure the Bell basis. Overall, this amounts to a linear
operation count and circuit depth.

**Example**

For our example MPS $|\Psi(g)\rangle,$ let us first find the unitary $U.$
For this, consider the fixed part of $U.$

We see that this fixed part has two norm-1 columns already, i.e., it maps the input states
$|00\rangle$ and $|10\rangle$ to normalized, orthogonal quantum states.
We can complement this by mapping $|01\rangle$ and $|11\rangle$ to two other
normalized states that are mutually orthogonal again. This turns out to be easy for the
small example here and leads to the following:

Great! This means that we already found the unitary $U$ for this MPS.
We will implement it as the matrix that it is via :class:`~.pennylane.QubitUnitary`.
If you're curious, you can try to decompose it into elementary gates (hint: you only
need two!).

Now let's code up the entire sequential preparation circuit (we will be applying
the unitary $U$ to the second instead of the first bond qubit). We implement the
measurement and postselection step as a separate function ``project_measure`` for
easier reusability later on.

We will use this circuit later to compare the constant-depth circuit
against it. For now, let's draw it.

The sequential preparation circuit already uses mid-circuit measurements, as is visible
from the measurement steps on the first and last qubit, which are set to postselect the
outcome $|0\rangle.$ However, there is no feedforward control that modifies the circuit
dynamically based on measured values. This will change in the following sections.

Fusion of MPS states with mid-circuit measurements
```

The next ingredient for the constant-depth MPS preparation circuit is to fuse the product
state of two MPS states together into one (entangled) MPS. Recall that a single sequential
creation of this final MPS would pass a bond site between the first and second group of physical
sites, chaining them like beads on the same string. The fusion step allows us to replace
this connection with dynamic circuit components after creating two independent MPS.
This is like knotting together two strings on which we chained beads independently before.
As a matter of fact, chaining beads on smaller strings and the fact that we can knot them
together simultaneously is at the heart of going from linear to constant circuit depth.

Before we dive into the mathematical details, we visualize the idea behind the fusion step
schematically:

Consider a state $|\\Phi\\rangle=|\\Phi_1\\rangle\\otimes|\\Phi_2\\rangle,$ where

```
|\Phi_{r}\rangle = \frac{1}{\sqrt{D}} \sum_{j,k}
\sum_{\vec{m}} |\vec{m}\rangle \langle j|A^{m_1} A^{m_2}\cdots A^{m_{N_r}}|k\rangle |jk\rangle_D
```

for $r=1,2$ are MPS on $N_r$ qudits, respectively. We assume that they have been
prepared with the sequential technique from above, but that the bond
qudits have not been measured yet. In particular, the postselection step has not been performed
yet. Using the form of $|\\psi_1\\rangle$ from the recipe above, we can write
this state as

```
|\Phi\rangle = \frac{1}{D} \sum_{j,k,\ell,p}
\sum_{\vec{m}} |\vec{m}\rangle  |jk\ell p\rangle_D
\langle j|A^{m_1} \cdots A^{m_{N_1}}|k\rangle_D
\langle \ell|A^{m_{{N_1}+1}} \cdots A^{m_{{N_1}+{N_2}}}|p\rangle_D.
```

Now we want to measure two bond qudits in an entangled basis, one of
$|\\Phi_1\\rangle$ and $|\\Phi_2\\rangle$ each (e.g., the ones indexed
by $k$ and $\\ell$ above). Assume this basis
to be given in the form of (orthogonal) states

```
|B^k\rangle=\frac{1}{D} \sum_{j,\ell=1}^D \left(B_{j\ell}^k\right)^\ast |j\ell\rangle,
```

which in turn are characterized by $D\\times D$ matrices $B^k.$
We can change the basis on the bond qudits to be measured by applying the unitary
$V=\\sum_k |k\\rangle!\\langle B^k|,$ which leads to the state

```
|\Phi'\rangle = \frac{1}{D} \sum_k \sum_{i,j,\ell,p}
\sum_{\vec{m}} |\vec{m}\rangle  |k\rangle_{D^2} |ip\rangle_D
\langle i|A^{m_1} \cdots A^{m_K}B^kA^{m_{K+1}} \cdots A^{m_{K+L}}|p\rangle_D,
```

where we used that $\\sum\_{j,\\ell} |j\\rangle B^k\_{j\\ell}\\langle\\ell|=B^k.$
We now can measure the two bond qudits and will know that for a given measurement
outcome $k,$ we obtained the MPS state on $K+L$ qubits, up to
a defect, namely the matrix $B^k$ that depends on the outcome.

In full generality, the fusion strategy may seem complicated, but it can take
a very simple form, as we will now see in our example.

**Example**

We will use the Bell basis to perform the mid-circuit measurement, i.e.,

```
|B^0\rangle &= \frac{1}{\sqrt{2}}(|00\rangle+|11\rangle)\quad
|B^1\rangle = \frac{1}{\sqrt{2}}(|01\rangle+|10\rangle)\\
|B^2\rangle &= \frac{1}{\sqrt{2}}(|00\rangle-|11\rangle)\quad
|B^3\rangle = \frac{i}{\sqrt{2}}(|01\rangle-|10\rangle).
```

This choice must seem arbitrary at this point, but will become clear
later on. There, we will see that in general the matrices $B^k$ and the MPS
tensor $A$ have to "play well" together.
As an example, this choice leads to $B^1\_{j\\ell} = 1$ for
$(j,\\ell)=(0, 1)$ and $(j, \\ell)=(1,0),$ and $B^1\_{j\\ell}=0$
otherwise (note that the factor $\\frac{1}{\\sqrt{2}}$ is not part of $B^k$
in the general equation above). This means that $B^1=X,$ the Pauli matrix!
Similarly, we find

```
B^0 = I \quad B^1 = X \quad B^2 = Z \quad B^3 = Y,
```

i.e., all standard Pauli matrices.
The measurement procedure can then be coded up in the following short function,
which is similar to the `project_measure` function from the sequential preparation
routine. Note, however, that instead of postselecting, we record the measurement
outcome in the form of two bits representing the index $k$ of the operator
$B^k, which we will use further below.

Fusing two MPS together that have been prepared by the sequential routine
now is really simple:

However, as mentioned above, the produced state is not quite the MPS state on two qubits,
because of the impurities caused by the fusion measurement. We can check this
by undoing the fusion-based preparation with the two-qubit sequential circuit
and measuring an exemplary expectation value.
If the two separately prepared MPS and the fusion step did prepare the correct
MPS already, the test measurement would just be $\\langle 00 | Z_0| 00\\rangle=1.$

This means we still need a way to remove the defect matrices $B^k$ from the
state that ended up in the prepared state when we performed the fusion measurement.
*Operator pushing* will allow us to do exactly that!

Operator pushing

```

The last building block we need is so-called operator pushing. In fact, whether or not an MPS
can be prepared with the constant-depth circuit depends on whether certain operator pushing
relations are satisfied between the matrices $B^k$ from the fusion step and the MPS
tensor $A.$ We will not go into detail about these conditions but assume here that
we work with compatible MPS and measurements.

Operator pushing then allows us to push a defect operator $B^k$ from one bond
axis through the tensor $A$ of the MPS to the other bond axis and to the physical axis.
In general, doing so will change the operator, i.e., we end up with different operators
$C^k$ and $D^k$ on the bond and physical axes, respectively.
Visually, we find:


For simplicity, we denote a push by $B^k\mapsto (C^k, D^k).$

**Example**

In the fusion step above we picked the Bell basis as measurement basis, without
further specifying why. As we saw, this basis leads to Pauli matrices as impurities
$B^k.$ It turns out that those matrices satisfy simple pushing relations together with
the tensor $A$ of our example MPS $|\Psi(g)\rangle,$ explaining this choice of
measurement basis. In particular, the relations are


|

That is, in the notation above we have
$X\mapsto (Y, Y),$
$Y\mapsto (Y, X),$ and
$Z\mapsto (I, Z).$
Note that the bond axis operator either is trivial (the identity), or a Pauli $Y$ operator.
These pushing relations allow us to push the bond axis operator through to an open boundary
bond axis of the fused MPS. In addition, we can remove the operators on the physical axes by
applying the correct Pauli operation to the physical site, conditioned on the fusion measurement
outcomes. If we have an MPS on $L$ sites, pushing through a Pauli will have the
following effect:

- If it is a Pauli $Y,$ all physical sites need to be corrected by a Pauli $X,$ and
  a Pauli $Y$ is pushed to the opposite bond site.

- If it is a Pauli $X,$ a Pauli $Y$ is applied to the first physical qubit, and afterwards
  the case above is recovered, leading to applying Pauli $X$ and pushing through a Pauli $Y.$

- If it is a Pauli $Z,$ a Pauli $Z$ is applied to the first physical qubit and we are done.
  No operator is pushed through on the bond axis.

We can recast this condition into the following dynamic circuit instructions:

- If the first/second bit of the measurement outcome bitstring is active, apply a Pauli $Z/Y$
  to the first physical qubit.

- If the second bit is active, apply a Pauli $X$ to all other physical qubits.

This pushing and correction step is captured by the following function.

## Piecing the algorithm together

Now that we discussed the sequential preparation algorithm, fusion with mid-circuit
measurements, and operator pushing, we have all components for the constant-depth
preparation algorithm. As inputs it requires the tensor $A$ (or the unitary
$U$ to reproduce $A$), the total number of physical sites $N,$
and the block size $q.$

#. Prepare $\frac{N}{q}$ MPS of size $q$


#. Fuse together the blocks of MPS using mid-circuit measurements and store the


#. Push the resulting defect operators to one of the outer bond sites and


#. Undo the operator that was pushed to the outer bond site by conditionally applying


#. Perform the same projection step as in the sequential preparation algorithm on


We summarize the algorithm in the following sketch, which again follows [^smith].


It is important to remember that showing the existence of suitable operator pushing
relations (and finding them explicitly) is a crucial step of the algorithm, which goes
beyond the scope of the demo.

The projective measurement step at the end is the same as for the sequential
preparation algorithm, and therefore is *probabilistic*, with the same
success probability.

**The block size** $q$

The size of the blocks that have to be prepared in the first step depends on multiple
considerations. First, the block must be such that operator pushing relations are
available. Often this will determine a minimal block size, and multiples of that
size are valid choices as well. Second, the depth of the (parallelized) sequential
preparation circuits is proportional to $q,$ determining a key contribution
to the overall depth of the algorithm. Third, the sequential algorithm requires
two bond qudits for each block, leading to $\frac{2N}{q}$ auxiliary qudits
overall. Note how the product of the depth and the number of auxiliary qubits is
linear in $N.$

**Example**

For our example MPS $|\Psi(g)\rangle,$ we already defined and coded up the
sequential preparation circuit for a flexible number of qubits (Step 1),
the measurement-based fusion (Step 2), and the operator pushing and correction step
(Step 3). This makes putting the algorithm together quite simple. We only need to
define an XOR for our operator bit strings and a function that applies a correcting
Pauli operator to the final bond site after pushing through the operator (Step 4).

We built the full constant-depth circuit to prepare the MPS
$|\Psi(g)\rangle.$
Before we evaluate the states it produces, let's see how the circuit looks.
We'll add some boxes for the individual subroutines, and recommend opening
the figure in a separate tab.

Let's check that the constant-depth circuit produces the same probability
distribution as the sequential circuit.

Nice, we arrived at a *constant-depth* circuit that reproduces the existing sequential
preparation circuit, which has linear depth!
Note that while the dynamic operations of steps 2 and 3 appear visually to have a linear depth,
they can be applied in parallel because they are only controlled by classical
registers.

## Conclusion

We successfully implemented a constant-depth dynamic quantum circuit that
prepares an MPS with a parametrized correlation length. In particular,
we saw that a dynamic quantum circuit can reach quantum states in constant depth
that require linear depth with purely unitary circuits.
The cost for this advantage are the auxiliary qubits we had to add as intermediate
bond sites.
This constant-depth algorithm is an exciting advance in
state preparation techniques, alleviating requirements of coherence times and
connectivity on hardware.

We want to note that there are other MPS preparation algorithms with depths that only
scale logarithmically in the qubit count [^malz1]. They, too, can be improved further by
using mid-circuit measurements and dynamic circuit operations [^malz2]

For more information, consider the original article, the mentioned reviews, as well
as our demos on dynamic circuits and tensor network states.

Happy preparing!

## References


    Kevin C. Smith, Abid Khan, Bryan K. Clark, S.M. Girvin, Tzu-Chieh Wei
    "Constant-depth preparation of matrix product states with adaptive quantum circuits",
    $arXiv:2404.16083 <http://www.arxiv.org/abs/2404.16083>`__, 2024.


    C. Schön, E. Solano, F. Verstraete, J. I. Cirac, M. M. Wolf
    "Sequential Generation of Entangled Multiqubit States", Physical Review Letters, **95**, 110503,
    `closed access <https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.95.110503>`__, 2005.
    `arXiv:quant-ph/0501096 <http://www.arxiv.org/abs/quant-ph/0501096>`__, 2005.


     U. Schollwoeck
     "The density-matrix renormalization group in the age of matrix product states",
     Annals of Physics **326**, 96,
     `closed access <https://www.sciencedirect.com/science/article/abs/pii/S0003491610001752>`__, 2011.
     `arXiv:1008.3477 <https://arxiv.org/abs/1008.3477>`__, 2010.


    Z. Wei, D. Malz, J. I. Cirac
    "Efficient adiabatic preparation of tensor network states", Physical Review Research, **5**, L022037,
    `open access <https://link.aps.org/doi/10.1103/PhysRevResearch.5.L022037>`__, 2023.


    Z. Wei, D. Malz, J. I. Cirac
    "Preparation of Matrix Product States with Log-Depth Quantum Circuits", Physical Review Letters, **132**, 040404,
    `open access <https://link.aps.org/doi/10.1103/PhysRevLett.132.040404>`__, 2024.
```
