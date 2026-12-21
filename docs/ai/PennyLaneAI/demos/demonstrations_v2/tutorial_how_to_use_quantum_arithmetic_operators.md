<!-- 由 demo2md.py 从 tutorial_how_to_use_quantum_arithmetic_operators/demo.py 转换 -->

How to use quantum arithmetic operators

Classical computers handle arithmetic operations like addition, subtraction, multiplication, and exponentiation with ease.
For instance, you can multiply large numbers on your phone in milliseconds!
`Quantum computers <https://pennylane.ai/qml/what-is-quantum-computing/>`\_\_ can handle these operations too, but their true value lies beyond basic calculations.

Quantum arithmetic plays a crucial role in more advanced quantum algorithms,
serving as fundamental building blocks in their design and execution. For example:

1. In `Shor's algorithm <https://pennylane.ai/codebook/10-shors-algorithm/>`\_\_ quantum arithmetic is crucial for performing modular exponentiation [^shor_exp].

1. [Grover's algorithm](demos/tutorial_grovers_algorithm) might need to use quantum arithmetic to construct oracles, as shown in [this related demo](demos/tutorial_qft_arithmetics).

1. Loading data or preparing initial states on a quantum computer often requires several quantum arithmetic operations [^sanders].

With PennyLane, you will see how easy it is to build quantum arithmetic operations as subroutines for your algorithms.
Knowing your way around these operators could be just the thing to streamline your algorithm design!

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/OGthumbnail_how_to_use_quantum_arithmetic_operators.png)

## In-place and out-place arithmetic operations

Let's begin by defining the terms *in-place* and *out-place* in the context of arithmetic operators.
In-place operators, like the :class:`~.pennylane.Adder` and :class:`~.pennylane.Multiplier`, directly modify the original quantum state by updating a
specific register's state. In contrast, out-place operators, such as the :class:`~.pennylane.OutAdder` and :class:`~.pennylane.OutMultiplier`,
combine multiple states and store the result in a new register, leaving the original states unchanged. Both kinds of operators are
illustrated in the following figure.

![](../_static/demonstration_assets/how_to_use_quantum_arithmetic_operators/in_outplace.png)

In quantum computing, all arithmetic operations are inherently `modular <https://en.wikipedia.org/wiki/Modular_arithmetic>`\_.
The default behavior in PennyLane is to perform operations modulo $2^n$,
where $n$ is the number of wires in the register. For example, if $n=6$, we have $(32 + 43) = 75 = 11 \\mod 64$, (since $2^6 = 64$).
That means that quantum registers of $n$ wires can represent numbers up to $2^n$.
However, users can specify a custom value smaller than this default. It's important to keep this modular behavior
in mind when working with quantum arithmetic, as using
too few qubits in a quantum register could lead to overflow issues. We will come back to this point later.

Addition operators

```

There are two addition operators in PennyLane: :class:`~.pennylane.Adder` and :class:`~.pennylane.OutAdder`.

The :class:`~.pennylane.Adder` operator performs an in-place operation, adding an integer value $k$ to the state of the wires $|x \rangle$. It is defined as:


   \text{Adder}(k) |x \rangle = | x+k \rangle.

On the other hand, the :class:`~.pennylane.OutAdder` operator performs an out-place operation, where the states of two 
wires, $|x \rangle$ and $|y \rangle$, are 
added together and the result is stored in a third register:


   \text{OutAdder} |x \rangle |y \rangle |0 \rangle = |x \rangle |y \rangle |x + y \rangle.

To implement these operators in PennyLane, the first step is to define the [registers of wires](demos/tutorial_how_to_use_registers)
we will work with. We define wires for input registers, the output register, and also additional ``work_wires`` that will be important when we later discuss the :class:`~.pennylane.Multiplier` operator.

Now, we write a circuit to prepare the state $|x \rangle|y \rangle|0 \rangle$, which will be needed for the out-place
operation, where we initialize specific values to $x$ and $y$. Note that in this example we use computational basis states, but
you could introduce any quantum state as input.

Since the arithmetic operations are deterministic, a single shot is enough to sample 
from the circuit and extract the expected state in the output register.
Next, for understandability, we will use an auxiliary function that will 
take one sample from the circuit and return the associated decimal number.

In this example we are setting $x=1$ and $y=4$ and checking that the results are as expected.

Now we can implement an example for the :class:`~.pennylane.Adder` operator. We will add the integer $5$ to the ``wires["x"]`` register
that stores the state $|x \rangle=|1 \rangle$.

We obtained the result $5+1=6$, as expected. At this point, it's worth taking a moment to look
at the decomposition of the circuit into quantum gates and operators.

From the :class:`~.pennylane.Adder` circuit we can see that the addition is performed 
in the Fourier basis. This includes a quantum Fourier transformation (QFT) followed by rotations to perform the addition, and 
concludes with an inverse QFT transformation. A more detailed explanation on the decomposition of arithmetic operators can be found in
[the PennyLane Demo on quantum arithmetic with the QFT](demos/tutorial_qft_arithmetics). 

Now, let's see an example for the :class:`~.pennylane.OutAdder` operator to add the states 
$|x \rangle$ and $|y \rangle$ to the output register.

We obtained the result $2+3=5$, as expected.

Multiplication  operators
```

There are two multiplication operators in PennyLane: the :class:`~.pennylane.Multiplier` and the :class:`~.pennylane.OutMultiplier`.
The class :class:`~.pennylane.Multiplier` performs an in-place operation, multiplying the state of the wires $|x \\rangle$ by an integer $k$. It is defined as:

\\text{Multiplier}(k) |x \\rangle = | kx \\rangle.

The :class:`~.pennylane.OutMultiplier` performs an out-place operation, where the states of two
registers, $|x \\rangle$ and $|y \\rangle$,
are multiplied together and the result is stored in a third register:

\\text{OutMultiplier} |x \\rangle |y \\rangle |0 \\rangle = |x \\rangle |y \\rangle |xy \\rangle.

We proceed to implement these operators in PennyLane. First, let's see an example for the
:class:`~.pennylane.Multiplier` operator. We will multiply the state $|x \\rangle=|2 \\rangle$ by
the integer $k=3$:

We got the expected result of $3 \\cdot 2 = 6$.

Now, let's look at an example using the :class:`~.pennylane.OutMultiplier` operator to multiply the states $|x \\rangle$ and
$|y \\rangle$, storing the result in the output register.

Nice! Modular subtraction and division can also be implemented as the inverses of addition and
multiplication, respectively. The inverse of a quantum circuit can be implemented with the
:func:`~.pennylane.adjoint` operator. Let's see an example of modular subtraction.

As predicted, this gives us $6-3=3$.

## Implementing a polynomial on a quantum computer

Now that you are familiar with these operations, let's take it a step further and see how we can use them for something more complicated.
We will explore how to implement a polynomial function on a quantum computer using basic arithmetic.
In particular, we will use $f(x,y)= 4 + 3xy + 5 x+ 3 y$ as an example, where the variables $x$ and
$y$ are integer values. Therefore, the operator we want to build is:

U|x\\rangle |y\\rangle |0\\rangle = |x\\rangle |y\\rangle |4 + 3xy + 5x + 3y\\rangle.

We will show how to implement this circuit in two different ways: first, by concatenating simple modular arithmetic operators,
and finally, using the :class:`~.pennylane.OutPoly` operator.

Concatenating arithmetic operations

```
Let's start by defining the arithmetic operations to apply the function $f(x,y) = 4 + 3xy + 5x + 3y$ into a quantum state.

First, we need to define a function that will add the term $3xy$ to the output register. We will use
the :class:`~.pennylane.Multiplier` and :class:`~.pennylane.OutMultiplier` operators for this. Also, we will employ the
adjoint function to undo certain multiplications, since $U$ does not modify the input registers.

Then we need to add the term $5x + 3y$ to the output register, which can be done by using the
:class:`~.pennylane.Multiplier` and :class:`~.pennylane.OutAdder` operators.

Now we can combine all these circuits to implement the transformation by the polynomial  $f(x,y)= 4 + 3xy + 5 x+ 3 y$.

Cool, we get the correct result, $f(1,4)=33$.

At this point, it's interesting to consider what would happen if we had chosen a smaller number of wires for the output.
For instance, if we had selected one wire fewer, we would have obtained the result $33 \mod 2^5 = 1$.

With one fewer wire, we get $1$, just like we predicted. Remember, we are working with modular arithmetic!

Using the OutPoly function
```

There is a more direct method to apply polynomial transformations in PennyLane:
using :class:`~.pennylane.OutPoly`.
This operator automatically takes care of all the arithmetic under the hood.
Let's check out how to apply a function like $f(x, y)$ using :class:`~.pennylane.OutPoly`.

We will start by explicitly defining our function.

Now, we create a quantum circuit using :class:`~.pennylane.OutPoly`.

You can decide, depending on the problem you are tackling, whether to go for the versatility
of defining your own arithmetic operations or the convenience of using the :class:`~.pennylane.OutPoly` function.
