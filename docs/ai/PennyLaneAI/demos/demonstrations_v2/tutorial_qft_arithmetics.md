<!-- 由 demo2md.py 从 tutorial_qft_arithmetics/demo.py 转换 -->

As we can see, the first qubit—the $0$-th wire—is placed on top and the rest of the qubits are
below it. However, this is not the only way we could represent numbers.
We can also represent them in different bases, such as the so-called *Fourier base*.

In this case, all the states of the basis will be represented via qubits in
the XY-plane of the Bloch sphere, each rotated by a certain
amount.

How do we know how much we must rotate each qubit to represent a certain number?
It is actually very easy! Suppose we are working with
$n$ qubits and we want to represent the number $m$ in the
Fourier basis. Then the $j$-th qubit will have the phase:

Now we can represent numbers in the Fourier basis using three qubits:

![](/_static/demonstration_assets/qft_arithmetics/3_qubits_fourier_basis.gif)

Representation of integers using the Fourier basis with three qubits

As we can see, the third qubit will rotate
$\\frac{1}{8}$ of a turn counterclockwise with each number. The next qubit
rotates $\\frac{1}{4}$ of a full turn and, finally, the first qubit rotates
half a turn for each increase in number.

## Adding a number to a register

The fact that the states encoding the numbers are now in phase gives us great
flexibility in carrying out our arithmetic operations. To see this in practice,
let’s look at the situation in which want to create an operator Sum
such that:

The procedure to implement this unitary operation is the following:

#. We convert the state from the computational basis into the Fourier basis by applying the QFT to the $\\vert m \\rangle$ state via the :class:`~pennylane.QFT` operator.

#. We rotate the $j$-th qubit by the angle $\\frac{2k\\pi}{2^{j}}$ using the $R_Z$ gate, which leads to the new phases, $\\frac{2(m + k)\\pi}{2^{j}}.$

#. We apply the QFT inverse to return to the computational basis and obtain $m+k.$

Let's see how this process would look in PennyLane.

Perfect, we have obtained $\\vert 0111 \\rangle,$ which is equivalent to the number $7$ in binary!

Note that this is a deterministic algorithm, which means that we have obtained the desired solution by executing a single shot.
On the other hand, if the result of an operation is greater than the maximum
value $2^n-1,$ we will start again from zero, that is to say, we
will calculate the sum modulo $2^n-1.$ For instance, in our three-qubit example, suppose that
we want to calculate $6+3.$ We see that we do not have
enough memory space, as $6+3 = 9 > 2^3-1.$ The result we will get will
be $9 \\pmod 8 = 1,$ or $\\vert 001 \\rangle$ in binary. Make sure to use
enough qubits to represent your solutions!
Finally, it is important to point out that it is not necessary to know how the
QFT is constructed in order to use it. By knowing the properties of the
new basis, we can use it in a simple way.

## Adding two different registers

In this previous algorithm, we had to pass to the operator the value of $k$ that we wanted to add to the starting state.
But at other times, instead of passing that value to the operator, we would like it to pull the information from another register.
That is, we are looking for a new operator $\\text{Sum}\_2$ such that

In this case, we can understand the third register (which is initially
at $0$) as a counter that will tally as many units as $m$ and
$k$ combined. The binary decomposition will
make this simple. If we have $\\vert m \\rangle = \\vert \\overline{q_0q_1q_2} \\rangle,$ we will
have to add $1$ to the counter if $q_2 = 1$ and nothing
otherwise. In general, we should add $2^{n-i-1}$ units if the $i$-th
qubit is in state $\\vert 1 \\rangle$ and 0 otherwise. As we can see, this is the same idea that is also
behind the concept of a controlled gate. Indeed, observe that we will, indeed, apply a corresponding
phase if indeed the control qubit is in the state $\\vert 1\\rangle.$
Let us now code the $\\text{Sum}\_2$ operator.

Great! We have just seen how to add a number to a counter. In the example above,
we added $3 + 7$ to get $10,$ which in binary
is $\\vert 1010 \\rangle.$

## Multiplying qubits

Following the same idea, we will see how easily we can
implement multiplication. For this purpose we'll take two arbitrary numbers $m$ and $k$
to carry out the operation. This time, we look for an operator Mul such that

To understand the multiplication process, let's work with the binary decomposition of
$k:=\\sum\_{i=0}^{n-1}2^{n-i-1}k_i$ and
$m:=\\sum\_{j=0}^{l-1}2^{l-j-1}m_j.$ In this case, the product would
be:

In other words, if $k_i = 1$ and $m_j = 1,$ we would add
$2^{n-i-1} \\cdot 2^{l-j-1}$ units to the counter, where $n$ and $l$
are the number of qubits with which we encode $m$ and $k$ respectively.
Let's code to see how it works!

Awesome! We have multiplied $7 \\cdot 3$ and, as a result, we have
$\\vert 10101 \\rangle,$ which is $21$ in binary.

## Factorization with Grover

With this, we have already gained a large repertoire of interesting
operations that we can do, but we can give the idea one more twist and
apply what we have learned in an example.

Let’s imagine now that we want just the opposite: to factor the
number $21$ as a product of two terms. Is this something we could do
using our previous reasoning? The answer is yes! We can make use of
`Grover's algorithm </qml/demos/tutorial_grovers_algorithm>`\_\_ to
amplify the states whose product is the number we
are looking for. All we would need is to construct the oracle $U,$ i.e., an
operator such that

The idea of the oracle is as simple as this:

#. use auxiliary registers to store the product,
#. check if the product state is $\\vert 10101 \\rangle$ and, in that case, change the sign,
#. execute the inverse of the circuit to clear the auxiliary qubits.
#. calculate the probabilities and see which states have been amplified.

Let's go back to PennyLane to implement this idea.

By plotting the probabilities of obtaining each basis state we see that
prime factors have been amplified! Factorization via Grover’s algorithm
does not achieve the exponential improvement that
`Shor's algorithm </codebook/shors-algorithm/shors-algorithm/>`\_\_ does, but we
can see that this construction is simple and a great example to
illustrate basic arithmetic!

I hope we can now all see that oracles are not something magical and that there
is a lot of work behind their construction! This will help us in the future to build
more complicated operators, but until then, let’s keep on learning. 🚀

## References

```
Thomas G. Draper, "Addition on a Quantum Computer". `arXiv:quant-ph/0008033 <https://arxiv.org/abs/quant-ph/0008033>`__.
```
