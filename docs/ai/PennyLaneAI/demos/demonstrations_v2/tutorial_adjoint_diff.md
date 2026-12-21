<!-- 由 demo2md.py 从 tutorial_adjoint_diff/demo.py 转换 -->

Adjoint Differentiation

`Classical automatic differentiation <https://en.wikipedia.org/wiki/Automatic_differentiation#The_chain_rule,_forward_and_reverse_accumulation>`\_\_
has two methods of calculation: forward and reverse.
The optimal choice of method depends on the structure of the problem; is the function
many-to-one or one-to-many? We use the properties of the problem to optimize how we
calculate derivatives.

Most methods for calculating the derivatives of quantum circuits are either direct applications
of classical gradient methods to quantum simulations, or quantum hardware methods like parameter-shift
where we can only extract restricted pieces of information.

Adjoint differentiation straddles these two strategies, taking benefits from each.
On simulators, we can examine and modify the state vector at any point. At the same time, we know our
quantum circuit holds specific properties not present in an arbitrary classical computation.

Quantum circuits only involve:

1. initialization,

1. application of unitary operators,

1. measurement, such as estimating an expectation value of a Hermitian operator,

Since all our operators are unitary, we can easily "undo" or "erase" them by applying their adjoint:

The **adjoint differentiation method** takes advantage of the ability to erase, creating a time- and
memory-efficient method for computing quantum gradients on state vector simulators. Tyson Jones and Julien Gacon describe this
algorithm in their paper
`"Efficient calculation of gradients in classical simulations of variational quantum algorithms" <https://arxiv.org/abs/2009.02823>`\_\_ .

In this demo, you will learn how adjoint differentiation works and how to request it
for your PennyLane QNode. We will also look at the performance benefits.

## Time for some code

So how does it work? Instead of jumping straight to the algorithm, let's explore the above equations
and their implementation in a bit more detail.

To start, we import PennyLane and Jax's numpy:

We also need a circuit to simulate:

The fast c++ simulator device `"lightning.qubit"` also supports adjoint differentiation,
but here we want to quickly prototype a minimal version to illustrate how the algorithm works.
We recommend performing
adjoint differentiation on `"lightning.qubit"` for substantial performance increases.

We will use the `circuit` QNode just for comparison purposes. Throughout this
demo, we will instead use a list of its operations `ops` and a single observable `M`.

We will be using internal functions to manipulate the nuts and bolts of a statevector
simulation.

Internally, the statevector simulation uses a 2x2x2x... array to represent the state, whereas
the result of a measurement `qp.state()` flattens this internal representation. Each dimension
in the statevector corresponds to a different qubit.

The internal functions `create_initial_state` and `apply_operation`
make additional assumptions about their inputs, and will fail or give incorrect results
if those assumptions are not met. To work with these simulation tools, all operations should provide
a matrix, and all wires must be correspond to dimensions of the statevector. This means all wires must already
be integers starting from `0`, and not exceed the number of dimensions in the state vector.

We can think of the expectation $\\langle M \\rangle$ as an inner product between a bra and a ket:

where

We could have attached $M,$ a Hermitian observable ($M^{\\dagger}=M$), to either the
bra or the ket, but attaching it to the bra side will be useful later.

Using the `state` calculated above, we can create these $|b\\rangle$ and $|k\\rangle$
vectors.

Now we use `np.vdot` to take their inner product. `np.vdot` sums over all dimensions
and takes the complex conjugate of the first input.

We got the same result via both methods! This validates our use of `vdot` and
device methods.

But the dividing line between what makes the "bra" and "ket" vector is actually
fairly arbitrary. We can divide the two vectors at any point from one $\\langle 0 |$
to the other $|0\\rangle.$ For example, we could have used

and gotten the exact same results. Here, the subscript $n$ is used to indicate that $U_n$
was moved to the bra side of the expression. Let's calculate that instead:

Same answer!

We can calculate this in a more efficient way if we already have the
initial `state` $| \\Psi \\rangle.$ To shift the splitting point, we don't
have to recalculate everything from scratch. We just remove the operation from
the ket and add it to the bra:

For the ket vector, you can think of $U_n^{\\dagger}$ as "eating" its
corresponding unitary from the vector, erasing it from the list of operations.

Of course, we actually work with the conjugate transpose of $\\langle b_n |,$

Once we write it in this form, we see that the adjoint of the operation $U_n^{\\dagger}$
operates on both $|k_n\\rangle$ and $|b_n\\rangle$ to move the splitting point right.

Let's call this the "version 2" method.

Much simpler!

We can easily iterate over all the operations to show that the same result occurs
no matter where you split the operations:

Rewritten, we have our iteration formulas

For each iteration, we move an operation from the ket side to the bra side.
We start near the center at $U_n$ and reverse through the operations list until we reach $U_0.$

## Finally to Derivatives!

We showed how to calculate the same thing a bunch of different ways. Why is this useful?
Wherever we cut, we can stick additional things in the middle. What are we sticking in the middle?
The derivative of a gate.

For simplicity's sake, assume each unitary operation $U_i$ is a function of a single
parameter $\\theta_i.$ For non-parametrized gates like CNOT, we say its derivative is zero.
We can also generalize the algorithm to multi-parameter gates, but we leave those out for now.

Remember that each parameter occurs twice in $\\langle M \\rangle:$ once in the bra and once in
the ket. Therefore, we use the product rule to take the derivative with respect to both locations:

$$
\\frac{\\partial \\langle M \\rangle}{\\partial \\theta_i} =
\\langle 0 | U_1^{\\dagger} \\dots \\frac{\\text{d} U_i^{\\dagger}}{\\text{d} \\theta_i} \\dots M \\dots U_i \\dots U_1 | 0\\rangle.

```
+ \langle 0 | U_1^{\dagger} \dots U_i^{\dagger} \dots M \dots \frac{\text{d} U_i}{\text{d} \theta_i}  \dots U_1 |0\rangle
```

$$

We can now notice that those two components are complex conjugates of each other, so we can
further simplify. Note that each term is not an expectation value of a Hermitian observable,
and therefore not guaranteed to be real.
When we add them together, the imaginary part cancels out, and we obtain twice the
value of the real part:

$$
= 2 \\cdot \\text{Re}\\left( \\langle 0 | U_1^{\\dagger} \\dots U_i^{\\dagger} \\dots M \\dots \\frac{\\text{d} U_i}{\\text{d} \\theta_i} \\dots U_1 |0\\rangle \\right).
$$

We can take that formula and break it into its "bra" and "ket" halves for a derivative at the $i$ th position:

$$
\\frac{\\partial \\langle M \\rangle }{\\partial \\theta_i } =
2 \\text{Re} \\left( \\langle b_i | \\frac{\\text{d} U_i }{\\text{d} \\theta_i} | k_i \\rangle \\right)
$$

where

Notice that $U_i$ does not appear in either the bra or the ket in the above equations.
These formulas differ from the ones we used when just calculating the expectation value.
For the actual derivative calculation, we use a temporary version of the bra,

and use these to get the derivative

$$
\\frac{\\partial \\langle M \\rangle}{\\partial \\theta_i} = 2 \\text{Re}\\left( \\langle b_i | \\tilde{k}\_i \\rangle \\right).
$$

Both the bra and the ket can be calculated recursively:

We can iterate through the operations starting at $n$ and ending at $1.$

We do have to calculate initial state first, the "forward" pass:

Once we have that, we only have about the same amount of work to calculate all the derivatives,
instead of quadratically more work.

Derivative of an Operator
^^^^^^^^^^^^^^^^^^^^^^^^^

One final thing before we get back to coding: how do we get the derivative of an operator?

Most parametrized gates can be represented in terms of Pauli Rotations, which can be written as

for a Pauli matrix $\\hat{G}$, a constant $c,$ and the parameter $\\theta.$
Thus we can easily calculate their derivatives:

Luckily, PennyLane already has a built-in function for calculating this.

Now for calculating the full derivative using the adjoint method!

We loop over the reversed operations, just as before. But if the operation has a parameter,
we calculate its derivative and append it to a list before moving on. Since the `operation_derivative`
function spits back out a matrix instead of an operation,
we have to use :class:`~pennylane.QubitUnitary` instead to create $|\\tilde{k}\_i\\rangle.$

It matches!!!

If you want to use adjoint differentiation without having to code up your own
method that can support arbitrary circuits, you can use `diff_method="adjoint"` in PennyLane with
`"default.qubit"` or PennyLane's fast C++ simulator `"lightning.qubit"`.

## Performance

The algorithm gives us the correct answers, but is it worth using? Parameter-shift
gradients require at least two executions per parameter, so that method gets more
and more expensive with the size of the circuit, especially on simulators.
Backpropagation demonstrates decent time scaling, but requires more and more
memory as the circuit gets larger. Simulation of large circuits is already
RAM-limited, and backpropagation constrains the size of possible circuits even more.
PennyLane also achieves backpropagation derivatives from a Python simulator and interface-specific functions.
The `"lightning.qubit"` device does not support
backpropagation, so backpropagation derivatives lose the speedup from an optimized
simulator.

With adjoint differentiation on `"lightning.qubit"`, you can get the best of both worlds: fast and
memory efficient.

But how fast? The provided script [here](demos/adjoint_diff_benchmarking)
generated the following images on a mid-range laptop.
The backpropagation times were produced with the Python simulator `"default.qubit"`, while parameter-shift
and adjoint differentiation times were calculated with `"lightning.qubit"`.
The adjoint method clearly wins out for performance.

![](../_static/demonstration_assets/adjoint_diff/scaling.png)

## Conclusions

So what have we learned? Adjoint differentiation is an efficient method for differentiating
quantum circuits with state vector simulation. It scales nicely in time without
excessive memory requirements. Now that you've seen how the algorithm works, you can
better understand what is happening when you select adjoint differentiation from one
of PennyLane's simulators.

## Bibliography

Jones and Gacon. Efficient calculation of gradients in classical simulations of variational quantum algorithms.
`https://arxiv.org/abs/2009.02823 <https://arxiv.org/abs/2009.02823>`\_\_

Xiu-Zhe Luo, Jin-Guo Liu, Pan Zhang, and Lei Wang. Yao.jl: `Extensible, efficient framework for quantum algorithm design <https://quantum-journal.org/papers/q-2020-10-11-341/>`\_\_ , 2019
