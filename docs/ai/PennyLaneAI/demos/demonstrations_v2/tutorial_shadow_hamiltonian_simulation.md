<!-- 由 demo2md.py 从 tutorial_shadow_hamiltonian_simulation/demo.py 转换 -->

We evolved a $2^n = 2$ dimensional quantum state and performed $3$ independent (non-commuting) measurements.

In shadow Hamiltonian simulation, we encode $4$ expectation values in a $2^2 = 4$-dimensional
quantum state, i.e., $n_S = 2.$

For this specific example, the number of operators is larger than the number of qubits, leading to a shadow system that
is larger than the original system. This may or may not be a clever choice, but the point here is just to illustrate
the conceptual difference between both approaches. The authors in [^SommaShadow] show various examples where
the resulting shadow system is significantly smaller than the original system. It should also be noted that having a smaller shadow system may not
always be its sole purpose, as there are conceptually new avenues one can explore with shadow Hamiltonian simulation, such
as sampling from the distribution $p_m = |\\langle O_m \\rangle |^2.$

Let us first construct the initial shadow state $\\boldsymbol{O}(t=0)$ by computing
$\\langle O_m \\rangle\_{t=0} = \\text{tr}\\left(O_m |\\psi(0)\\rangle \\langle \\psi(0)| \\right)$
with $|\\psi(0)\\rangle = |0\\rangle.$
The `pauli_rep` attribute of PennyLane operators returns a :class:`~.pennylane.pauli.PauliSentence` instance and lets us efficiently
compute the trace, where we use the trick that $|0 \\rangle \\langle 0| = (I + Z)/2.$

There are a variety of methods to encode this vector in a qubit basis, but we will just be using
:class:`~.pennylane.StatePrep` later.

We now go on to construct the shadow Hamiltonian $H_S$ by computing the elements
$(H_S)_{m m'} = \\frac{\\text{tr}\\left( O_{m'} [H, O_m] \\right)}{|| O\_{m'} ||^2},$ and
we again make use of the :meth:`~.pennylane.pauli.PauliSentence.trace` method.

In order for the shadow evolution to be unitary and implementable on a quantum computer,
we need $H_S$ to be Hermitian.

Knowing that, we can write the formal solution to the shadow Schrödinger equation as

Up to this point, this is equivalent to [g-sim](demos/tutorial_liesim) if we were doing classical simulation.
Now, the main novelty for shadow Hamiltonian simulation is to perform this on a quantum computer by encoding the
expectation values of $\\langle O_m \\rangle$ in the amplitude of a quantum state, and to translate $H_S$
accordingly.

This can be done by decomposing the numerical matrix $H_S$ into Pauli operators, which can, in turn,
be implemented on a quantum computer.

Using all these ingredients, we now are able to formulate the shadow Hamiltonian simulation as a quantum algorithm.
For the amplitude encoding, we need to make sure that the state is normalized. We use that normalization factor to then
later retrieve the correct result.

We see that the results of both approaches match.

The first result is coming from three independent measurements on a quantum computer after evolution with system Hamiltonian $H.$
This is conceptually very different from the second result where
$\\boldsymbol{O}$ is encoded in the state of the shadow system (note the `qp.state()` return), which we evolved according to $H_S.$

In the first case, the measurement is directly obtained, however,
in the shadow Hamiltonian simulation, we need to access the amplitudes of the underlying state.
This can be done naively with state tomography, but in instances where we know
that $\\langle O_m \\rangle \\geq 0,$ we can just sample bitstrings according to
$p_m = |\\langle O_m\\rangle|^2.$ The ability to sample from such a distribution
$p_m = |\\langle O_m\\rangle|^2$ is a unique and new feature to shadow Hamiltonian simulation.

We should also note that we made use of the abstract quantum sub-routines :func:`~.pennylane.evolve` and :class:`~.pennylane.StatePrep`, which each warrant their
specific implementation. For example, :class:`~.pennylane.StatePrep` can be realized by :class:`~MottonenStatePreparation` and :func:`~.pennylane.evolve` can be realized
by :class:`TrotterProduct`, though that is not be the focus of this demo.

## References

```
Rolando D. Somma, Robbie King, Robin Kothari, Thomas O'Brien, Ryan Babbush
"Shadow Hamiltonian Simulation"
`arXiv:2407.21775 <https://arxiv.org/abs/2407.21775>`__, 2024.


Rolando D. Somma
"Quantum Computation, Complexity, and Many-Body Physics"
`arXiv:quant-ph/0512209 <https://arxiv.org/abs/quant-ph/0512209>`__, 2005.


Rolando Somma, Howard Barnum, Gerardo Ortiz, Emanuel Knill
"Efficient solvability of Hamiltonians and limits on the power of some quantum computational models"
`arXiv:quant-ph/0601030 <https://arxiv.org/abs/quant-ph/0601030>`__, 2006.


Victor Galitski
"Quantum-to-Classical Correspondence and Hubbard-Stratonovich Dynamical Systems, a Lie-Algebraic Approach"
`arXiv:1012.2873 <https://arxiv.org/abs/1012.2873>`__, 2010.


Matthew L. Goh, Martin Larocca, Lukasz Cincio, M. Cerezo, Frédéric Sauvage
"Lie-algebraic classical simulations for variational quantum computing"
`arXiv:2308.01432 <https://arxiv.org/abs/2308.01432>`__, 2023.


Roeland Wiersema, Efekan Kökcü, Alexander F. Kemper, Bojko N. Bakalov
"Classification of dynamical Lie algebras for translation-invariant 2-local spin systems in one dimension"
`arXiv:2309.05690 <https://arxiv.org/abs/2309.05690>`__, 2023.


Gerard Aguilar, Simon Cichy, Jens Eisert, Lennart Bittel
"Full classification of Pauli Lie algebras"
`arXiv:2408.00081 <https://arxiv.org/abs/2408.00081>`__, 2024.


Ryan Babbush, Dominic W. Berry, Robin Kothari, Rolando D. Somma, Nathan Wiebe
"Exponential quantum speedup in simulating coupled classical oscillators"
`arXiv:2303.13012 <https://arxiv.org/abs/2303.13012>`__, 2023.


Alice Barthe, M. Cerezo, Andrew T. Sornborger, Martin Larocca, Diego García-Martín
"Gate-based quantum simulation of Gaussian bosonic circuits on exponentially many modes"
`arXiv:2407.06290 <https://arxiv.org/abs/2407.06290>`__, 2024.
```
