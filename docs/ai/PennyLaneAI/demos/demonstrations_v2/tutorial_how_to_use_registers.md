<!-- 由 demo2md.py 从 tutorial_how_to_use_registers/demo.py 转换 -->

## How to create a wire register

The way to construct a wire register is simple --- just use :func:`~.pennylane.registers`. We need to
pass a dictionary where the keys are the register names and the values are the number of
wires in each register:

The output is a dictionary where the keys are the names of the registers and the
values are :class:`~.pennylane.wires.Wires` instances.

You can also pass in a dictionary that has nested dictionaries as its values.

Note that :func:`~.pennylane.registers` flattens any nested dictionaries, and the order of the
elements is based on the order of appearance and the level of nestedness. For more details on ordering, refer
to the documentation for :func:`~pennylane.registers`.

Accessing a particular register is the same as accessing any element in a dictionary…

…and you can access a specific wire index via its index in a register.

You can also combine registers using set operations. Here, we use the pipe operator `|` to
perform the union operation on the `alice` register and the `charlie` register.

For more details on what set operations are supported, refer to the documentation of
:class:`~.pennylane.wires.Wires`.

## A simple example

In this example, we demonstrate how one can implement the swap test with registers.
The `swap test <https://en.wikipedia.org/wiki/Swap_test>`\_
is an algorithm that calculates the squared inner
product of two input states. It requires one auxiliary qubit and takes two input states $|\\psi\\rangle$
and $|\\phi\\rangle.$ We can think of these components as three registers. Suppose states
$|\\psi\\rangle$ and $|\\phi\\rangle$ are each represented with 3 wires. In PennyLane
code, that would be:

## An advanced example

Using registers can greatly streamline the process of modifying a workflow
by simplifying wire management. In this example, we use [quantum phase estimation (QPE)](demos/tutorial_qpe) to
calculate the eigenvalues of a Hamiltonian.
Generally, QPE is described with two sets of registers. One register is known as the
"estimation" or "measurement" register, and the other is the state register where we apply our
unitary operators $U.$ We can define these registers in PennyLane code:

To build our unitary operator $U,$ there are a variety of options. We can opt to use a
straight-forward block encoding, or choose to use a subroutine like qubitization. Let's opt for
:class:`~.pennylane.Qubitization`, which means we have to define another preparation register.
Our registers now look like this:

Finally, let's define our Hamiltonian. We'll use the `transverse-field Ising model <https://pennylane.ai/datasets/qspin/transverse-field-ising-model>`\_ from
`PennyLane Datasets <https://pennylane.ai/datasets/>`\_,
but feel free to try this with any other Hamiltonian.

For QPE to work, we need to initialize the "state" register with an initial state that has good
overlap with the eigenstate we want the eigenvalue of.

With this, we can now define our QPE circuit:

We'll run our circuit and do some post-processing to get the energy eigenvalue:

Changing the number of wires in your estimation register is very easy with registers.
The complexity of wire management only gets more difficult
as you start working with more and more registers. As you start building bigger and more complex
algorithms, this can quickly become a serious issue!

## Conclusion

In this demo, we showed how to construct wire registers and use them to implement quantum
algorithms. Wire registers provide an elegant way of organizing and managing wires. Often,
algorithms are described as acting upon registers and sub-registers; using wire registers
can greatly streamline the implementation from theory to code.
