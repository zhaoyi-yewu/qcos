<!-- 由 demo2md.py 从 tutorial_how_to_build_spin_hamiltonians/demo.py 转换 -->

## Hamiltonian templates

PennyLane provides a set of built-in
`functions <https://docs.pennylane.ai/en/latest/code/qp_spin.html#hamiltonian-functions>`\_\_
in the [qp.spin](pennylane:code/qp_spin) module for
constructing spin Hamiltonians with minimal input needed from the user: we only need to specify
the lattice that describes spin sites and the parameters that describe the interactions in our
system. Let’s look at some examples for the models that are currently supported in PennyLane.

Fermi–Hubbard model
^^^^^^^^^^^^^^^^^^^
The `Fermi–Hubbard model Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.fermi_hubbard.html>`\_\_
has a kinetic energy component, which is parameterized by a hopping parameter $t$, and a
potential energy component which is parameterized by the on-site interaction strength, $U$:

```
H = -t\sum_{\left< i,j \right>, \sigma} c_{i\sigma}^{\dagger}c_{j\sigma} + U\sum_{i}n_{i \uparrow} n_{i\downarrow}.
```

The terms $c^{\\dagger}, c$ are the creation and annihilation operators,
$\\left< i,j \\right>$ represents the indices of neighbouring spins, $\\sigma$ is the
spin degree of freedom, and $n\_{i \\uparrow}, n\_{i \\downarrow}$ are the number operators for
the spin-up and spin-down fermions at site $i$, denoted by $0$ and $1$
respectively. This model is often used as a simplified model to investigate superconductivity.

The Fermi–Hubbard Hamiltonian can be
constructed in PennyLane by passing the hopping and interaction parameters to the
:func:`~.pennylane.spin.fermi_hubbard` function. We also need to specify the shape of the lattice
that describes the positions of the spin sites. We will show an example here, and the full list of
supported lattice shapes is
provided in the :func:`~.pennylane.spin.generate_lattice` documentation.

We can also define the
number of lattice cells we would like to include in our Hamiltonian as a list of integers for
$x, y, z$ directions, depending on the lattice shape. Here we generate the Fermi–Hubbard
Hamiltonian on a `square` lattice of shape $2 \\times 2$. The `square` lattice is
constructed from unit cells that contain only one site such that we will have
$2 \\times 2 = 4$ sites in total. We will provide more details on constructing lattices in
the following sections.

Let's also visualize the square lattice we created. To do that, we need to
create a simple plotting function, as well as the helper function
:func:`~.pennylane.spin.generate_lattice`, which you will learn more about in the next sections.

We currently support the following in-built lattice shapes: `chain`, `square`,
`rectangle`, `triangle`, `honeycomb`, `kagome`, `lieb`, `cubic`, `bcc`, `fcc`
and `diamond`. More details are provided
`here <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.generate_lattice.html>`\_\_.

Heisenberg model
^^^^^^^^^^^^^^^^
The `Heisenberg model Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.heisenberg.html>`\_\_
is defined as

```
H = J\sum_{ < i, j >}(\sigma_i ^ x\sigma_j ^ x + \sigma_i ^ y\sigma_j ^ y + \sigma_i ^ z\sigma_j ^ z),
```

where $J$ is the coupling constant and $\\sigma$ is a Pauli operator. The Hamiltonian
can be constructed on a `triangle` lattice as follows.

Transverse-field Ising model
^^^^^^^^^^^^^^^^^^^^^^^^^^^^
The `transverse-field Ising model (TFIM) Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.transverse_ising.html>`\_\_
is defined as

```
H = -J \sum_{<i,j>} \sigma_i^{z} \sigma_j^{z} - h\sum_{i} \sigma_{i}^{x},
```

where $J$ is the coupling constant, $h$ is the strength of the transverse magnetic
field and $\\sigma$ is a Pauli operator. The Hamiltonian can be constructed on the
`honeycomb` lattice as follows.

Kitaev's honeycomb model
^^^^^^^^^^^^^^^^^^^^^^^^
The `Kitaev honeycomb model Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.kitaev.html>`\_\_
is defined on the honeycomb lattice, as

```
H = K_X \sum_{\langle i,j \rangle \in X}\sigma_i^x\sigma_j^x +
\:\: K_Y \sum_{\langle i,j \rangle \in Y}\sigma_i^y\sigma_j^y +
\:\: K_Z \sum_{\langle i,j \rangle \in Z}\sigma_i^z\sigma_j^z,
```

where $\\sigma$ is a Pauli operator and the parameters $K_X$, $K_Y$, $K_Z$
are the coupling constants in each direction. The Hamiltonian can be constructed as follows.

Haldane model
^^^^^^^^^^^^^
The `Haldane model Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.haldane.html>`\_\_
is defined as

```
H = - t^{1} \sum_{\langle i,j \rangle, \sigma}
    c_{i\sigma}^\dagger c_{j\sigma}
    - t^{2} \sum_{\langle\langle i,j \rangle\rangle, \sigma}
    \left( e^{i\phi} c_{i\sigma}^\dagger c_{j\sigma} + e^{-i\phi} c_{j\sigma}^\dagger c_{i\sigma} \right),
```

where $t^{1}$ is the hopping amplitude between neighbouring sites
$\\langle i,j \\rangle$, $t^{2}$ is the hopping amplitude between next-nearest neighbour
sites $\\langle \\langle i,j \\rangle \\rangle$, $\\phi$ is the phase factor that breaks
time-reversal symmetry in the system, and $\\sigma$ is the spin degree of freedom. This
function assumes two fermions with opposite spins on each lattice site. The Hamiltonian can be
constructed on the `kagome` lattice using the following code.

Emery model
^^^^^^^^^^^
The `Emery model Hamiltonian <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.emery.html>`\_\_
is defined as

```
H = - t \sum_{\langle i,j \rangle, \sigma} c_{i\sigma}^{\dagger}c_{j\sigma}
    + U \sum_{i} n_{i \uparrow} n_{i\downarrow} + V \sum_{<i,j>} (n_{i \uparrow} +
    n_{i \downarrow})(n_{j \uparrow} + n_{j \downarrow})\ ,
```

where $t$ is the hopping term representing the kinetic energy of electrons,
$U$ is the on-site Coulomb interaction representing the repulsion between electrons,
$V$ is the intersite coupling,
$\\sigma$ is the spin degree of freedom, and $n\_{k \\uparrow}$, $n\_{k \\downarrow}$
are number operators for spin-up and spin-down fermions at site $k$. This function assumes
two fermions with opposite spins on each lattice site. The Hamiltonian can be
constructed on the `lieb` lattice as follows.

## Building Hamiltonians manually

The Hamiltonian template functions are great and simple tools for someone who just wants to build
a Hamiltonian quickly. PennyLane also offers tools for building customized Hamiltonians. Let’s learn
how to use these tools by constructing the Hamiltonian for the
`transverse-field Ising model <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.transverse_ising.html>`\_\_
on a two-dimensional lattice.

The Hamiltonian is represented as:

```
H =  -J \sum_{\left< i,j \right>} \sigma_i^{z} \sigma_j^{z} - h\sum_{i} \sigma_{i}^{x},
```

where $J$ is the coupling defined for the Hamiltonian, $h$ is the strength of
transverse magnetic field, and $\\left< i,j \\right>$ represents the indices of neighbouring
spins.

Our approach for doing this is to construct a lattice that represents the spin sites and their
connectivity. This is done by using the :class:`~.pennylane.spin.Lattice` class, which can be
constructed either by calling the helper function :func:`~.pennylane.spin.generate_lattice` or by
manually constructing the object. Let's see examples of both methods. First we use
:func:`~.pennylane.spin.generate_lattice` to construct a square lattice containing
$3 \\times 3 = 9$ cells. Because each cell of the `square` lattice contains only one
site, we get $9$ sites in total, which are all connected to their nearest neighbor.

To visualize this lattice, we use the plotting function we created before.

Now, we construct a lattice manually by explicitly defining the positions of the sites in a
unit cell, the primitive translation vectors defining the lattice and the number of cells in each
direction [^ashcroft]. Recall that a unit cell is the smallest repeating unit of a lattice.

Let's create a square-octagon [^jovanovic] lattice manually. Our lattice
can be constructed in a two-dimensional Cartesian coordinate system with two primitive
translation vectors defined as unit vectors along the $x$ and $y$ directions, and four
lattice point located inside the unit cell. We also assume that the lattice has three unit cells
along each direction.

Constructing the lattice manually is more flexible, while :func:`~.pennylane.spin.generate_lattice`
only works for some
`predefined lattice shapes <https://docs.pennylane.ai/en/latest/code/api/pennylane.spin.generate_lattice.html#lattice-details>`\_\_.

Now that we have the lattice, we can use its attributes, e.g., edges and vertices, to construct
our transverse-field Ising model Hamiltonian. For instance, we can access the number of sites
with `lattice.n_sites` and the indices that define each edge with `lattice.edges_indices`. For
the full list of attributes, please see the documentation of the :class:`~.pennylane.spin.Lattice`
class. We also need to define the coupling, $J$, and onsite parameters of the
Hamiltonian, $h$.

In this example, we just used the built-in attributes of our custom lattice without further
customising them. The lattice can be constructed in a more flexible way that allows us to build
fully general spin Hamiltonians. Let's look at an example.

## Building anisotropic Hamiltonians

Now we work on a more complicated Hamiltonian. We construct the anisotropic square-trigonal
[^jovanovic] model, where the coupling parameters
depend on the orientation of the bonds. We can construct the Hamiltonian by building the
lattice manually and adding custom edges between the nodes. For instance, to define a custom
`XX` edge with the coupling constant $0.5$ between nodes 0 and 1, we use the following.

Let's now build our Hamiltonian. We first define the unit cell by specifying the positions of the
nodes and the translation vectors and then define the number of unit cells in each
direction [^jovanovic].

Let's plot the lattice to see what it looks like.

Now we add custom edges to the lattice. In our example, we define four types of custom
edges: the first type is the one that connects node 0 to 1, the second type is defined to connect
node 0 to 2, and the third and fourth types connect node 1 to 3 and 2 to 3, respectively. Note that
this is an arbitrary selection. You can define any type of custom edge you would like.

Let's print the lattice edges and check that our custom edge types are set correctly.

You can compare these edges with the lattice plotted above and verify the correct translation of
the edges over the entire lattice sites.

Now we pass the lattice object to the :func:`~.pennylane.spin.spin_hamiltonian` function, which is
a helper function that constructs a Hamiltonian from a lattice object.

Alternatively, you can build the Hamiltonian manually by looping over the custom edges
to build the Hamiltonian.

You can see that it is easy and intuitive to construct this anisotropic Hamiltonian with the tools
available in the [qp.spin](pennylane:code/qp_spin) module. You can
use these tools to construct custom Hamiltonians for other interesting systems.

## Conclusion

The [qp.spin module](pennylane:code/qp_spin) in PennyLane provides
a set of powerful tools for constructing spin Hamiltonians.
Here we learned how to use these tools to construct predefined Hamiltonian templates such as the
Fermi–Hubbard Hamiltonian. This can be done with our built-in functions that currently support
several commonly used spin models and a variety of lattice shapes. More importantly, PennyLane
provides easy-to-use function to manually build spin Hamiltonians on customized lattice structures
with anisotropic interactions between the sites. This can be done intuitively using the
:class:`~.pennylane.spin.Lattice` object and provided helper functions. The versatility of the new
spin functionality allows you to construct any new spin Hamiltonian quickly and intuitively.

## References

```
N. W. Ashcroft, D. N. Mermin,
"Solid State Physics", Chapter 4, New York: Saunders College Publishing, 1976.


D. Jovanovic, R. Gajic, K. Hingerl,
"Refraction and band isotropy in 2D square-like Archimedean photonic crystal lattices",
Opt. Express 16, 4048, 2008.
```
