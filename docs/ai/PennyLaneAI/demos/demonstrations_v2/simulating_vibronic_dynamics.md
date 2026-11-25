<!-- 由 demo2md.py 从 simulating_vibronic_dynamics/demo.py 转换 -->

Simulating Vibronic Dynamics
############################

Simulating static properties will not get us very far.

When it comes to simulating complex quantum effects, classical simulation
is well poised to handle systems that, for the most part,
stay still. Ground state energies and other static quantities are good heuristics,
but the simulations we need to continue progressing areas
such as advanced materials discovery are dynamical in nature. This is something
classical computers just can't seem to crack.

In the paper `"Quantum Algorithm for Vibronic Dynamics" <https://arxiv.org/abs/2411.13669>`\_, Motlagh et al. propose a novel quantum
algorithm for vibronic simulations. This algorithm leverages several
tools including [phase gradient states](demos/efficient_rotations_with_phase_gradient_states),
:doc:`QROM coefficient loading <demos/tutorial_intro_qrom>`, and, foundationally, [Trotterization](demos/exploring_trotterization) to reach
beyond Born-Oppenheimer and toward more realistic, capable dynamic simulations.

Why don't we add this to our toolkits! The following demo will show how the Motlagh et al.
vibronics algorithm can be implemented in PennyLane for a toy example. We will aim
to simulate state evolution for a simple electronic system to demonstrate the functionality
and utility of this algorithm.

## A note on Born-Oppenheimer

In theoretical chemistry, classical simulations tend to make the
`Born-Oppenheimer approximation <https://en.wikipedia.org/wiki/Born%E2%80%93Oppenheimer_approximation>`\_, which
assumes electrons and nuclei can be treated as completely separate entities.
This works very well for ground state energies and simplifies molecular systems
adequately for classical systems to handle.

When we go beyond Born-Oppenheimer to model dynamic systems, though,
it is no longer possible to isolate
electronic degrees of freedom (DOFs) from nuclear DOFs, meaning their paths
cannot be simulated separately. Long story short, if we want to capture the
realistic dynamics of a molecular system, we lose access to approximations that
allow for a reduction in the number of simulation variables and, as a result,
the size of the system will very quickly exceed standard computational
limits. This is especially true when we set out to simulate `vibronic systems <https://en.wikipedia.org/wiki/Vibronic_coupling>`\_,
which are concerned with vibrational
interactions between electrons and nuclei.

Motlagh et al. aim to enable beyond Born-Oppenheimer simulation
with the goal of allowing the limits of classical computation in dynamic simulations
to be overcome.

## The Köppel-Domcke-Cederbaum Hamiltonian

The Köppel-Domcke-Cederbaum (KDC) Hamiltonian is a well known, straightforward
representation of a vibronic system in which the electronic and nuclear
vibrational modes are coupled. It takes the general
form

$$
H = \\mathcal{I}_{el} \\otimes (T_{nuc}+V_0)+\\textbf{W},
$$

where $\\mathcal{I}_{el}$ is the electronic identity operator,
$T_{nuc}$ is the vibrational
kinetic operator, $V_0$ is the reference
potential energy operator, and
$\\textbf{W}$ is a coupling matrix representing the diabatic
potential [^Motlagh2025]. The source paper defines this potential
in a truncated quadratic vibronic coupling (QVC) model as

$$
\\mathbf{W}'_{ij}(\\vec{Q})=\\lambda^{(i,j)}+\\sum_r a_r^{(i,j)}Q_r+\\sum_{r,r'} b\_{r,r'}^{(i,j)}Q_rQ\_{r^\\prime}.
$$

We can interpret this expression by understanding $\\lambda^{(i,j)}$,
$a_r^{(i,j)}$, and $b\_{rr'}^{(i,j)}$ as coupling coefficients and
$Q_r$ as mode-dependent position operators (with $r$ being a specific mode) [^Motlagh2025].
In this truncation, we deal with only the linear and quadratic coordinate terms, which is
adequate to both reduce error and ensure implementability.

We can take the kinetic and potential operators as

$$
T=\\mathcal{I}_{el} \\otimes \\sum_{r=0}^{M-1}\\frac{\\omega_r}{2}P_r^2
$$

and

$$
V =\\sum\_{i,j=0}^{N-1}|j\\rangle\\langle i| \\otimes V\_{ji}
$$

respectively, where
$P$ is the momentum operator and
$V\_{ji}$ represents the sum of the expansion of
$\\textbf{W'}$ in coefficient form and the ground-state
potential $V_0$.

Carrying out a time evolution of the KDC Hamiltonian is useful for modelling applications such as
spectroscopy and energy transfer dynamics. For this
demonstration, we will aim to simulate electronic state evolution for a
small, simple system.

## Grid encoding

To keep our operations efficient, it is important to select a space
representation that allows for easy basis transformation. In classical
computation, it is difficult to use real space for simulations due to the exponential
memory requirements of storing a grid-encoded wave packet. However, using real space provides optimal conditions
for implementing our Hamiltonian, since we can represent both position and momentum operators diagonally,
pending a simple change of basis. This is a clear advantage of using quantum computers
to carry out vibronic simulations. Since memory is not a main bottleneck in the quantum case,
we are free to use real space as we please!

To do this, we need to define the grid on which our system will exist.
Letting the total number of required
grid points for a given mode be $K$ (from which we can determine the number of required
qubits in the system $k=\\log_2(K)$) and taking the computational basis states to
represent the position basis, we can define the
$Q$ operator as

$$
Q|x\\rangle = \\Delta(x-K/2)|x\\rangle,
$$

where $\\Delta=\\sqrt{2\\pi/K}$ is the grid spacing term and $x$ is a
position-basis grid point index. It is more convenient to work in the signed integer representation

$$
Q|x\\rangle = \\Delta \\cdot x |x\\rangle
$$

for our implementation, letting $x \\in {-\\frac{K}{2}, -\\frac{K}{2}+1, \\dots, \\frac{K}{2}-1}$. This discretization dictates the
size of our space and the number of qubits required for our system. We will consistently integrate this representation and the defined
grid convention throughout our variable and circuit definitions.

## Fragmentation and diagonalization

The Motlagh et al. vibronics algorithm is, at its core, a [Trotterization algorithm](demos/exploring_trotterization).
To review, Trotterization is a Hamiltonian
simulation method that addresses the issue of exponentiating non-commuting terms in
a Hamiltonian. In this method, a target Hamiltonian is separated into groups of commuting operators called *fragments* to be
individually exponentiated and interleaved in partial time steps to simulate time evolution.

To implement these fragments in a circuit using gates, they must be diagonal. Off-diagonal terms
run rampant in vibronic systems due to the high degree of coupling, so a complete Trotter step
must include a diagonalization procedure. To address this, Motlagh et al. lay out a Clifford gate-based
scheme for `block diagonalization <https://pennylane.ai/compilation/diagonal-unitary-decomp/details>`\_.

We can take each Hamiltonian fragment to be expressed as the operator

$$
H_m = \\sum\_{j=0}^{N-1}|j\\rangle \\langle m \\oplus j|\\otimes V\_{j,m\\oplus j},
$$

where $m$ and $j$ are electronic state indices.
Since $|j\\rangle \\langle m \\oplus j|$ constructs the matrix geometry of
the fragment, the difference between $j$ and $m\\oplus j$ (representing the `Hamming weight <https://en.wikipedia.org/wiki/Hamming_weight>`\_ in this case) will describe a fragment's proximity
to a diagonal configuration and
dictate how the block should be treated. The logic is as follows:

1. IF $m=0$, we are dealing with a diagonal fragment. Our work here is
   done!

1. IF $j$ and $m\\oplus j$ differ by 1, we can achieve

1. ELSE, pick one of the differing (off-diagonal) bit positions to act as a control for CNOT operations

This can be simply implemented according to the outlined logic.

In the KDC Hamiltonian, it is intuitive to fragment our expression into kinetic
terms and potential terms. As defined, each has its own specifications, so we will
treat them individually.

## The kinetic step

The kinetic energy fragment is, comparatively, simple to establish
and evolve in time, so we will deal with it first.
Cutting to the chase, the kinetic step should, for each mode:

1. Perform a change of basis on the input state to momentum space,
1. Square the corresponding mode's register and store the result in an ancillary register,
1. Apply a rotation to the state register via a [phase gradient register](demos/efficient_rotations_with_phase_gradient_states),
1. Uncompute the ancillary register.

We also know that the kinetic energy coefficients will always be proportional to
$P^2$ and will be independent of the electronic state. This makes our lives easy! Rather than loading
state-dependent coefficients into the system, we can simply encode calculated
coefficients into the initial state.

We can intuitively understand these coefficients as describing the motion of the nuclear states. If
the kinetic term coefficient is $0$, the nucleus is frozen and there is nothing vibronic to simulate.

Motlagh et al. specify the basis transformation should take place via the sequence

$$
P = QFT^\\dagger X\_{k-1} Q X\_{k-1} QFT,
$$

in which the X-gates are applied as a means of bit-ordering.

Once the
basis has been switched, an
:class:`~pennylane.OutPoly` operation targeting $f(x)=(x-K/2)^2$ (which is
equivalent to $x^2$ in the signed-integer picture) can be used to carry
out the squaring operation on the state register.

To apply the rotation step, a [phase gradient](demos/efficient_rotations_with_phase_gradient_states)
approach will be implemented.
Phase gradient rotations work by storing a pre-computed, catalytic state that
holds position-dependent rotation angles. Via quantum addition, these angles can be
applied to corresponding qubits to carry out cheap rotations. It takes the
general form

$$
|R\\rangle = \\frac{1}{2^{b/2}}\\sum e^{i2\\pi y/2^b}|y\\rangle,
$$

where $b$ is the number of wires in the gradient register and determines the
precision of the rotation. A major benefit of using phase gradients is they only need to be prepared
once, since the addition step does not have any impact on the state.

To carry out the addition
without error, we will perform a wire offset step that selects a 'subregister', using only a
portion of the available wires and shifting the binary representation. This virtual indexing
reduces the wire requirements of this addition step, making our classical demonstration
more feasible. This is mathematically
equivalent to carrying out a `logical left shift <https://en.wikipedia.org/wiki/Logical_shift>`\_ in classical computing.

`AddPhaseGradient` handles
this and the logic that carries out the addition of the phase gradient register into the target
register. We will reuse this function in each of our kinetic and potential steps, so
we must account for the requirements of each. The `signed` argument tells the function
if the integer being passed is signed (i.e.,
positive or negative, as it will be in the potential step) or unsigned (as it will be in the kinetic step).

The result of this procedure is a set of target states that have
accumulated a phase equivalent to the change incurred during a given
kinetic time step.

![](../demonstrations_v2/simulating_vibronic_dynamics/pennylane-demo-simulating-vibronic-dynamics-KineticStepCircuit.png)

*Kinetic energy step circuit diagram*

`KineticStep()` executes a single step in totality, first performing the basis transformation,
followed by adding the coefficients to the register, then carrying out the required
quantum arithmetic before uncomputing.

## The potential step

The goal of the potential energy step is to construct the full potential
energy operator for each electron state and coupled
vibrational state. To do this, we
must consider the state-dependent potential coefficients and the vibrational
modes of the system. The operations that will need to be carried out by this
function are:

1. Load the electron state-dependent coefficient terms into the coefficient
   register,

1. If there are multiple vibrational mode states involved in this step,

1. Multiply the full mode state (either a single mode or the product of

1. Add the product of the mode state and coefficient register to the phase

1. Uncompute.

To facilitate loading, the state-dependent coefficients must be determined and stored
in a bit-position-dependent fashion prior to Trotterization. For now, we
will assume that this has been handled and simply passed into our
potential step function for use.
Motlagh et al. specify that the coefficients
can be easily loaded via a QROM. Using PennyLane's built in :class:`~pennylane.QROM`
function, we can simply take computed coefficients and pass them in to the
potential energy step of our choosing.

As shown in our QVC representation of $\\textbf{W'}$, we are only
concerned with scenarios with one or two mode states. Thus, in the case our system
is quadratic, we need to apply an :class:`~pennylane.OutPoly`
operator that multiplies the two mode registers together, just like we did in
the kinetic step. Otherwise, no arithmetic required. The outcome of either of these
cases is added to the phase gradient register via quantum arithmetic multiplier-adder
gates, inducing the corresponding rotation.

In `PotentialStepLinear()`, the outlined procedure is implemented for the linear scenario,
in which no modes need to be multiplied during the execution. Note that here we are using signed
integers to properly interface with the QROM, so the `AddPhaseGradient()` function must be
configured as such.

`PotentialStepQuadratic()` handles the other scenario, in which there are two modes to be multiplied and used in the arithmetic steps.

Given an input of mode states, we can evaluate if an entry is a
singular integer value, a list containing a single entry, or a list containing
two entries, each of which are possible valid inputs. The first two scenarios
will be taken as equivalent to a linear case while the third requires the
multiplication step of the quadratic function. `KDCFrag()` handles this
using simple evaluation logic.

Now that we have the tools we need to carry out a system-wide time evolution,
how exactly do we execute?

## Assembling the Trotter step

It is up to us which Trotterization order we implement. While first order
Trotterization is less resource intensive, second order allows for reduced
`Trotter error <https://arxiv.org/html/2606.30738v1>`\_
and sets us up for a useful uncompute trick later on. In general, a second
order Trotterization is given by

in which $H_m$ is a Hamiltonian fragment and $N$ is the total number of fragments.
Note that this second-order approach iterates the fragments both forward and
backward. This serves to both reduce error and reduce gate requirements since
splitting the potential step into these
mirrored steps lands a $QFT$ next to a $QFT^\\dagger$, meaning we can
easily maintain the proper basis without adding additional transformations.
Phew!

So, our Trotter process should:

1. Perform a half-step evolution on the outermost fragment,
1. For each intermediate fragment,
   a. Diagonalize,
   b. Perform a half-step evolution
   c. Un-diagonalize
1. Repeat step 2 in reverse order,
1. Perform a half-step evolution on the outermost fragment.

We're almost there!

## Registers

The registers we will use for implementation
can be defined according to the requirements of the system using
:func:`~pennylane.registers`. As mentioned,
the phase gradient steps require a register of size $b$, which can be computed
in terms of the desired rotation precision $\\delta$. This is the main
driver of resolution for our task.

It is worth noting that the
flooring step in the kinetic energy coefficient calculation requires a minimum
number of precision bits to be present in the system to avoid flooring to 0
and, therefore, suppressing all coupling effects. As such, `delta` should be
small enough to achieve $b\\geq 5$, though minimizing $b$ will always
lead to a loss of precision. For the purposes of this demo, we will take $b=5$.

## Initial state definition

In "Quantum Algorithm for Vibronic Dynamics", the initial state of the KDC
system is taken to be a simple vertical excitation represented in product form
in relation to electronic state $j$ as

Here,

is the Hermite-Gauss function representation of the harmonic oscillator ground
state, where $Z$ is a normalization constant and $x$ is, again, a
position-basis grid point index. It is stated that one can choose to begin
with a superposition state to enable functionalities such as spectroscopy. In
this demo, since we will be targeting a simple electronic state time
evolution, an initial superposition is not necessary. This state can be
generated using `KDCStatePrep()`.

## Implementation

Finally, we have adequately built up the skeleton of our
simulation!

To keep things simple (and computationally feasible), we will begin by
defining a small system with 2 electron states and 1 vibrational mode.
The potential coefficients will be taken to be a simple array of values
that will soon be scaled by the required factors.

In the source paper, the
full coefficient representation is given as

where $\\alpha$ is the expansion degree of the polynomial term. Taking the bit-wise representation and
considering the time dependence, the full representation of the coefficients
that should be passed into the QROM is

This form allows for easy computation and conversion to the list-of-bit format
required by the QROM. For this demo, $\\alpha$ will be fixed to 1 since
we are only dealing with linear mode behaviour. This can be easily changed
depending on the needs and conditions of the system.

Now, at long last, we can carry out our time evolution.

Define argument lists

This function can then be called for plotting, with each time step appended
to a list that will output a tracked evolution of the electron state.

We did it! The achieved plot depicts a physically expected outcome, in which
an incomplete transfer between the ground and excited state is observed.
The anti-symmetry between the two energy levels shows that no unexpected leakage has occurred,
while the oscillation adheres to expected state transitions for an electron.
This toy model is much smaller and simpler than a real, useful vibronic
system would be, but the results are sufficient to show the utility of
Motlagh et al.'s quantum algorithm for vibronic simulation.

## Conclusion

Preparing to make the most out of quantum technologies is crucial as we
continue to move toward accessible, useful quantum devices. Identifying areas
of interest that are known to be important to researchers, companies, and
individuals is an important first step. Vibronic simulation has the potential
to expand our capacity for material discovery, renewable energy expansion, and
drug exploration. Quantum computing has the potential to make this possible.

PennyLane is continually building out `resources related to quantum chemistry simulations <https://docs.pennylane.ai/en/stable/code/qp_qchem.html>`_,
such as tools for [resource estimation of vibronic dynamic simulation](tutorial_resource_estimation_vibronic_dynamics).
In `"Quantum algorithm for simulating non-adiabatic dynamics at metallic surfaces" <https://arxiv.org/abs/2601.16264>`_, the authors
employ similar techniques to simulate vibronic dynamics using a GAN Hamiltonian. Take advantage of these
resources to explore the ways quantum computers could revolutionize the way we approach
theoretical chemistry.

## References
