<!-- 由 demo2md.py 从 exploring_trotterization/demo.py 转换 -->

Exploring Trotterization

Whether we like it or not, time is always moving forward.

Even more frustrating, things tend to change with time, which we cannot neglect as we set out to model realistic systems. Take, for example, a system of $n$ particles, in which there are $2^n$ possible configurations. In this case, the Hamiltonian energy matrix of the system used in the time evolution operator $U(t)=e^{-iHt}$ would be $2^n \\times 2^n$. This becomes unaffordable very quickly.

Luckily, quantum computers have shown promise in addressing this issue. Instead of having to represent each possible state contained in the problem's Hilbert space, qubits can themselves act as analogues for the particles that make up the system. This has the potential to enable polynomial scaling with particle count rather than exponential scaling. `Maybe Feynman was onto something <https://s2.smu.edu/~mitch/class/5395/papers/feynman-quantum-1981.pdf>`\_!

To make this feasible, we need to take advantage of tools that aid in the task of `Hamiltonian simulation <https://pennylane.ai/topics/hamiltonian-simulation>`_. This demo will focus on **Trotterization**, a simulation method that implements time evolution by segmenting and iteratively "walking" a Hamiltonian forward in time. `Recent developments <https://arxiv.org/abs/2606.30741>`_ have pushed this method further in capability and importance. Together, we will explore why Trotterization is an essential tool for quantum algorithms, work through a simple implementation to various orders, and determine what trade-offs may be necessary in the fault-tolerant picture.

## The commutation problem

For a completely isolated free particle experiencing no external potential, the system's Hamiltonian can be defined in terms of solely kinetic energy and applied via a unitary gate representing the time evolution operator $U\_{free}(t)=e^{-iHt}$, where $T$ is the kinetic energy term. As a Hamiltonian becomes more complex (e.g., additional terms are added), the chance that the time evolution operator $e^{-iHt}$ can be implemented with available gates and computational resources diminishes.

If size is the issue, though, why not just split the Hamiltonian into smaller pieces that *are* executable and hardware compatible? If we take the representation

$$
H=H_1+H_2+...+H_n,
$$

where $H_n$ is an implementable Hamiltonian fragment, we could naïvely say that our time evolution operator becomes

$$
e^{-i(H_1+H_2+...+H_n)t}=e^{-iH_1t}e^{-iH_2t}...e^{-iH_nt}.
$$

In our naïveté, however, we would neglect to consider the commutation relations shared by the split Hamiltonian components. If certain fragments of the Hamiltonian do not commute ($[H_i,H_j] \\neq 0$), then this product would merely be an approximation that is likely not adequately representative of the system we are trying to simulate, resulting in systemic error and inaccurate outputs.

For commuting matrices, where $AB=BA$ and $A$ and $B$ are completely independent,

|

|

For non-commuting matrices, where $AB \\neq BA$ and it is implied that $A$ and $B$ have some dependency,

|

|

So, the Taylor expansion $e^{A+B}=I+(A+B)+\\frac{1}{2}(A+B)^2+...$ differs in the two cases!

As we know, most physical systems require a combination of non-commuting operators to be fully described. If we took $A$ and $B$ to be non-commuting operators, our naïve approach would lead us to blindly exponentiate as

$$
e^{-iHt}=e^{-iAt}e^{-iBt}.
$$

Applying these operators sequentially assumes that the system is accurately described by iterating $A$ *then* iterating $B$, one after the other. This completely ignores the influence the two operators have on each other, implied by their non-commutativity. Position and momentum, for example, do not evolve in time independently. Rats.

Luckily for us, the problem of exponentiating non-commuting equations is not new. The `Lie-Trotter product formula <https://en.wikipedia.org/wiki/Lie_product_formula>`\_ is a well known means of navigating this issue. The Lie-Trotter theorem states that, for arbitrary $m \\times m$ matrices $A$ and $B$,

$$
e^{A+B}=\\lim\_{r \\to \\infty}(e^{A/r}e^{B/r})^r,
$$

where $r$ represents the number of time steps taken in the desired time evolution. Turning back to the Hamiltonian simulation picture, if we take a large, finite $r$ we can approximate the Lie-Trotter formula to the first order Trotterization expression

$$
e^{-iHt} \\approx \\left(\\prod_j e^{-iH_j t/r}\\right)^r.
$$

So, by slicing the total time the simulation is trying to emulate, the dependency shared by non-commuting properties can be integrated via alternating applications of each operator within each time step. In other words, instead of taking one complete $A$ step and one complete $B$ step, we are now alternating small, partial steps in $A$ and $B$, approximating simultaneity to the best of our ability.

![](../demonstrations_v2/exploring_trotterization/pennylane-demo-trotterization-IterativeFitIllustration.png)

By splitting the Hamiltonian into fragments $H_j$, we are generating a new *effective* Hamiltonian that becomes an approximation of the initial Hamiltonian (a true perspective is that $e^{-i(A+B)t}\\approx e^{-iAt}e^{-iBt}$). Carrying out the above Trotterization allows us to execute an *exact* simulation of an *approximate* representation!

## Implementing the Trotter method

The form of the Lie-Trotter approximation implies a clear order of operations that must be executed to simulate the time evolution of a non-commuting system.

The first step of Trotterization is splitting the Hamiltonian. As a rule of thumb, feasible algorithms should strive for a minimal gate count and reduced opportunity for error, meaning we should try to minimize the number of operators required. To achieve this, the Hamiltonian should be split only where mathematically necessary, meaning commuting terms should always be grouped together to the greatest extent possible.

Once the Hamiltonian is appropriately split, we need to ensure that the fragments we are working with can actually be implemented using realistic quantum devices. This tends to require some kind of [transformation](demos/tutorial_mapping) between the native representation of the system and a computationally compatible representation. One relevant example is the mapping of Fermionic states to qubit states via the :func:`~pennylane.jordan_wigner` transformation. For the purposes of the following simple demonstration, we will assume our Hamiltonian was originally defined in the Pauli basis and forgo the transformation step.

Let our Hamiltonian be given by

$$
H=\\alpha X + \\beta Z,
$$

where $\\alpha$ and $\\beta$ are arbitrary coefficients.

Recall that exponentiated Pauli operators are represented by rotation gates, where, letting $\\sigma_i$ be a Pauli operator,

$$
R\_{\\sigma_i}(\\theta)=e^{-i\\frac{\\theta}{2}\\sigma_i}.
$$

So, taking $H_1=\\alpha X$ and $H_2=\\beta Z$

$$
U(t)=e^{-i \\beta Z t}e^{-i \\alpha X t} \\approx R_Z(2\\beta t)R_X(2 \\alpha t).
$$

Finally, the number of time steps $r$ must be defined with the goal of achieving a high level of accuracy while remaining within reasonable computational resource bounds. From there, the circuit should simply alternate between the time evolution operator unitary gates for the desired number of steps.

This is easily translated to code.

Luckily for us, PennyLane has the tools to make this much simpler. Using :func:`~pennylane.trotterize`, the exact same procedure can be carried out on the target Hamiltonian.

That's a match! Another option would be to use :class:`~pennylane.TrotterProduct`, which is an operator class that handles the fragmentation and exponentiation itself. These tools are advantageous for dealing with complex Hamiltonians or working Trotterization into a larger PennyLane workflow. For the purposes of this demonstration, we will continue using our DIY solution, but the choice is yours.

For this simple Hamiltonian, fragmentation is handled by definition. In more complex scenarios, fragmentation must be carried out as its own preliminary step. Take, for example, a Hamiltonian containing the terms $Z_1Z_3$, $Z_2Z_4$, and $X_1X_2$, where $Z_i$ and $X_j$ are Pauli operators. The first and second terms will always commute since they consist completely of Z operators, but neither of the first two operators commute with the third operator. Therefore, the most optimal splitting would yield $H_1=Z_1Z_3+Z_2Z_4$ and $H_2=X_1X_2$. This is often not obvious in complex physical systems, so thorough analysis should be carried out to ensure optimal operator pairing. Tools such as :func:`~pennylane.pauli.group_observables` are very helpful in this case.

## Trotter error

Understanding how Hamiltonian simulations deviate from theoretically expected system behaviour is a `developing field of research <https://arxiv.org/html/2606.30738v1>`_. Intuitively, we expect the size of the time step to be a major contributor to the error, since time steps that are too large tend to obscure system behaviour. A nuanced exploration of exact Trotter error typically begins with consideration of the `Baker-Campbell-Hausdorff formula <https://en.wikipedia.org/wiki/Baker%E2%80%93Campbell%E2%80%93Hausdorff_formula>`_ [^Su2020], which describes the true expansion of an exponentiated non-commuting operator pair as

$$
e^{-iBt}e^{-iAt}=e^{-it(A+B)-\\frac{t^2}{2}[B,A]+i\\frac{t^3}{12}\[B,[B,A]\]-\\dots}.
$$

As is familiar when handling series expansions, the degree to which the BCH formula is truncated dictates the amount of error to expect. Comparing the previous definition of the approximated Trotter formula to this expansion expression, we can see that we are only concerned with the first term and, therefore, our error is dominated by the second-order term $-\\frac{t^2}{2}[B,A]$. Taking $t=\\Delta t=\\frac{t}{r}$ for each time step, we can reason that, in this case, the error is proportional to $\\frac{t^2}{r}$ after the operator is applied $r$ times.

In the simple example implemented in this demo, an observed Trotter error can be achieved by calculating the time evolution of the system analytically and carrying out a comparison. This would, of course, be unfeasible for large, complicated (in other words, useful) models or long time scales, but it is sufficient for this example.

Approximate evolution for Trotter error calculation
Pauli matrix representations

By keeping the simulation duration fixed and varying the number of steps taken, the error at each resolution can be obtained.

As expected, the simulation error decreases with increasing time steps.

## Higher-order Trotterizations

Not too long ago we mentioned that we were working with the BCH formula truncated to the first order term. In other words, we have been taking a first-order Trotterization approach. While this is sufficient for simple, short time scale problems (e.g., systems with weak interaction), ignoring higher order terms and, therefore, reducing precision can result in ignorance of important system characteristics and unnecessarily high error that requires increased resources to account for [^Childs2021]. Thus, the use of higher-order Trotterizations is often necessary to achieve realistic simulation.

A simple, baseline approach to achieving high-order Trotterizations is introducing symmetries into the system that move us closer to reality. Revisiting the analogy used above, the first-order Trotterization alternates between two non-commuting operators and incrementally steps each term in alternating time slices. In a second-order approach, one of the operator terms is further divided into two half-steps to be applied before and after the other operator. In the case of our Hamiltonian, the second-order Trotter product, discovered simultaneously by Strang [^Strang1968] and Verlet [^Verlet1967] in the 1960s, would be

$$
e^{-i\\alpha Xt}e^{-i\\beta Zt}=(e^{-i\\alpha Xt/2r}e^{-i\\beta Zt/r}e^{-i\\alpha Xt/2r})^r
$$

which can be implemented as

$$
S_2(t)=R_X(\\alpha t)R_Z(2\\beta t)R_X(\\alpha t).
$$

A benefit of imposing a symmetric formula such as this is that it cancels out the dominant error term discussed previously. The symmetry, essentially, does not allow for even powers to survive the operator application process, eliminating the dominant $t^2$ term.

Altering the `TrotterStepper()` function to a second-order Trotterization shows the impact this symmetry has on the Trotter error.

Comparing to the first-order results where, for example, the error when $r=10$ is approximately 20%, updating to the second-order Trotterization reduces this error to approximately 12%. Not too shabby!

![](../demonstrations_v2/exploring_trotterization/pennylane-demo-trotterization-HigherOrderComp.png)

Beyond second-order, higher-order Trotterizations can be achieved via the nested application of the second-order Trotterization sequence. A well-known example is the Suzuki five-step ladder [^Suzuki1990], which achieves a fourth-order implementation represented as

$$
S_4(t)=S_2(s_1 t)S_2(s_1 t)S_2((1-4s_1)t)S_2(s_1 t)S_2(s_1 t).
$$

Where $s_1=(4-4^{1/3})^{-1}$ is the first-order Suzuki constant. It should be noted that this is not the only method of achieving higher-order representations and that various methods exist with the goal of reducing Trotter error, minimizing gate count, and achieving high accuracy. To further optimize, `some approaches allow the selective application of high-order Trotter products to dominant terms in a simulation <https://arxiv.org/pdf/2606.30741>`\_, allowing for resources to be allocated to only the instances they are justified.

## Gate synthesis considerations

Before we can officially add Trotterization to our list of capabilities, we must consider how our simulations will interface with eventual fault-tolerant quantum hardware. As upsetting as it can be, the resources provided by quantum hardware will be, in some way, limited. With this in mind, it is important that the resource requirements of the systems we work with are quantified and evaluated. One metric of interest is the number of `T-gates <https://pennylane.ai/blog/2025/01/optimizing-with-op-t-mize-dataset>`\_ required to synthesize our operations.

The PennyLane :func:`~pennylane.estimator.estimate.estimate` tool can be implemented to approximate the number of gates used to carry out a given process, taking a naïve approach. Alternatively, the [multiplexed phase gradient method](demos/efficient_rotations_with_phase_gradient_states), which takes advantage of a static register that holds spatially dependent phase values which can be *added* to a target state as needed, can be used for synthesis.

When we select a gate synthesis method, our initial instinct is to minimize the T count in favour of implementability and efficiency above all. From this perspective, it seems obvious to always select a low-cost method, such as the aforementioned phase gradient approach. Using PennyLane's :func:`~pennylane.transforms.rz_phase_gradient` transformation, the expensive $R_z(\\phi)$ rotations implemented in the above Trotterization can be translated into phase gradient additions and compared to the naïve approach. Since this method only transforms $R_z$ operations, we can perform our desired $R_x$ rotations using an $R_z$ rotation sandwiched between two Hadamard gates. For this example, a step count of $r=200$ will be taken in the resource estimation step.

Convert to phase gradient approach

So, in the case of the naïve approach, the estimated requirements are:

In the case of the phase gradient method, the estimated requirements are:

As expected, the T count is much lower in the phase gradient case, even when adding in the Toffoli gate decomposition taking 1 Toffoli = 4 T gates [^Gidney2018]. Things are looking good, but let us compare the Trotter error in the two methods before we jump to any conclusions.

Recalling our naïve approach accuracy,

Using the same comparison to the analytical solution, we can estimate the error in the phase gradient approach.

Ah ha! A trade-off has made itself clear! In the phase gradient implementation, the Trotter error is universally higher. What is also (maybe even more) interesting is that, after a certain $r$ threshold is reached, the phase gradient system no longer evolves. This is an example of `underflow <https://en.wikipedia.org/wiki/Arithmetic_underflow>`\_ in `quantum arithmetic <https://pennylane.ai/demos/tutorial_how_to_use_quantum_arithmetic_operators>`\_, where the simulation has reached a limit and is stuck rounding to the same value each pass. Since the phase gradient method relies on quantum addition, it may not be the right tool here if our main goal is to reduce error. So, when we choose which techniques to use for gate synthesis, we must consider the needs of our system in tandem with the cost of our system. Sometimes an investment is necessary.

Another thing to consider is the potential **fast-forwardability** of the system [^Cirstoiu2020]. As shown, carrying out quantum simulation on hardware requires a series of gates to be implemented for each time step, meaning the depth of the circuit grows notably with increasing time. If the depth of a simulation circuit maintains proportionality to the length of the time interval being simulated, for example, it runs the (very real) risk of exceeding the `coherence time <https://en.wikipedia.org/wiki/Quantum_decoherence>`\_ of the system. Ideally, running a simulation for time $t$ would require a complexity less than $\\mathcal{O}(t)$ or, in other words, a complexity that is sublinear in $t$. This, in theory, can be achieved by employing a fast-forwarding technique, in which the phase angles used in the time evolution operator can be strategically altered to cover more time in a single step to achieve sublinear complexity. This technique requires the Hamiltonian have a known analytical solution (or, in other words, that it is "exactly integrable"), which is often not the case.

## Conclusion

There is a phenomenon that is renewed over and over again in which the field of mathematics is continually years ahead of physics (especially applied physics). The use of product formulas as tools for time evolution in Hamiltonian simulation is a beautiful example of this, in which a purely mathematical description of how to exponentiate non-commuting operators has become a defining method for time-evolution simulation in today's quantum pursuits. Understanding the basics of how Trotter products can be used and optimized for various applications of quantum simulation opens the door to not only increased utility but a heightened awareness of how the input of many fields is required to achieve viable outcomes. If you are, wisely, looking to add Trotterization to your quantum skill set, check out our `Codebook chapter on product formulas <https://pennylane.ai/codebook/hamiltonian-simulation/trotterization>`\_. Keep calm and Trotter on!

## References
