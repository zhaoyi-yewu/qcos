<!-- 由 demo2md.py 从 tutorial_toric_code/demo.py 转换 -->

We would like for our wire labels to match the sites. To do this, we will be using an `Immutable Data Class <https://realpython.com/python-data-classes/#immutable-data-classes>`\_\_ .
PennyLane allows wire labels to be any **hashable** object, but iterable wire labels are currently not supported.
Therefore we use a frozen dataclass to represent individual wires by a row and column position.

## Setting up Operators

For each type of group operator (X and Z), we will have two different
lists: the “sites” and the “ops”. The “sites” are tuples and will include virtual
sites off the edge of the lattice that match up with locations on the
other side. For example, the site `(6, 1)` denotes the real location
`(0,1)`. We will use the `zgroup_sites` and `xgroup_sites` lists
to help us view the measurements of the corresponding operators.

The "ops" list will contain the tensor observables. We will later
take the expectation value of each tensor.

We will later use the X Group operator sites to prepare the ground
state, so the order here is important. One group needs a slightly
different order due to interference with the periodic boundary
condition.

How can we best visualize these groups of four sites?

We use `matplotlib` to show each group of four sites as a Polygon patch,
coloured according to the type of group. The `misc_plot_formatting` function
performs some minor styling improvements
repeated throughout this demo. The dotted horizontal lines and
dashed vertical lines denote where we glue our boundaries together.

## The Ground State

While individual X and Z operators do not commute with each other, the X Group and Z Group operators
do:

```
 [S_s, P_p] = 0.
```

Since they commute, the wavefunction can be an eigenstate of each group operator independently. To minimize
the energy of the Hamiltonian on the system as a whole, we can minimize the contribution of each group operator.
Due to the negative coefficients in the Hamiltonian, we need to maximize the
expectation value of each operator.
The maximum possible expectation value for each operator is $+1.$ We can turn this
into a constraint on our ground state:

```
  S_s |G \rangle = +1 |G \rangle \qquad \qquad P_p | G \rangle = +1 |G\rangle.
```

The wavefunction

| G \\rangle = \\prod\_{p} \\frac{\\mathbb{I} + P_p}{\\sqrt{2}} |00\\dots 0\\rangle = \\prod\_{p} U_p |00\\dots 0 \\rangle,

where $P_p$ (plaquette) denotes an X Group operator, is such a state.

To check your understanding, confirm that this ground state obeys the constraints using pen and paper.

$|G \\rangle$ contains a product of unitaries $U_p.$ If we can figure out how to apply a single
$U_p$ using a quantum computer's operations, we can apply that decomposition
for every $p$ in the product.

To better understand how to decompose $U_p,$ let’s write
it concretely for a single group of four qubits:

$$
U |0000 \\rangle =
\\frac{\\left(\\mathbb{I} + X_1 X_2 X_3 X_4 \\right)}{\\sqrt{2}} |0000 \\rangle
= \\frac{1}{\\sqrt{2}} \\left( |0000\\rangle + |1111\\rangle \\right).
$$

This `generalized GHZ state <https://en.wikipedia.org/wiki/Greenberger–Horne–Zeilinger_state>`\_\_
can be prepared with a Hadamard and 3 CNOT
gates:

![](../_static/demonstration_assets/toric_code/generalized_ghz_draw.png)

This decomposition for $U_p$ holds only when the initial Hadamard
qubit begins in the $|0\\rangle$ state, so we need to be careful in
the choice of the Hadamard's qubit. This restriction is
why we rotated the order for a single X Group on the right border
earlier.

We will also not need to prepare the final X Group that contains the
four edges of the lattice.

Now let’s actually put these together into a circuit!

From this QNode, we can calculate the group operators' expectation
values and the system's total energy.

## Excitations

Quasiparticles allow physicists to describe complex
systems as interacting particles in a vacuum. Examples of
quasiparticles include electrons and holes in semiconductors, phonons,
and magnons.

Imagine trying to describe the traffic on the road. We could either explicitly
enumerate the location of each vehicle or list the positions and severities of traffic jams.

The first option provides complete information about the system but
is much more challenging to analyze. For most purposes, we can work
with information about how the traffic deviates from a baseline. In
semiconductors, we don’t write out the wave function for every single
electron. We instead use electrons and holes. Neither quasiparticle
electrons nor holes are fundamental particles like an electron or
positron in a vacuum. Instead, they are useful descriptions of how the
wave function differs from its ground state.

While the electrons and holes of a metal behave just like electrons and
positrons in a vacuum, some condensed matter systems contain
quasiparticles that cannot or do not exist as fundamental particles.
The excitations of the toric code are one such example. To find these quasiparticles,
we look at states that are *almost* the ground state, such as the ground state
with a single operator applied to it.

Suppose we apply a perturbation to the ground state in the form of a single
X gate at location $i$ :

| \\phi \\rangle = X_i | G \\rangle.

Two Z group operators $S_s$ contain individual Z operators at that
same site $i.$ The noise term $X_i$ will anti-commute with both
of these group operators:

S_s X_i = \\left( Z_i Z_a Z_b Z_c \\right) X_i = - X_i S_s.

Using this relation, we can determine the expectation value of the Z group
operators with the altered state:

S_s |\\phi\\rangle = S_s X_i |G\\rangle = - X_i S_s |G\\rangle = - X_i |G\\rangle = - |\\phi\\rangle.

Thus,

\\langle \\phi | S_s | \\phi \\rangle = -1.

$S_s$ now has an expectation value of $-1.$

Applying a single X operator noise term changes the expectation value of *two* Z group operators.

This analysis repeats for the effect of a Z operator on the X Group
measurement. A single Z operator noise term changes the expectation values of *two*
X group operators.

Each group with a negative expectation value is considered an excitation. In the
literature, you will often see a Z Group excitation
$\\langle S_s \\rangle = -1$ called an “electric” $e$ excitation and
an X Group excitation $\\langle P_p \\rangle = -1$ called a
“magnetic” $m$ excitation. You may also see the inclusion of an identity
$\\mathbb{I}$ particle for the ground state and the combination
particle $\\Psi$ consisting of a single $e$ and a single $m$
excitation.

Let’s create a QNode where we can apply these perturbations:

What are the expectation values when we apply a single X operation?
Two Z group measurements have indeed changed signs.

Instead of interpreting the state via the expectation values of the operators,
we can view the state as occupation numbers of the corresponding
quasiparticles. A group with an expectation value of $+1$ is in the
ground state and thus has an occupation number of $0.$ If the
expectation value is $-1,$ then a quasiparticle exists in that location.

Since we will plot the same thing many times, we group the following
code into a function to easily call later.

With this function, we can quickly view the expectation values and the location of
the additional X operation. The operation changes the expectation values for the
adjacent Z groups.

What if we apply a Z operation instead at the same site? We instead
get two X Group excitations.

What happens if we apply the same perturbation twice at one
location? We regain the ground state.

The excitations of the toric code are
Majorana particles: particles that are their own antiparticles. While
postulated to exist in standard particle physics, Majorana particles
have only been experimentally seen as quasiparticle excitations in
materials.

We can think of the second operation as creating another set of
excitations at the same location. This second pair then
annihilates the existing particles.

Moving Excitations and String Operators
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

What if we create a second set of particles such that one of the new particles
overlaps with an existing particle? One old and one new particle annihilate
each other. One old and one new particle remain. We still have two particles
in total.

Alternatively, we can view the second operation as moving a single excitation.

Let’s see what that looks like in code:

In that example, we just moved an excitation a little. How about we try
moving it even further?

We end up with strings of operations that connect pairs of quasiparticles.

We can use a branch of topology called `Homotopy <https://en.wikipedia.org/wiki/Homotopy>`\_\_
to describe the relationship between these strings and the wave function.
Two paths $s_1$ and $s_2$ are
**homotopy equivalent** or **homotopic** if they can be continuously deformed into each
other:

s_1 \\sim s_2

In the following picture, assume the red “X” is a defect
in space, like a tear in a sheet. The two blue
paths are equivalent because you can smoothly move one
into the other. You cannot move the blue path into the green path
without going through the defect, so they are not equivalent to each
other.

![](../_static/demonstration_assets/toric_code/homotopy.png)

```
Paths are homotopy equivalent if they can be smoothly deformed into each other.
```

We can divide the set of all possible paths into **homotopy classes**. A homotopy class
is an `equivalence class <https://en.wikipedia.org/wiki/Equivalence_class>`\_\_ under
homotopy. Every member of the same homotopy class can be deformed into every other member of the
same class, and
members of different homotopy classes cannot be deformed into each other. All the
homotopy classes for a given space $S$ form its
`first homotopy group <https://en.wikipedia.org/wiki/Homotopy_group>`\_\_, denoted by $\\pi_1(S).$
The first homotopy group of a space is also called its *fundamental group*.

How do these mathematical concepts apply to the toric code model?
To find out, let's look at a string of Z operations homotopic to the one above.

This next string creates the same final state.
Only the homotopy class of the path used to create the excitations influences
the occupation numbers and total energy.
If the endpoints are the same and the path doesn’t
wrap around the torus or other particles, the details do not
impact any observables.

Contractible loops
^^^^^^^^^^^^^^^^^^

We can also have a loop of operations that doesn’t create any new
excitations. The loop forms a pair, moves one around in a circle, and
then annihilates the two particles again.

The loop doesn’t affect the positions of any excitations, but does it
affect the state at all?

We will look at the probabilities instead of the expectation values
to answer that question.

The toric code's dependence on the homotopy of the path explains
this result. All paths we can smoothly deform into each other will give
the same result. The contractible loop can be smoothly deformed to nothing,
so the state with the contractible loop is the same as the state with no loop, our initial $|G\\rangle.$

We can compute the probabilities for each of these four types of loops:

While X and Z operations can change the group operator expectation values
and create quasiparticles, only X operators can change the probability
distribution. Applying a Z operator would only rotate the phase of the
state and not change any amplitudes. Hence we only use loops of X
operators in this section. I encourage you to try this analysis with
loops of Z operators to confirm that they do not change the probability
distribution.

We can compare the original state and one with a horizontal loop to see
if the probability distributions are different:

These numbers seem small, but remember we have 24 qubits, and thus
$2^{24}=16777216$ probability components. Since the maximum difference
in probabilities is the same size as the maximum probability, we know
this isn’t just random fluctuations and errors. The states are different, but the energies are the same,
so they are *degenerate*.

That compared a horizontal “x” loop with the initial ground
state. How about the other two types of loops? Let’s iterate over all
combinations of two probability distributions to see if any match.

This table shows the model has four distinct ground states. More importantly,
these ground states are separated from each other by long-range
operations. We must perform a loop of operations across the entire
lattice to switch between degenerate ground states.

This four-way degeneracy is the source of the error correction in the
toric code. Instead of 24 qubits, we work with two logical qubits (4 states)
that are well separated from each other by topological operations.

I encourage dedicated readers to explore what happens when a path

In this section, we've seen that the space of ground states is directly
related to the first homotopy group of the lattice. The first homotopy group
of a torus is $\\pi_1(T) = \\mathbb{Z}^2,$ and the space of ground states is
that group modulo two, $\\mathbb{Z}\_2^2.$

What if we defined the model on a differently shaped lattice? Then the space of the
ground state would change to reflect the first homotopy group of that space.
For example, if the model was defined on a sphere, then only a single unique ground state would exist.
Adding defects like missing sites to the lattice also changes the topology. Error correction
with the toric code often uses missing sites to add additional logical qubits.

While we managed to loop one particle around the other, we did not
extract the relative phase applied to the wave function. To procure
this information, we will need the *Hadamard test*.

We just moved two different types of particles around each other and
picked up a phase. As neither bosons nor fermions behave like this, this
result demonstrates that the excitations of a toric code are anyons.

I encourage dedicated readers to calculate the phase accumulated by exchanging:

- A Z Group excitation and a Z Group Excitation
- An X Group excitation and an X Group Excitation
- A combination $\\Psi$ particle and an X Group excitation
- A combination $\\Psi$ particle and a Z Group excitation
- A combination $\\Psi$ particle with another $\\Psi$ particle

The combination particle should behave like a standard fermion. You can create and move combination

In this demo, we have demonstrated:

1. How to prepare the ground state of the toric code model on a lattice

1. How to create and move excitations

1. The ground state degeneracy of the model on a toric lattice, arising

1. The excitations are anyons due to non-trivial mutual statistics
   Make sure to go and modify the code as suggested if you wish to gain more intuition.

Do check the references below if you want to learn more!

## References

Kitaev, A. Yu. "Fault-tolerant quantum computation by anyons."
`Annals of Physics 303.1 (2003): 2-30. <https://doi.org/10.1016/S0003-4916(02)00018-0>`__.
(`arXiv <https://arxiv.org/pdf/quant-ph/9707021>`__)

Fowler, Austin G., et al. "Surface codes: Towards practical large-scale quantum computation."
`Physical Review A 86.3 (2012): 032324. <https://doi.org/10.1103/PhysRevA.86.032324>`__.
(`arXiv <https://arxiv.org/pdf/1208.0928>`__)

Satzinger, K. J., et al. "Realizing topologically ordered states on a quantum processor."
`Science 374.6572 (2021): 1237-1241. <https://www.science.org/doi/abs/10.1126/science.abi8378>`__.
(`arXiv <https://arxiv.org/pdf/2104.01180>`__)

Savary, Lucile, and Leon Balents. "Quantum spin liquids: a review."
`Reports on Progress in Physics 80.1 (2016): 016502. <https://iopscience.iop.org/article/10.1088/0034-4885/80/1/016502/meta>`__.
(`arXiv <https://arxiv.org/abs/1601.03742>`__)

Araujo de Resende, M. F. "A pedagogical overview on 2D and 3D Toric Codes and the origin of their topological orders."
`Reviews in Mathematical Physics 32.02 (2020): 2030002. <https://doi.org/10.1142/S0129055X20300022>`\_\_
(`arXiv <https://arxiv.org/pdf/1712.01258.pdf>`\_\_)
