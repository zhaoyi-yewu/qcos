<!-- 由 demo2md.py 从 tutorial_qjit_compile_grovers_algorithm_with_catalyst/demo.py 转换 -->

`Grover's algorithm </codebook/#05-grovers-algorithm>`\_\_ is an `oracle </codebook/04-basic-quantum-algorithms/02-the-magic-8-ball/>`__-based quantum algorithm, first
proposed by Lov Grover in 1996 [^Grover1996], to solve unstructured search problems using a
`quantum computer <https://pennylane.ai/quantum-computing/>`__. For example, we could use
Grover's algorithm to search for a phone number in a randomly ordered database containing
$N$ entries and say (with high probability) that the database contains that number by
performing $O(\\sqrt{N})$ queries on the database, whereas a classical search algorithm would
require $O(N)$ queries to perform the same task.

More formally, the *unstructured search problem* is defined as a search for a string of bits in a
list containing $N$ items given an *oracle access function* $f(x).$ This function is
defined such that $f(x) = 1$ if $x$ is the bitstring we are looking for (the
*solution*), and $f(x) = 0$ otherwise. The generalized form of Grover's algorithm accepts
$M$ solutions, with $1 \\leq M \\leq N.$

In this tutorial, we will implement the generalized Grover's algorithm using `Catalyst <https://docs.pennylane.ai/projects/catalyst>`\_\_, a quantum just-in-time (QJIT) compiler framework
for PennyLane, which makes it possible to compile, optimize, and execute hybrid quantum–classical
workflows. We will also measure the performance improvement we get from using Catalyst with
respect to the native Python implementation and show that the runtime performance of circuits
compiled with Catalyst can be approximately an order of magnitude faster.

![](../_static/demo_thumbnails/opengraph_demo_thumbnails/OGthumbnail_qjit_compile_grovers_algorithm_with_catalyst.png)

We'll begin with a circuit defined using the default state-simulator device, `"default.qubit"`,
as our baseline. See the documentation in :func:`~.pennylane.device` for a list of other supported
devices. To run our performance benchmarks, we'll increase the number of qubits in our circuit to
$n = 12.$

Let's quickly confirm that Grover's algorithm correctly identified the solution states
$\\vert 0\\rangle ^{\\otimes n}$ and $\\vert 1\\rangle ^{\\otimes n}$ as the most likely
states to be measured.

It worked! We are now ready to QJIT compile our Grover's algorithm circuit.

Then, to QJIT compile our circuit with Catalyst, we simply wrap it with :func:`~pennylane.qjit`.

The Catalyst :class:`~.qjit` decorator supports capturing control flow when specified using

```
functions, or additionally, can automatically capture native Python control flow via


In this tutorial, however, you'll notice that our ``grover_circuit`` function is able to use

QJIT-compatible :func:`~.for_loop`, for instance, and without using AutoGraph. The reason we


* The circuit we have compiled, ``circuit_lightning``, is *unparameterized*, meaning it takes


* The ranges of the ``for`` loops depend only on static variables (i.e., constants known at


Hence, the complete control flow of the circuit is known at compile time, which allows us to


See the [Sharp bits and debugging tips](catalyst:dev/sharp_bits) section of the Catalyst
```

Indeed, we get the same results as before: the compiled circuit has correctly identified the
solution states $\\vert 0\\rangle ^{\\otimes n}$ and $\\vert 1\\rangle ^{\\otimes n}$ as the
most likely states to be measured. We can also compare the results more rigorously by comparing
element-wise the computed probability of every state (within the given floating-point tolerance):

Success!

Let's plot these runtimes as a bar chart to compare them visually.

This plot illustrates the power of Catalyst: by simply wrapping our Grover's algorithm circuit as
a QJIT-compiled object (or AOT-compiled in this case) with :func:`~pennylane.qjit`, we have
achieved execution runtimes approximately an order of magnitude shorter than the PennyLane circuit
implemented using the `"lightning.qubit"` device.

There is one important caveat in this example, however, which is that the compilation step itself
takes several times longer than the time it takes to run the circuit using the Lightning state
simulator directly. This is an important factor to consider when deciding whether to QJIT compile
your own circuits in performance-critical applications. In the case of Grover's algorithm, we only
needed to execute the circuit once to obtain the solution, so the runtime incurred in the
compilation step offsets the gain in the compiled circuit's execution time. However, should it be
necessary to execute your own quantum circuit many times, the runtime savings are compounded with
every subsequent call to the compiled circuit. Since the compilation step only needs to be
performed once, the *total* runtime of the QJIT workflow may begin to outperform the baseline
Lightning workflow as the number of circuit executions increases. [\*]\_

## References

```
L. K. Grover (1996) "A fast quantum mechanical algorithm for database search". `Proceedings of

Pennsylvania, USA: Association for Computing Machinery: 212–219
<https://dl.acm.org/doi/10.1145/237814.237866>`__.
(arXiv: `9605043 [quant-ph] <https://arxiv.org/abs/quant-ph/9605043>`__)


M. A. Nielsen, and I. L. Chuang (2000) "Quantum Computation and Quantum Information",
Cambridge University Press.
```
