<!-- 由 demo2md.py 从 tutorial_chemical_reactions/demo.py 转换 -->

Modelling chemical reactions on a quantum computer

The term "chemical reaction" is another name for the transformation of molecules – the breaking and
forming of bonds. They are characterized by an energy barrier that determines
the likelihood that a reaction takes place. The energy landscapes formed by these barriers are the
key to understanding how chemical reactions occur, at the deepest possible level.

![](/_static/demonstration_assets/vqe_bond_dissociation/reaction.png)

```
An example chemical reaction.
```

In this tutorial, you will learn how to use PennyLane to simulate chemical reactions by
constructing potential energy surfaces for molecular transformations. In the process, you will
learn how quantum computers can be used to calculate equilibrium bond lengths, activation energy
barriers, and reaction rates. As illustrative
examples, we use tools implemented in PennyLane to study diatomic bond dissociation and reactions
involving the exchange of hydrogen atoms.

## Potential Energy Surfaces

`Potential energy surfaces (PES) <https://en.wikipedia.org/wiki/Potential_energy_surface>`\_
describe the energy of molecules for different positions of
its atoms. The concept originates from the fact that the electrons are much lighter than protons
and neutrons, so they will adjust instantaneously to the new positions of the nuclei. This leads
to a separation of the nuclear and electronic parts of the Schrödinger equation, meaning we only need
to solve the electronic equation:

From this perspective arises the concept of the electronic energy of a molecule, $E(R),$
as a function of nuclear coordinates $R.$ The energy $E(R)$ is the expectation value
of the molecular Hamiltonian, $E(R)=\\langle \\Psi_0|H(R)|\\Psi_0\\rangle,$ taken
with respect to the ground state $|\\Psi_0(R)\\rangle.$ The potential energy surface is
precisely this function $E(R),$ which connects energies to different geometries of the
molecule. It gives us a visual tool to understand chemical reactions by associating
stable molecules (reactants and products) with local minima, transition states with peaks,
and by identifying the possible routes for a chemical reaction to occur.

To build the potential energy surface, we compute the energy for fixed positions of the nuclei,
and subsequently adjust the positions of the nuclei in incremental steps, computing the energies at each new configuration.
The obtained set of energies corresponds to a grid of nuclear positions and the plot of
$E(R)$ gives rise to the potential energy surface.

![](/_static/demonstration_assets/vqe_bond_dissociation/pes.png)

```
Illustration of a potential energy surface for a diatomic molecule.
```

## Bond dissociation in a Hydrogen molecule

We now construct a potential energy surface and use it to compute equilibrium bond lengths and
the bond dissociation energy. We begin with the simplest of molecules: $H_2.$
The formation or breaking of the $H-H$ bond is also the most
elementary of all reactions:

Using a minimal `basis set <https://en.wikipedia.org/wiki/STO-nG_basis_sets>`\_,
this molecular system can be described by two electrons in four
spin-orbitals. When mapped to a qubit representation, we need a total of four qubits.
The *Hartree-Fock (HF) state* is represented as $|1100\\rangle,$ where the two
lowest-energy orbitals are occupied, and the remaining two are unoccupied.

We design a quantum circuit consisting of :class:`~.pennylane.SingleExcitation` and
:class:`~.pennylane.DoubleExcitation` gates applied to the Hartree-Fock state. This circuit
will be optimized to prepare ground states for different configurations of the molecule.

To construct the potential energy surface, we vary the location of the nuclei and calculate the
energy for each resulting geometry of the molecule. We keep
an $H$ atom fixed at the origin and change only the
coordinate of the other atom in a single direction. The potential energy
surface is then a one-dimensional function depending only on the bond length, i.e., the separation
between the atoms. For each value of the bond length, we construct the corresponding
Hamiltonian, then optimize the circuit using gradient descent to obtain the ground-state energy.
We vary the bond length in the range
$0.5$ to $5.0$ `Bohrs <https://en.wikipedia.org/wiki/Bohr_radius>`\_ in steps of
$0.25$ Bohr. This covers the point where the $H-H$ bond is formed,
the equilibrium bond length, and the point where the bond is broken, which occurs when the atoms
are far away from each other.

We build the Hamiltonian using the :func:`~.pennylane.qchem.molecular_hamiltonian`
function, and use standard Pennylane techniques to optimize the circuit.

Let's plot the results 📈

This is the potential energy surface for the dissociation of a hydrogen molecule into
two hydrogen atoms. It is a numerical calculation of the same type of plot that was
illustrated in the beginning. In a diatomic molecule such as $H_2,$ it
can be used to obtain the equilibrium bond length — the distance between the two atoms that
minimizes the total electronic energy. This is simply the minimum of the curve. We can also
obtain the bond dissociation energy, which is the difference in the energy of the system when
the atoms are far apart and the energy at equilibrium. At sufficiently large separations,
the atoms no longer form a molecule, and the system is called "dissociated".

Let's use our results to compute the equilibrium bond length and the bond dissociation energy:

equilibrium energy

These estimates can be improved
by using bigger basis sets and extrapolating to the complete basis set limit [^motta2020].
The calculations are of course are subject to the grid size of interatomic
distances considered. The finer the grid size, the better the estimates.

```
Did you notice a trick we used to speed up the calculations? The converged
```

To build a potential energy surface for the hydrogen exchange, we fix the positions of the
outermost atoms, and change only the placement of the middle atom. For this circuit, we employ all
single and double excitation gates, which can be conveniently done with the
:class:`~.pennylane.templates.subroutines.AllSinglesDoubles` template. The rest of the procedure follows as before.

Once the calculation is complete, we can plot the resulting potential energy surface.

The two minima in the curve represent the energy of the reactants and products. The
transition state is represented by the local maximum. These are the configurations illustrated in
the animation above.

The reaction rate constant ($k$) has an exponential dependence on the activation energy
barrier, as shown in the `Arrhenius equation <https://en.wikipedia.org/wiki/Arrhenius_equation>`\_ (Arrr! 🏴‍☠️):

where $k_B$ is the Boltzmann constant, $T$ is the temperature, and $A$ is a
pre-exponential factor that can be determined empirically for each reaction. Crucially, the rate at which
a chemical reaction occurs depends exponentially on the activation energy computed from the PES — this is a good reminder of the importance
of performing highly-accurate calculations in quantum chemistry!

For example, let's calculate the ratio of reaction rates when the temperature is doubled. We have

We choose $T=300$ Kelvin, which is essentially room temperature. This makes doubling the
temperature roughly equivalent to the temperature inside a pizza oven. We have

convert to joules

Doubling the temperature can increase the rate by a factor of almost two million! For a similar
reason, changing the activation energy can lead to drastic changes in the reaction rates,
which means we have to be careful to compute it very accurately.

## Conclusion

We can learn how atoms combine to form different molecules by performing experiments; this is
the approach many of us learn as children by playing with chemistry sets. However, a deeper
quantitative understanding of chemical reactions can be achieved by performing theoretical
simulations of the mechanisms for forming and breaking bonds. This tutorial described how
simple chemical reactions can be simulated using quantum algorithms that reconstruct
potential energy surfaces, allowing us to identify reactants and products as minima of the
energy, and transition states as local maxima. These results can then be used to calculate
activation energies and reaction rates. The goal (and challenge!) for quantum computing is to
improve both hardware and algorithms to reach the regime where providing accurate simulations
becomes intractable for existing methods. If successful, this quest will
allow us to understand the properties of quantum systems in ways that have so far been out of
reach.

## References

Mario Motta, Tanvi Gujarati, and Julia Rice, `"A Tale of Colliding Electrons: Boosting the    Accuracy of Chemical Simulations on Quantum Computers" (2020).    <https://medium.com/qiskit/a-tale-of-colliding-electrons-boosting-the-accuracy-of-chemical    -simulations-on-quantum-computers-50a4b4ee5c64>`\_\_
