<!-- 由 demo2md.py 从 tutorial_resource_estimation/demo.py 转换 -->

Resource estimation for quantum chemistry

Quantum algorithms such as
`quantum phase estimation <https://docs.pennylane.ai/en/stable/code/api/pennylane.QuantumPhaseEstimation.html>`\_
(QPE) and the [variational quantum eigensolver](demos/tutorial_vqe) (VQE)
are widely studied in quantum chemistry as potential avenues to tackle problems that are intractable
for conventional computers. However, we currently do not have quantum computers or simulators
capable of implementing large-scale
versions of these algorithms. This makes it difficult to properly explore their accuracy and
efficiency for problem sizes where the actual advantage of quantum algorithms can potentially occur.
Despite these difficulties, it is still possible to perform **resource estimation**
to assess what we need to implement such quantum algorithms.

In this demo, we describe how to use PennyLane's resource estimation functionality to estimate the total number of logical qubits and gates required to
implement the QPE algorithm for simulating molecular Hamiltonians represented in first and second
quantization. We focus on `non-Clifford gates <https://en.wikipedia.org/wiki/Clifford_gates>`\_, which
are the most expensive to implement in a fault-tolerant setting. We also explain how to estimate the
total number of measurements needed to compute expectation values using algorithms such as VQE.

## Quantum Phase Estimation

The QPE algorithm can be used to compute the phase associated with an eigenstate of a unitary
operator. For the purpose of quantum simulation, the unitary operator $U$ can be chosen to
share eigenvectors with a molecular Hamiltonian $H,$ for example by setting
$U = e^{-iH}.$ Estimating the phase of such a unitary then permits recovering the
corresponding eigenvalue of the Hamiltonian. A conceptual QPE circuit diagram is shown below.

![](/_static/demonstration_assets/resource_estimation/qpe.png)

```
Circuit representing the quantum phase estimation algorithm.
```

For most cases of interest, this algorithm requires more qubits and longer circuit depths than what
can be implemented on existing hardware. The PennyLane functionality in the
:mod:`qp.estimator <pennylane.estimator>` module allows us to estimate the number of logical qubits
and the number of non-Clifford gates that are needed to implement the algorithm. We can estimate
these resources by simply defining system specifications and a target error for estimation. Let's
see how!

QPE cost for simulating molecules

______________________________________________________________________

We study the double low-rank Hamiltonian factorization algorithm of [^vonburg2021] and use its cost
equations as provided in APPENDIX C of [^lee2021].
This algorithm requires the one- and two-electron
`integrals <https://pennylane.ai/demos/tutorial_differentiable_HF#the-hartree-fock-method>`\_
as input. These integrals can be obtained in different ways and here we use PennyLane to compute
them. We first need to define the atomic symbols and coordinates for the given molecule. Let's use
the water molecule at its equilibrium geometry with the
`6-31g basis set <https://en.wikipedia.org/wiki/Basis_set_(chemistry)>`\_ as an example.

Then we construct a molecule object and compute the one- and two-electron
integrals in the molecular orbital basis.

We now create an instance of the :class:`~.pennylane.estimator.qpe_resources.DoubleFactorization` class

and obtain the estimated number of non-Clifford gates and logical qubits.

This estimation is for a target error that is set to the chemical accuracy, 0.0016
$\\text{Ha},$ by default. We can change the target error to a larger value which leads to a
smaller number of non-Clifford gates and logical qubits.

We can also estimate the number of non-Clifford gates with respect to the threshold error values
for discarding the negligible factors in the factorized Hamiltonian [^vonburg2021] and plot the
estimated numbers.

QPE cost for simulating periodic materials

______________________________________________________________________

For periodic materials, we estimate the cost of implementing the QPE algorithm of [^zini2023]
using Hamiltonians represented in first quantization and in a plane wave basis. We first need to
define the number of plane waves, the number of electrons, and the lattice vectors that construct
the unit cell of the periodic material. Let's use dilithium iron silicate
$\\text{Li}\_2\\text{FeSiO}_4$ as an example taken from [^delgado2022]. For this material, the
unit cell contains 156 electrons and has dimensions $9.49 \\times 10.20 \\times 11.83$ in
`atomic units <https://en.wikipedia.org/wiki/Bohr_radius>`_. We also use $10^5$ plane waves.

We now create an instance of the :class:`~.pennylane.estimator.qpe_resources.FirstQuantization` class

and obtain the estimated number of non-Clifford gates and logical qubits.

We can also plot the estimated numbers as a function of the number of plane waves for different
target errors

The algorithm uses a decomposition of the Hamiltonian as a linear combination of unitaries,

The parameter $\\lambda=\\sum_i c_i,$ which can be interpreted as the 1-norm of the
Hamiltonian, plays an important role in determining the cost of implementing the QPE
algorithm [^delgado2022]. In PennyLane, the 1-norm of the Hamiltonian can be obtained with

PennyLane allows you to get more detailed information about the cost of the algorithms as
explained in the documentation of :class:`~.pennylane.estimator.qpe_resources.FirstQuantization`
and :class:`~.pennylane.estimator.qpe_resources.DoubleFactorization` classes.

## Variational quantum eigensolver

In variational quantum algorithms such as VQE, the expectation value of an observable is
typically computed by decomposing the observable into a linear combination of Pauli words,
which are tensor products of Pauli and Identity operators. The expectation values are calculated
through linearity by measuring the expectation value for each of these terms and combining the
results. The number of qubits required for the measurement is trivially determined by
the number of qubits the observable acts on. The number of gates required to implement the
variational algorithm is determined by a circuit ansatz that is also known a priori. However,
estimating the number of circuit evaluations, i.e. the number of shots, required to achieve a
certain error in computing the expectation value is not as straightforward. Let's now use
PennyLane to estimate the number of shots needed to compute the expectation value of the water
Hamiltonian.

First, we construct the molecular Hamiltonian.

The number of measurements needed to compute $\\left \\langle H \\right \\rangle$ can be
obtained with the :func:`~.pennylane.estimator.measurement.estimate_shots` function, which requires the
Hamiltonian coefficients as input. The number of measurements required to compute
$\\left \\langle H \\right \\rangle$ with a target error set to the chemical accuracy, 0.0016
$\\text{Ha},$ is obtained as follows.

This number corresponds to the measurement process where each term in the Hamiltonian is measured
independently. The number can be reduced by using
:func:`~.pennylane.pauli.group_observables()`, which partitions the Pauli words into
groups of commuting terms that can be measured simultaneously.

It is also interesting to illustrate how the number of shots depends on the target error.

We have added a line showing the dependency of the shots to the error, as
$\\text{shots} = 1.4\\text{e}4 \\times 1/\\epsilon^2,$ for comparison. Can you draw any
interesting information form the plot?

## Conclusions

This tutorial shows how to use the resource estimation functionality in PennyLane to compute the
total number of non-Clifford gates and logical qubits required to simulate a Hamiltonian with
quantum phase estimation algorithms. The estimation can be performed for second-quantized
molecular Hamiltonians obtained with a double low-rank factorization algorithm,
and first-quantized Hamiltonians of periodic materials in the plane wave basis. We also discussed
the estimation of the total number of shots required to obtain the expectation value of an
observable using the variational quantum eigensolver algorithm. The functionality allows one to
obtain interesting results about the cost of implementing important quantum algorithms. For
instance, we estimated the costs with respect to factors such as the target error in obtaining
energies and the number of basis functions used to simulate a system. Can you think of other
interesting information that can be obtained using this PennyLane functionality?

## References

```
Vera von Burg, Guang Hao Low, Thomas Haner, Damian S. Steiger, *et al.*,
"Quantum computing enhanced computational catalysis".
`Phys. Rev. Research 3, 033055 (2021)
<https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.3.033055>`__


Joonho Lee, Dominic W. Berry, Craig Gidney, William J. Huggins, *et al.*,
"Even More Efficient Quantum Computations of Chemistry Through Tensor Hypercontraction".
`PRX Quantum 2, 030305 (2021)
<https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.2.030305>`__


Modjtaba Shokrian Zini, Alain Delgado, Roberto dos Reis, Pablo A. M. Casares,
Jonathan E. Mueller, Arne-Christian Voigt, Juan Miguel Arrazola,
"Quantum simulation of battery materials using ionic pseudopotentials".
`Quantum 7, 1049 (2023) <https://quantum-journal.org/papers/q-2023-07-10-1049>`__


Alain Delgado, Pablo A. M. Casares, Roberto dos Reis, Modjtaba Shokrian Zini, *et al.*,
"Simulating key properties of lithium-ion batteries with a fault-tolerant quantum computer".
`Phys. Rev. A 106, 032428 (2022)
<https://journals.aps.org/pra/abstract/10.1103/PhysRevA.106.032428>`__
```
