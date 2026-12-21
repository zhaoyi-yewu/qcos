<!-- 由 demo2md.py 从 tutorial_quantum_phase_transitions/demo.py 转换 -->

Seeing Phase Transitions with Quantum Computers

## Introduction

A phase transition occurs when a system undergoes an abrupt, qualitative change in one or more of its properties---for
instance, liquid water freezing to form ice. Phase transitions are of significant importance across many areas
of physics, including condensed matter physics [^Vojta2002], cosmology [^Mazumdar2019], and high-energy physics [^Mueller2023].

They are important for several reasons: they facilitate the discovery of new quantum states of matter,
help illuminate entanglement and long-range correlations within quantum systems, and help us understand the behaviour of
many different quantum systems at the same time (due to the property of universality).

This tutorial introduces three quantum phase transitions relevant to condensed matter physics
and demonstrates how to simulate them on a quantum computer. The transitions covered here include the one-dimensional (1D)
and two-dimensional (2D) quantum Ising model and a dynamical quantum phase transition (i.e., phase transitions occurring in time evolution).

<br>

Studying these transitions analytically is challenging; the associated discontinuities can cause mathematical models to break down.
Although classical numerical simulations have been widely used, the required computational resources for certain cases can be prohibitive.
But there's another way to study phase transitions: using a quantum computer. Potentially, they can compute aspects of phase
transitions more efficiently than any conventional technique.

To date, quantum computers have been employed to investigate quantum phase transitions in diverse areas, including those related to the early
universe and high-energy particle colliders [^Mueller2023], a topological transition in an Ising-like model [^Smith2019],
the transverse Ising model [^Haghshenas2024], and noisy quantum systems [^Chertkov2022].
Furthermore, these systems have been applied to studying scalar quantum field theory [^Thompson2023] and the evolution of the universe [^Vodeb2025].

Note: This tutorial focuses on the *quantum* Ising model. It complements existing content on this
model: [3-qubit Ising model in PyTorch](demos/tutorial_isingmodel_PyTorch), `Transverse-field Ising model <https://pennylane.ai/datasets/transverse-field-ising-model>`\_, and [Quadratic Unconstrained Binary Optimization (QUBO)](demos/tutorial_QUBO)

## What is the Ising model?

The simplest Ising model consists of $N$ qubits arranged along a line.

![](../_static/demonstration_assets/quantum_phase_transitions/Fig_1_Ising_chain.png)

The system’s Hamiltonian is

$$
\\begin{equation}
H = -J ,, \\Sigma\_{i=0}^{N-2} \\sigma\_{z}^{(i)} \\sigma^{(i+1)}\_{z},
\\end{equation}
$$

where $\\sigma\_{z}^{(i)}$ is the Pauli-Z operator for the $i^{th}$ qubit and $J$ is the interaction strength
between neighbouring qubits.

The code below creates this Hamiltonian for three qubits:

## Why is the Ising Model Important?

At first glance, the Ising model looks like it's simple and unrealistic. However, it correctly
models many properties of real-world magnets. Also, its simplicity allows us to actually solve it.
You can think of the Ising model as a sandbox to play in and quickly learn about the essence of
various complex real-world phenomena.

The Ising model exhibits a wide range of interesting emergent properties, such as phase transitions.
One calculation that gives us insight into their behaviour is finding the ground state of the Ising
model and seeing how it changes as the interactions change. Often, we're looking to see if a phase
transition happens.

Let's look at an example.

## Seeing Phase Transitions with Quantum Computers

To do this, we'll use the well-known variational quantum eigensolver (VQE) algorithm to find the
ground state. You can find an introduction to it [here](demos/tutorial_vqe).

Let's start by finding the ground state of the Ising model for a fixed value of $J$.
We'll use the Hardware Efficient Ansatz (HEA) [^Kandala2017] to do this. It's a
general-purpose ansatz that efficiently represents a wide range of quantum states, it consists of:

1. Applying three single-qubit rotations to each qubit. Each one is parameterized by a different rotation angle.

1. Applying a CNOT gate to each neighbouring pair of qubits.

1. Applying three single-qubit rotations to each qubit. Again, each one is parameterized by a different rotation angle.

The graph above shows that the energy $E$ gradually decreases until it reaches $E = - 4$.
To check that this result makes sense, let's think about the Hamiltonian. Consider the first term, $-2 \\sigma\_{z}^{(0)} \\sigma\_{z}^{(1)}$.
When the first two qubits are in the computational basis state
$| 0 \\rangle$ , the product $\\langle \\sigma\_{z}^{(0)} \\sigma\_{z}^{(1)} \\rangle$ is $(+1)(+1) = +1$. Multiplying this by $J = -2$
gives an energy of -2. When the last two qubits are in the state $| 0 \\rangle$, the second term $-2 \\langle \\sigma\_{z}^{(1)} \\sigma\_{z}^{(2)} \\rangle$ is also $E = -2$. Combining
these results gives $E = -2 -2 = -4$. When all the qubits are in the other basis state
$(| 1 \\rangle)$, we also get $E = -4$. These two calculations agree with the numerical result from VQE. So far, so good.

Let's now introduce an extra energy term that's proportional to the sum of all the Pauli X operators:

$$

- h\_{x}\\Sigma\_{i=0}^{N-1} \\sigma\_{x}^{(i)}.
  $$

If our qubits are actually spin-1/2 particles (e.g., electrons), $h\_{x}$ is a horizontal
magnetic field. Often, it's called a *transverse field*.
We introduce the extra term to increase the system's complexity and to see if it leads to any interesting phase transitions. As you'll see, it does.

The system's Hamiltonian becomes

$$
H = -J ,, \\Sigma\_{i=0}^{N-2} \\sigma\_{z}^{(i)} \\sigma^{(i+1)}_{z} - h_{x}\\Sigma\_{i=0}^{N-1} \\sigma\_{x}^{(i)}.
$$

A quantum phase transition happens when we change the ratio $J/h_x$. Physically, this
corresponds to changing the relative strength of the coupling interaction and the horizontal
magnetic field. When $J$ is much larger than $h\_{x}$, the ground state corresponds to
all the spins (i.e., the qubits) being aligned vertically (parallel to the $z$ axis).

But, when $h\_{x}$ is much greater than $J$, the ground state corresponds to
all the spins being aligned along the $x$ axis parallel to the magnetic field:

When $J/h\_{x} = 1$, the ground state suddenly switches from the first state (all
vertical) to the second one (all horizontal). This is a quantum phase transition. The interplay
between $J$ and $h\_{x}$ is like a tug of war. The coupling constant $J$ tries to
align all the qubits vertically, in the computational basis. The magnetic field $h\_{x}$ tries
to align them horizontally, in the Pauli X basis. Depending on value of $J/h\_{x}$, one of the two constants
will dominate.

To see the phase transition, let's introduce the total magnetization operator $M$ of all
the qubits:

$$
M =\\frac{1}{N} \\Sigma\_{i} \\sigma\_{Z}^{(i)}.
$$

It's just the sum of all the Pauli $Z$ operators scaled by the number of qubits. For example,
for the state $| \\psi \\rangle = |0 \\rangle |0\\rangle$,
$\\langle M \\rangle = \\frac{1}{2} \\left( 1 + 1 \\right) = 1$. The total magnetization tracks the phase change as
follows:

- When $h\_{x} \\gg J$, $\\langle M \\rangle = 0$ as each qubit is in an equal superposition of $|0 \\rangle$ and $|1 \\rangle$.

- When $J \\gg h\_{x}$, $| \\langle M \\rangle | = 1$ as the qubits are either all in $|0 \\rangle$ or all in $|1 \\rangle$.

Now that we've calculated $\\langle M \\rangle$, let's plot the results.

Plot |<magnetization>| versus J

Notice how the magnetization increases sharply around $J/h\_{x} = 1$. This suggests that a phase transition is happening.
(It's also well known that a phase transition does happen at this value [^Subir2011].) Why doesn't the graph have a sharp and discontinuous increase at
exactly $J/h_x=1$? There are two reasons:

- Like all other numerical results, this result is just approximate.
- The phase transition happens at $J/h_x=1$ in the asymptotic limit of large $N$, i.e., as the number of qubits goes to infinity. You can see this by plotting how $M$ changes for three different values of $N = 4, 5, 6$.

magnetization values for N = 4

Notice how the increase in $|\\langle M \\rangle |$ gets steeper as we increase $N$. You can
think of this as showing that we're getting closer and closer to the asymptotic behaviour of a truly
discontinuous phase transition.

![](../_static/demonstration_assets/quantum_phase_transitions/Fig_5_2D_Ising_model.png)

Like we did for the 1D model, let's find the ground state using VQE.

The energy in the graph approaches -4.5, which makes sense. The Hamiltonian has four two-qubit interaction terms and the
smallest that each one can be is -1. So, the ground-state energy must be less than -4. Let's vary the ratio $J/h\_{x}$ again and calculate the
average value of the magnetization $\\langle M \\rangle$ each time. Finally, let's plot the results and see if there's a quantum
phase transition.

Let's plot the results.

Plot |<magnetization>| versus J

From the graph, it's unclear if there's a phase transition. Looking at it, multiple data points are
bunched up on the left. To spread them out, let's change the scale by ignoring the last two
points.

Like in the 1D case, the magnetization displays a rapid increase. This is consistent with a phase change
but it's not conclusive as the increase is somewhat gradual. This is because $N$ is so small.
Note that the result is consistent with where the phase change is known to occur [^Blote2002], [^Hashizume2022].

## Time Evolution & Dynamical Phase Transitions

Another important aspect of quantum systems is how they evolve over time.
Sometimes, this evolution is hard to simulate on classical computers. So, researchers are
interested in modelling it on quantum computers. Occasionally,
some property of a quantum system changes abruptly. This is called a *dynamical quantum
phase transition*: a phase transition that happens during the time evolution
of a quantum system [^Heyl2013].

To evolve the Ising model in time, we'll use the well-known Suzuki-Trotter product approximation. The code below does this.

To see if a dynamical phase transition happens, let's consider an observable called the *rate function*
$\\gamma$. It depends on the overlap between the quantum state that we start with and the final state at
some time $t$. More specifically,

where $G = \\langle \\psi\_{i} | \\psi\_{f}\\rangle$, and $| \\psi\_{i}\\rangle$ and $| \\psi\_{f} \\rangle$ are the initial and final states,
respectively. As the system evolves, we'll keep calculating $\\gamma$. If it changes discontinuously,
then a dynamical phase transition has happened.

The function below calculates $\\gamma$ at time $T$.

Let's now calculate $\\gamma$ at different times to see how it evolves. Finally, let's graph the value of $\\gamma$ versus time to see if a dynamical phase transition happens.

Notice the discontinuous change at $t = 1.5$. There, the derivative $\\frac{d \\gamma}{d t}$ is undefined.
Phase transitions are characterized by discontinuous changes. So, the discontinuity suggests that a phase change is happening.
This conclusion is supported by classical numerical simulations that show a phase
transition at $t = 1.5$ [^Nicola2021].

## Summary

In this demo, we have shown how you can use quantum computers to simulate quantum phase
transitions in the 1D and 2D quantum Ising models. We've also shown how to use quantum computers to see dynamical quantum phase transitions.

## Acknowledgement

Damian Pope would like to thank Professor Matthew Johnson (Perimeter Institute for Theoretical Physics and
York University) for insightful discussions on quantum phase transitions in cosmology and quantum computing.

## References
