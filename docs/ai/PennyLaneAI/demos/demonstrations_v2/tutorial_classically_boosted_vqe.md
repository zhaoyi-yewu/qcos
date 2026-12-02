<!-- 由 demo2md.py 从 tutorial_classically_boosted_vqe/demo.py 转换 -->

Classically-boosted variational quantum eigensolver

One of the most important applications of quantum computers is expected
to be the computation of ground-state energies of complicated molecules
and materials. Even though there are already some solid proposals on how
to tackle these problems when fault-tolerant quantum computation comes
into play, we currently live in the `noisy intermediate-scale quantum (NISQ) <https://en.wikipedia.org/wiki/Noisy_intermediate-scale_quantum_era>`\_\_
era, meaning that we can only access noisy and limited devices.
That is why a large part of the current research on quantum algorithms is
focusing on what can be done with few resources. In particular, most
proposals rely on variational quantum algorithms (VQA), which are
optimized classically and adapt to the limitations of the quantum
devices. For the specific problem of computing ground-state energies,
the paradigmatic algorithm is the `Variational Quantum Eigensolver (VQE) <https://en.wikipedia.org/wiki/Variational_quantum_eigensolver>`\_\_ algorithm.

Although VQE is intended to run on NISQ devices, it is nonetheless
sensitive to noise. This is particularly problematic when applying VQE to complicated molecules which requires a large number of gates.
As a consequence, several modifications to the
original VQE algorithm have been proposed. These variants are usually
intended to improve the algorithm’s performance on NISQ-era devices.

In this demo, we will go through one of these proposals step-by-step: the
Classically-Boosted Variational Quantum Eigensolver (CB-VQE) [^Radin2021].
Implementing CB-VQE reduces the number of measurements required to obtain the
ground-state energy with a certain precision. This is done by making use
of classical states, which in this context are product states that can be
written as a single `Slater determinant  <https://en.wikipedia.org/wiki/Slater_determinant>`\_\_
and that already contain some information about the ground-state of the problem.
Their structure allows for efficient classical computation of expectation values.
An example of such classical state would be the `Hartree-Fock state <https://en.wikipedia.org/wiki/Hartree%E2%80%93Fock_method>`\_\_,
in which the electrons occupy the molecular orbitals with the lowest energy.

![](../_static/demonstration_assets/classically_boosted_vqe/CB_VQE.png)

We will restrict ourselves to the $H_2$ molecule for
the sake of simplicity. First, we will give a short introduction to how
to perform standard VQE for the molecule of interest. For more details,
we recommend the tutorial [demos/tutorial_vqe](demos/tutorial_vqe) to learn
how to implement VQE for molecules step by step. Then, we will implement
the CB-VQE algorithm for the specific case in which we rely only on one
classical state⁠—that being the Hartree-Fock state. Finally, we will
discuss the number of measurements needed to obtain a certain
error-threshold by comparing the two methods.

Let’s get started!

## Prerequisites: Standard VQE

If you are not already familiar with the VQE family of algorithms and
wish to see how one can apply it to the $H_2$ molecule, feel free to
work through the aforementioned demo before reading this section.
Here, we will only briefly review the main idea behind standard VQE
and highlight the important concepts in connection with CB-VQE.

Given a Hamiltonian $H,$ the main goal of VQE is to find the ground state energy of a system governed by the Schrödinger
equation

This corresponds to the problem of diagonalizing the Hamiltonian and
finding the smallest eigenvalue. Alternatively, one can formulate the
problem using the `variational principle <https://en.wikipedia.org/wiki/Variational_principle>`\_\_,
in which we are interested in minimizing the energy

In VQE, we prepare a statevector $\\vert \\phi \\rangle$ by applying
the parameterized ansatz $A(\\Theta),$ represented by a unitary matrix,
to an initial state $\\vert 0 \\rangle^{\\otimes n}$ where $n$ is the number of qubits. Then, the parameters $\\Theta$ are
optimized to minimize a cost function, which in this case is the energy:

This is done using a classical optimization method, which is typically
gradient descent.

To implement our example of VQE, we first define the molecular
Hamiltonian for the $H_2$ molecule in the minimal `STO-3G basis <https://en.wikipedia.org/wiki/STO-nG_basis_sets>`\_\_
using PennyLane

We then initialize the Hartree-Fock state
$\\vert \\phi\_{HF}\\rangle=\\vert 1100 \\rangle$

Next, we implement the ansatz $A(\\Theta).$ In this case, we use the
class :class:`~.pennylane.AllSinglesDoubles`, which enables us to apply all possible combinations of single and
double excitations obeying the Pauli principle to the Hartree-Fock
state. Single and double excitation gates, denoted $G^{(1)}(\\Theta)$ and $G^{(2)}(\\Theta)$ respectively, are
conveniently implemented in PennyLane with :class:`~.pennylane.SingleExcitation`
and :class:`~.pennylane.DoubleExcitation` classes. You can find more information
about how these gates work in this `video <https://youtu.be/4Xnxa6tzPeA>`\_\_ and in the demo [demos/tutorial_givens_rotations](demos/tutorial_givens_rotations).

Once this is defined, we can run the VQE algorithm. We first need to
define a circuit for the cost function.

We then fix the classical optimization parameters `stepsize` and
`max_iteration`:

Finally, we run the algorithm.

Note that as an output we obtain the VQE approximation to the ground
state energy and a set of optimized parameters $\\Theta$ that
define the ground state through the ansatz $A(\\Theta).$ We will need
to save these two quantities, as they are necessary to implement CB-VQE
in the following steps.

Equipped with the useful mathematical description of generalized
eigenvalue problems, we can now choose our subspace such that some of
the states $\\vert \\phi\_{\\alpha} \\rangle \\in \\mathcal{H}^{\\prime}$ are
classically tractable.

We will consider the simplest case in which the subspace is spanned only
by one classical state $\\vert \\phi\_{HF} \\rangle$ and one quantum
state $\\vert \\phi\_{q} \\rangle.$ More precisely, we define the
classical state to be a single
`Slater determinant <https://en.wikipedia.org/wiki/Slater_determinant>`\_\_,
which directly hints towards using the *Hartree-Fock* state for several
reasons. First of all, it is well-known that the Hartree-Fock state is a
good candidate to approximate the ground state in the mean-field limit.
Secondly, we already computed it when we built the molecular Hamiltonian
for the standard VQE!

Computing Classical Quantities

```

Computing Quantum Quantities
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Computing Mixed Quantities
~~~~~~~~~~~~~~~~~~~~~~~~~~

Now, we are ready to compute the Hamiltonian
cross-terms.

The cross terms of the $S$ matrix are defined making
use of the projections with the *Hartree-Fock* state.

Solving the generalized eigenvalue problem
```

## Measurement analysis

CB-VQE is helpful when it comes to reducing the number of measurements
that are required to reach a given precision in the ground state energy.
In fact, for very small systems it can be shown that the classically-boosted method
reduces the number of required measurements by a factor of $1000$ [^Radin2021].

Let's see if this is the case for the example above.
Now that we know how to run standard VQE and CB-VQE algorithms, we can re-run the code above
for a finite number of measurements. This is done by specifying the number of
shots in the definition of the devices, for example, `num_shots = 20`. By doing this, Pennylane
will output the expectation value of the energy computed from a sample of 20 measurements.
Then, we simply run both VQE and CB-VQE enough times to obtain statistics on the results.

![](../_static/demonstration_assets/classically_boosted_vqe/energy_deviation.png)

In the plot above, the dashed line corresponds to the true ground state energy of the $H_2$ molecule.
In the x-axis we represent the number of measurements that are used to compute the expected value of the
Hamiltonian (`num_shots`). In the y-axis, we plot the mean value and the standard deviation of the energies
obtained from a sample of 100 circuit evaluations.
As expected, CB-VQE leads to a better approximation of the ground state energy - the mean energies are lower-
and, most importantly, to a much smaller standard deviation, improving on the results given
by standard VQE by several orders of magnitude when considering a small number of measurements.
As expected, for a large number of measurements both algorithms start to converge to similar
results and the standard deviation decreases.

`Note: In order to obtain these results, we had to discard the samples in which the VQE shot noise underestimated the true ground state energy of the problem, since this was leading to large variances in the CB-VQE estimation of the energy.`

## References

```
M. D. Radin. (2021) "Classically-Boosted Variational Quantum Eigensolver",
`arXiv:2106.04755 [quant-ph] <https://arxiv.org/abs/2106.04755>`__ (2021)
```
