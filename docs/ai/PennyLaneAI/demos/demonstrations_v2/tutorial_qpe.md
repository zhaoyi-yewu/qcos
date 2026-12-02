<!-- 由 demo2md.py 从 tutorial_qpe/demo.py 转换 -->

We construct a uniform superposition by applying Hadamard gates followed by a :class:`~.ControlledSequence`
operation.
Finally, we perform the adjoint of :class:`~.QFT` and
return the probability of each computational basis state.

Let's run the circuit and plot the results. We use 4 estimation qubits.

Since the eigenphase cannot be represented exactly using 4 bits, there is a
distribution of possible outcomes. The peak occurs
at $\\phi = 0.0011,$ which is $0.1875$ in decimal. This is the closest value we can get with
a 4-bit representation to the exact value $0.2.$ 🎊

## Conclusion

This demo presented the "textbook" version of QPE. There are multiple variations, notably iterative QPE that
uses a single estimation qubit, as well as Bayesian versions that saturate optimal prefactors appearing in the
total cost. There are also mathematical subtleties about cost and errors that are important but out of
scope for this demo.

Finally, there is extensive work on how to implement the unitaries themselves. In quantum chemistry,
the main strategy is to encode a molecular Hamiltonian
into a unitary such that the phases are invertible functions of the Hamiltonian eigenvalues. This can be done for instance
through the mapping $U=e^{-iHt},$ which can be implemented using Hamiltonian simulation techniques. More advanced techniques employ a qubitization-based encoding. QPE can then
be used to estimate eigenvalues like ground-state energies by sampling them with respect to a distribution
induced by the input state.

## References

A.Yu.Kitaev. "Quantum measurements and the Abelian Stabilizer Problem",
`Arxiv <https://arxiv.org/abs/quant-ph/9511026>`\_\_, 1995

Stepan Fomichev et al. "Initial state preparation for quantum chemistry on quantum computers",
`Arxiv <https://arxiv.org/pdf/2310.18410.pdf>`\_\_, 2023
