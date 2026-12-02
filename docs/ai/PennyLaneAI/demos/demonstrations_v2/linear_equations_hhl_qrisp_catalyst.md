<!-- 由 demo2md.py 从 linear_equations_hhl_qrisp_catalyst/demo.py 转换 -->

Here, the number 5 indicates the amount of qubits represented by the QuantumVariable. One can then
manipulate the QuantumVariable by applying quantum gates:

Apply gates to the QuantumVariable.

QuantumCircuit:
\---------------
┌───┐┌───┐
qv_0.0: ┤ H ├┤ Z ├──■──
├───┤└───┘ │
qv_0.1: ┤ Z ├───────┼──
├───┤ │
qv_0.2: ┤ Z ├───────┼──
├───┤ ┌─┴─┐
qv_0.3: ┤ Z ├─────┤ X ├
├───┤ └───┘
qv_0.4: ┤ Z ├──────────
└───┘
Live QuantumVariables:
\----------------------
QuantumVariable qv_0

{0.0: 0.125, 0.25: 0.125, 0.5: 0.125, 0.75: 0.125, 1.0: 0.125, 1.25: 0.125, 1.5: 0.125, 1.75: 0.125}

{7: 1.0}
{-2: 1.0}
{-4: 1.0}
{2.5: 1.0}

{False: 0.5, True: 0.5}

{False: 1.0}
{False: 0.5, True: 0.5}
{False: 1.0}

{0: 0.5, 8: 0.5}
{False: 0.5, True: 0.5}
sqrt(2)*(|0>*|False> + |8>\*|True>)/2

sqrt(2)*(|0>*|False>*|4>*|True> + |8>*|True>*|4>\*|False>)/2

The first step here is to create the QuantumFloat `res` which will contain the result. The first
argument specifies the amount of mantissa qubits the QuantumFloat should contain and the second
argument specifies the exponent. Having $n$ mantissa qubits and exponent of $-n$
means that this QuantumFloat can represent values between 0 and 1 with a granularity of
$2^{-n}$. Subsequently, we apply an Hadamard gate to all qubits of `res` and continue by
performing controlled evaluations of $U$. This is achieved by using the
`with control(res[i]):` statement. This statement enters a ControlEnvironment such that every
quantum operation inside the indented code block will be controlled on the $i$-th qubit of
`res`. The `for i in jrange(res.size)`\\ statement performs a loop with a dynamic bound in Jasp
mode. The intricacies of what exactly this means are beyond the scope of this demo. You can just
treat it like a normal `range`. We conclude the algorithm by performing an inverse quantum fourier
transformation of `res`.

Note that compared to other similar implementations, $U$ is given as a Python function
(instead of a circuit object), allowing for slim and elegant implementations.

Let’s take a look at a simple example.

In this code snippet, we define a function `U` which applies a phase gate onto the first two
qubits of its input. We then create the QuantumVariable `psi` and bring it into uniform
superposition by applying Hadamard gates onto each qubit. Subsequently, we evaluate QPE on `U` and
`psi` with the precision 3.

The quantum state is now:

We verify by measuring `psi` together with `res`:

{(0, 0.0): 0.25, (1, 0.5): 0.25, (2, 0.125): 0.25, (3, 0.625): 0.25}

{0.625: 1.0}

Let’s see if it works as intended.

{(0.125, 8): 0.3333333333333333, (0.25, 4): 0.3333333333333333, (0.5, 2): 0.3333333333333333}

The probability of success could be further increased by oblivious [amplitude amplification](demos/tutorial_intro_amplitude_amplification) to achieve
optimal asymptotic scaling.

Finally, we put all things together into the `HHL` function.

This function takes the following arguments:

- `b`: The vector $b$.
- `hamiltonian_evolution`: A function performing hamiltonian_evolution $e^{itA}$.
- `n`: The number of qubits encoding the state $|b\\rangle$ ($N=2^n$).
- `precision`: The precision of the quantum phase estimation.

The HHL function uses the previously defined subroutine to prepare the state $|\\Psi_4\\rangle$
and subsequently uncomputes the $|\\widetilde{\\lambda}\\rangle$ and $|\\lambda\\rangle$ quantum
variables leaving the first variable, that was initialized in state $|b\\rangle$, in the target
state $|x\\rangle$.

Application: Solving systems of linear equations

```

Let’s try a first simple example. First, the matrix $A$ is represented as a Pauli operator
$H$ and the Hamiltonian evolution unitary $U=e^{itH}$ is obtained by Trotterization with
one step (as the Pauli terms commute in this case). We choose $t=\pi$ to ensure that
$\widetilde{\lambda}_i=\lambda_i t/2\pi$ are of the form $2^{-k}$ for a positive integer
$k$. This is enabled by the Qrisp’s ``QubitOperator`` class providing the tools to describe,
optimize and efficiently simulate quantum Hamiltonians.

The ``terminal_sampling`` decorator performs a hybrid simulation and afterwards samples from the
resulting quantum state. We convert the resulting measurement probabilities to amplitudes by applying
the square root. Note that minus signs of amplitudes cannot be recovered from measurement
probabilities.

{0.0: 0.7071067811865476, 1.0: 0.7071067811865476}

[0.70710678 0.70710678]

Hermitian matrix A:
    [[ 0.19252221  0.03518761 -0.08725666  0.02288045  0.04538538  0.03247052
      -0.06519315 -0.06229545]
     [ 0.03518761  0.28758984  0.03595881  0.06702119  0.03489919  0.07145221
       0.07085617 -0.10555209]
     [-0.08725666  0.03595881  0.28859598  0.00165777 -0.05503796 -0.03801707
       0.13179087  0.03443008]
     [ 0.02288045  0.06702119  0.00165777  0.26810863 -0.12651043  0.00385685
      -0.01492278 -0.10505962]
     [ 0.04538538  0.03489919 -0.05503796 -0.12651043  0.34469893  0.07605711
       0.01253655  0.02660667]
     [ 0.03247052  0.07145221 -0.03801707  0.00385685  0.07605711  0.31567327
       0.080171   -0.01770181]
     [-0.06519315  0.07085617  0.13179087 -0.01492278  0.01253655  0.080171
       0.30119828  0.03446737]
     [-0.06229545 -0.10555209  0.03443008 -0.10505962  0.02660667 -0.01770181
       0.03446737  0.25161286]]
    Eigenvalues:
    [0.25  0.5   0.5   0.125 0.125 0.5   0.125 0.125]
    b:
    [1 0 0 0 0 0 0 1]

array([0.73688311, 0.11916253, 0.09056467, 0.11650071, 0.09336856,
           0.04641304, 0.04607175, 0.63877596])

[ 0.73761732  0.11838953  0.08853343  0.11632373 -0.09299411 -0.04581715
      0.04179596  0.63878104]

## QJIT compilation with Catalyst
The solution that we saw so far only ran within the Python-based Qrisp internal simulator, which
doesn’t have to care about silly things such as coherence time. Unfortunately, this is not (yet) the
case for real quantum hardware so it is of paramount importance that the classical real-time
computations (such as the while loop within the repeat-until-success steps) are executed as fast as
possible. For this reason the QIR specification was created.

QIR essentially embeds quantum aspects into `LLVM <https://llvm.org/docs/>`__, which is the
foundation of a lot of modern compiler infrastructure. This implies QIR based software stacks are
able to integrate a large part of established classical software and also express real-time control
structures. Read more about QIR at the `QIR Alliance website <https://www.qir-alliance.org/>`__ and
the `Advancing hybrid quantum–classical computation with real-time execution paper
<https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2022.940293/full>`__.

Jasp has been built with a direct Catalyst integration implying Jasp programs can be converted to
QIR via the Catalyst pipeline. This conversion is straightforward: You simply capture the Qrisp
computation using the ``make_jaspr`` function and then call ``to_qir``.

; ModuleID = 'LLVMDialectModule'


    @"{'shots': 0, 'mcmc': False, 'num_burnin': 0, 'kernel_name': None}" = internal constant [66 x i8] c"{'shots': 0, 'mcmc': False, 'num_burnin': 0, 'kernel_name': None}\00"
    @LightningSimulator = internal constant [19 x i8] c"LightningSimulator\00"
    @"/home/positr0nium/miniforge3/envs/qrisp/lib/python3.10/site-packages/pennylane_lightning/liblightning_qubit_catalyst.so" = internal constant [120 x i8] c"/home/positr0nium/miniforge3/envs/qrisp/lib/python3.10/site-packages/pennylane_lightning/liblightning_qubit_catalyst.so\00"
    @__constant_xi64_3 = private constant i64 -4
    @__constant_1024xi64 = private constant [1024 x i64] zeroinitializer
    @__constant_xi1 = private constant i1 false
    @__constant_xi64_2 = private constant i64 4
    @__constant_xi64_1 = private constant i64 3
    @__constant_xi64_0 = private constant i64 30
    @__constant_30xi64 = private constant [30 x i64] [i64 30, i64 29, i64 28, i64 27, i64 26, i64 25, i64 24, i64 23, i64 22, i64 21, i64 20, i64 19, i64 18, i64 17, i64 16, i64 15, i64 14, i64 13, i64 12, i64 11, i64 10, i64 9, i64 8, i64 7, i64 6, i64 5, i64 4, i64 3, i64 2, i64 1]
    @__constant_xf64_34 = private constant double 0xBF919CF5D85DB47A
    @__constant_xf64_33 = private constant double 0xBF89C4C2643A2DEA
    @__constant_xf64_32 = private constant double 0xBF8696E980F4B09E
    @__constant_xf64_31 = private constant double 0x3F69A6304F46D56B
    @__constant_xf64_30 = private constant double 0xBF97F300BE6AA82E
    @__constant_xf64_29 = private constant double 0x3F75120CFFA6C0C9
    @__constant_xf64_28 = private constant double 0x3FA0EEDA934AC632
    @__constant_xf64_27 = private constant double 0x3F9B793155FE33E5
    @__constant_xf64_26 = private constant double 0x3EFEF5A8835D9B8E
    @__constant_xf64_25 = private constant double 0xBF826D7D6D20BB88
    @__constant_xf64_24 = private const

[1.0, 1.0, 0.0, 1.0, 0.0]
```
