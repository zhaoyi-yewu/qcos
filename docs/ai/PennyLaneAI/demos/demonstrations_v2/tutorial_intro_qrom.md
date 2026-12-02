<!-- 由 demo2md.py 从 tutorial_intro_qrom/demo.py 转换 -->

Now we can check that all the outputs are as expected:

The outputs match the elements of our initial data list: $[01, 11, 11, 00, 01, 11, 11, 00].$ Nice!

The :class:`~.pennylane.QROM` template can be used to implement the previous circuit using directly the bitstring
without having to calculate the $U_i$ gates:

Although this approach works correctly, the number of multicontrol gates is high — gates with a costly decomposition.
Here we show the number of 1 and 2 qubit gates we use when decomposing the circuit:

You can learn more about these resource estimation methods in
the :mod:`PennyLane documentation <pennylane.resource>`.
There are numerous works that attempt to simplify this, of which
we highlight reference [^unary], which introduces an efficient technique using measurements in the middle
of the circuit. Another clever approach was introduced in [^selectSwap] , with a smart structure known as *SelectSwap*,
which we describe below.

SelectSwap

```
The goal of the *SelectSwap* construction is to trade depth of the circuit for width. That is, using multiple auxiliary qubits,
we reduce the circuit depth required to build the QROM. Before we get into how it works, let's show you how easy it is to use:
we simply add ``work_wires`` to the code we had previously.

The number of 1 and 2 qubit gates is significantly reduced!

Internally, the main idea of this approach is to organize the $U_i$ operators into two dimensions,
whose positions will be determined by a column index $c$ and a row index $r.$

![](../_static/demonstration_assets/qrom/select_swap.jpeg)

Following this structure, for instance, the $U_5$ operator (or $101$ in binary) is in column $2$ and row $1$ (zero-based indexing):

![](../_static/demonstration_assets/qrom/indixes_qrom.jpeg)

In order to load the desired bitstring in the target wires, we use two building blocks in the construction:

- **Select block**: Loads the $c$-th column in the target and work wires.
- **Swap block**: Swaps the $r$-th row to the target wires.


Let's look at an example by assuming we want to load in the target wires the bitstring with
the index $5,$ i.e., $U_5|0\rangle = |b_5\rangle.$

![](../_static/demonstration_assets/qrom/example_selectswap.jpeg)

Now we run the circuit with our initial data list: $[01, 11, 11, 00, 01, 11, 11, 00].$

As expected, $|b_5\rangle = |11\rangle$ is loaded in the target wires.
Note that with more auxiliary qubits we could make larger groupings of bitstrings reducing the depth of the
*Select* operator. Below we show an example with two columns and four rows:

![](../_static/demonstration_assets/qrom/select_swap_4.jpeg)

The QROM template will put as many rows as possible using the ``work_wires`` we pass.
Let's check how it looks in PennyLane:

The circuit matches the one described above.

Reusable qubits
```

The above approach has a drawback. The work wires have been altered, i.e., after applying the operator they have not
been returned to state $|00\\rangle.$ This could cause unwanted behaviors, but in PennyLane it can be easily solved
by setting the parameter `clean = True`.

All the work wires have been reset to the zero state.

To achieve this, we follow the technique shown in [^cleanQROM], where the proposed circuit (with $R$ rows) is as follows:

![](../_static/demonstration_assets/qrom/clean_version_2.jpeg)

To see how this circuit works, let's suppose we want to load the bitstring $b\_{cr}$ in the target wires, where $b\_{cr}$
is the bitstring whose operator $U$ is placed in the $c$-th column and $r$-th row in the two-dimensional representation shown in the *Select* block.
We can summarize the idea in a few simple steps.

0. **Initialize the state.** We create the state:

$$
|c\\rangle |r\\rangle |0\\rangle |0\\rangle \\dots |0\\rangle.
$$

1. **A uniform superposition is created in the r-th register of the work wires**. To do this, we put the Hadamards in the target wires and move it to the $r$-th row with the *Swap* block:

$$
|c\\rangle |r\\rangle |0\\rangle |0\\rangle \\dots |+\\rangle_r \\dots |0\\rangle.
$$

2. **The Select block is applied.** This loads the whole $c$-th column in the registers. Note that in the $r$-th position, the *Select* has no effect since the state $|+\\rangle$ is not modified by $X$ gates:

$$
|c\\rangle |r\\rangle |b\_{c0}\\rangle |b\_{c1}\\rangle \\dots |+\\rangle_r \\dots |b\_{c(R-1)}\\rangle.
$$

3. **The Hadamard gate is applied to the r-th register of the work wires.** This returns that register to the zero state. The two *Swap* blocks and the Hadamard gate applied to the target wires achieve this:

$$
|c\\rangle |r\\rangle |b\_{c0}\\rangle |b\_{c1}\\rangle \\dots |0\\rangle_r \\dots |b\_{c(R-1)}\\rangle.
$$

4. **Select block is applied.** Thanks to this, we clean the used registers. That is because loading the bitstring twice in the same register leaves the state as $|0\\rangle$ since $X^2 = \\mathbb{I}.$ On the other hand, the bitstring $|b\_{cr}\\rangle$ is loaded in the $r$ register:

$$
|c\\rangle |r\\rangle |0\\rangle |0\\rangle \\dots |b\_{cr}\\rangle_r \\dots |0\\rangle.
$$

5. **Swap block is applied.** With this, we move $|b\_{cr}\\rangle$ that is encoded in the r-th row to the target wires:

$$
|c\\rangle |r\\rangle |b\_{cr}\\rangle |0\\rangle \\dots |0\\rangle_r \\dots |0\\rangle.
$$

The desired bitstring has been encoded in the target wires and the rest of the qubits have been left in the zero state.

## Conclusion

By implementing various versions of the QROM operator, such as *Select* and *SelectSwap*, we can optimize quantum circuits
for enhanced performance and scalability. These methods improve the efficiency of
state preparation [^StatePrep] techniques. After all, state preparation is a special case of data encoding, where the data are the coefficients that define the state.
QROM methods are particularly attractive for large-scale quantum computing due to their superior asymptotic efficiency.
This makes them an indispensable tool for developing new algorithms.

## References

```
  Ryan Babbush, Craig Gidney, Dominic W. Berry, Nathan Wiebe, Jarrod McClean, Alexandru Paler, Austin Fowler, and Hartmut Neven,
  "Encoding Electronic Spectra in Quantum Circuits with Linear T Complexity,"
  `Physical Review X, 8(4), 041015 (2018). <http://dx.doi.org/10.1103/PhysRevX.8.041015>`__, 2018


  Guang Hao Low, Vadym Kliuchnikov, and Luke Schaeffer,
  "Trading T-gates for dirty qubits in state preparation and unitary synthesis",
  `arXiv:1812.00954 <https://arxiv.org/abs/1812.00954>`__, 2018


  Dominic W. Berry, Craig Gidney, Mario Motta, Jarrod R. McClean, and Ryan Babbush,
  "Qubitization of Arbitrary Basis Quantum Chemistry Leveraging Sparsity and Low Rank Factorization",
  `Quantum 3, 208 <http://dx.doi.org/10.22331/q-2019-12-02-208>`__, 2019


  Lov Grover and Terry Rudolph,
  "Creating superpositions that correspond to efficiently integrable probability distributions",
  `arXiv:quant-ph/0208112 <https://arxiv.org/abs/quant-ph/0208112>`__, 2002
```
