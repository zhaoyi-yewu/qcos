<!-- 由 demo2md.py 从 tutorial_dqi/demo.py 转换 -->

Notice that we are sampling many times relative to the size of the solution space, $2^4=16,$
to clearly showcase the distribution's performance.\
This histogram shows that most samples from a uniform distribution do not maximize the objective function.
It is also worth appreciating that the maximum number of constraints that a bit string satisfies in this case
is four (out of five).

## The DQI Algorithm

Given the objective function presented earlier, a first approach to maximize it might be to prepare the state
$\\sum\_{\\mathbf{x}} f(\\mathbf{x})|\\mathbf{x}\\rangle$. Measuring this state in the computational basis would
result in obtaining $\\mathbf{x}$ strings with high values of $f(\\mathbf{x})$ with higher probability.
While this would work, DQI proposes a much more effective strategy to bias the sampling distribution and greatly
enhance the probability of success. It proposes to encode a polynomial $P(f(\\mathbf{x}))$
of the function values in the amplitudes:

where $P$ is of some degree $\\ell$. The challenge then becomes: how do we prepare such a state?
DQI provides a concrete recipe.

```
The `Hadamard transform <https://lucatrevisan.github.io/teaching/cs259q-12/lecture07b.pdf>`__ can be thought of as a version of the discrete Fourier transform. You have likely used it  

For $n$ qubits and a basis state $|\mathbf{x}\rangle$, we can write the  
```

The objective function $f(\\mathbf{x})$ has a very sparse Hadamard spectrum. This means that only $m$ of
the possible $2^n$ “frequency” components, $\\mathbf{b_i}$, have non-zero amplitudes in $f(\\mathbf{x})$.
Consequently, preparing the state $\\sum\_{\\mathbf{x}} f(\\mathbf{x})|\\mathbf{x}\\rangle$ can be seen as a simple task by creating
an appropriate superposition of the $m$ amplitudes and applying a Hadamard transform. The same
principle holds for preparing $|P(f)\\rangle$. Even though it is not as simple as preparing $|f\\rangle$, we can still
prepare the Hadamard transform of the state to take advantage of its sparse spectrum, and then
transform back. Let's then take a look at the Hadamard transform of $P(f(\\mathbf{x}))$, which we aim to prepare:

where the coefficients $w_k$ are carefully chosen (see Section 8.1 of [^Jordan2024] for more about this result).

The DQI algorithm for solving the max-XORSAT problem involves three qubit registers: a weight, an
error, and a syndrome register, with dimensions $\\left \\lceil \\log\_{2} (\\ell+1) \\right \\rceil$,
$m$, and $n$, respectively. The algorithm’s steps are outlined below and summarized in Figure 1.

1. **Embed weight coefficients:** prepare the state $\\sum\_{k=0}^{\\ell} w_k|k\\rangle$ in the

1. **Prepare Dicke states:** generate `Dicke states <https://en.wikipedia.org/wiki/Dicke_state>`\_\_ on the error register, conditioned on the value
   $k$ in the weight register,

1. **Uncompute** and discard the weight register.

1. **Encode the vector of constraints:** encode $\\mathbf{v}$ by imparting a phase
   $(-1)^{\\mathbf{v}\\cdot\\mathbf{y}}$,

1. **Compute syndrome:** reversibly compute $B^T \\mathbf{y}$ into the syndrome register,

1. **Decode and uncompute:** use the computed value of $B^T \\mathbf{y}$ to find
   $\\mathbf{y}$ and uncompute the error register. This results in the Hadamard transform of

1. **Hadamard transform and sample:** apply the Hadamard transform to obtain $|P(f)\\rangle$

![](../_static/demonstration_assets/DQI/algo_DQI.png)

Figure 1: Schematic of the DQI algorithm to solve the max-XORSAT problem

## PennyLane implementation of DQI

Amplitude encoding: weight coefficients

```

We are going to prepare the superposition $\sum_{k=0}^{\ell} w_k|k\rangle$. As previously stated,
the weight register is made up of $\left \lceil \log_{2} (\ell+1) \right \rceil$ qubits, which means
that the index $k$ is being binary encoded. The coefficients $w_k$ are chosen such that
they maximize the number of satisfied linear equations. These optimal weights are the components 
of the principal eigenvector of an $(\ell+1)\times(\ell+1)$ symmetric tridiagonal matrix:


    A^{(m,\ell,d)} = 
   \begin{pmatrix}
   0 & a_1 \\
   a_1 & d & a_2 \\
   & a_2 & 2d & \ddots \\
   & & \ddots & \ddots & a_\ell \\
   & & & a_\ell & \ell d
   \end{pmatrix}

with $a_k=\sqrt{k(m-k+1)}$ and $d=\frac{p-2r}{\sqrt{r(p-r)}}$. Here, $p$ is the
number of elements of the finite field where our problem is defined (in this case, $p=2$), and 
$r$ is defined as the number of inputs that will yield $f_i=+1$ and it is assumed as $r=1$ 
in this step.

In this demo, we will use a polynomial of degree $2$ for a reason that will become clear during
the decoding step. For now, let’s examine what we obtain for the
coefficients vector $\mathbf{w}$.

We will need two qubits to encode $w_k$ for $k=0,1,2$. The state is given by a weighted superposition
of the basis states $|00\rangle, |01\rangle, |10\rangle$.
To prepare it, we will use ``qp.StatePrep`` in our ``embed_weights`` function shown below.

Prepare Dicke states with k excitations
```

For this step, we need a conditional operation that prepares Dicke states
$|D^{m}\_{k}\\rangle$---where the superscript is the number of qubits and the subscript is the
number of excitations---for each index $k$ in the weight register. Dicke states
are another way of referring to a uniform superposition of all bit strings of a determined
Hamming weight. For our particular example, we will prepare Dicke states with one and two excitations.

Before implementing the conditional operation, let’s briefly review a method for preparing such
states as presented in [^Bartschi2019]. This deterministic algorithm provides a unitary
$U\_{m,k}$ to generate a Dicke state $|D_k^m\\rangle$ from
$|0\\rangle^{\\otimes m-k}|1\\rangle^{\\otimes k}$ as input. In general, $U\_{m,k}$ can also
prepare Dicke states $|D_q^m\\rangle$ for $q\<k$, when given the appropriate input.
For the sake of brevity, we will restrict this explanation to the $q=k$ case.

The preparation method is based on the fact that Dicke states can be expressed in an inductive form as

Given that decomposition, one can generate the two Dicke states on the right-hand side of the
equation by applying a smaller unitary $U\_{m-1,k}$ provided a suitable superposition of the inputs
$|0\\rangle^{\\otimes m-1-(k-1)}|1\\rangle^{\\otimes k-1}$ and
$|0\\rangle^{\\otimes m-1-k}|1\\rangle^{\\otimes k}$ is prepared first. Following the convention from [^Bartschi2019],
we define a *Split and Cyclic shift* unitary $\\mathrm{SCS}\_{m,k}$ to prepare such
a suitable superposition:

This inductive decomposition implies that $U\_{m,k}$ can be implemented by applying
$\\mathrm{SCS}_{m,k}$ followed by the smaller unitary $U_{m-1,k}$ as illustrated in Figure 2.

![](../_static/demonstration_assets/DQI/Dicke_inductive.png)

Figure 2: Circuit diagram for the first step in the inductive decomposition of $U\_{m,k}$.

We keep decomposing the unitaries into a split and cycle operation followed by a smaller
unitary until we reach the base case $U\_{1,1}=\\mathrm{Id}$. Ultimately, $U\_{m,k}$ is
composed of a series of subsequently smaller $\\mathrm{SCS}\_{m,k}$ operations, as summarized by
the following equation:

Let's visualize a full decomposition of this unitary to prepare one of the states of interest
in our particular example $|D_2^5\\rangle.$

![](../_static/demonstration_assets/DQI/D_5_2.png)

Figure 3: Circuit diagram of $U\_{5,2}$ for preparing $|D_2^5\\rangle.$

The explicit form of $\\mathrm{SCS}\_{m,k}$, which is implemented in code by the function
`SCS`, is not discussed here. However, it’s worth noting that it is composed of a two-qubit gate
followed by $k-1$ three-qubit gates (further details can be found in [^Bartschi2019]).
Let’s now implement this algorithm in the `prepare_dicke_state` function and then use it twice in
a controlled way via `qp.ctrl()` in the quantum function `weight_error_prep`, after preparing
the weight register. To verify that this step was implemented correctly,
we will output the resultant quantum state printed in a nice form using the auxiliary `format_state_vector` function.
We should expect $\\binom{5}{2}$ and $\\binom{5}{1}$ states in the error register
with Hamming weights of 2 and 1, respectively.

Uncompute the weight register

```
After preparing the Dicke states, we uncompute and discard the state of the weight register. In
general, this is a straightforward process, as the Hamming weights encoded are known.
We accomplished this by generating bit strings of length $m$ with Hamming weights of
$1$ and $2$ using the ``generate_bit_strings`` function. We then applied controlled bit flips to the
qubits in the $1$ state of the weight register. We did not need to perform any action for bit strings with
a Hamming weight of $0$, as the qubit state was already $|00\rangle$. From now on, we can 
disregard the weight register.

Encode constraints vector
~~~~~~~~~~~~~~~~~~~~~~~~~

To impart a phase $(-1)^{\mathbf{v}\cdot\mathbf{y}}$, we perform a Pauli-Z on each qubit for
which $v_i=1$. This is simply a conditional operation within a
``for`` loop in the ``phase_Z`` function. Let’s now implement this step, together with the weight register
uncomputation, in a function ``encode_v``, and output the resulting quantum state.

Encode matrix B in the syndrome register
```

We are almost finished, hang in there! Now, we need to compute $B^T \\mathbf{y}$ in the syndrome
register. While it may not be immediately obvious how to implement this as a unitary operation, the
binary nature of the matrix and vector allows for a smooth translation. This operation can be
realized using CNOT gates, with controls on the error register and targets on the syndrome register
[^Patamawisut2025]. Specifically, a CNOT is applied for every entry $B\_{ij}^T=1$, controlled on the
$j$-th qubit of the error register and with the $i$-th qubit of the syndrome register as
the target. Let's implement this in the quantum function `syndrome_prep`.

Decoding!

```

This step is the main challenge of the algorithm: uncomputing the error register $\mathbf{y}$
using the information from the syndrome register $\mathbf{s}=B^T \mathbf{y}$ in an efficient
way. This would be an easy task if $B$ were always a square matrix; however, since it is not,
we need to solve an underdetermined linear system of equations $\mathbf{s}=B^T \mathbf{y}$
subject to the constraint $|\mathbf{y}|\leq \ell$ given by the known Hamming weights of
$\mathbf{y}$. The problem we have just described is precisely the **syndrome decoding
problem**, where $B^T$ is the parity-check matrix, $\mathbf{s}$ is the syndrome, and
$\mathbf{y}$ is the error.


    The kernel of $B^T$ defines an error-correcting code. The distance $d$ of this code determines the number of errors

    For this demo, we choose $\ell=2$ such that it is less than half the distance of the code $d=5$ and this condition is met.
    For a detailed discussion of the restrictions on $\ell$, please refer to the original paper [^Jordan2024]. 

To keep things simple, we will use a straightforward approach for decoding by building a Lookup Table
(LUT) where we compute the syndrome for each possible error using the classical function
``syndrome_LUT`` [^Classiq2025]. While this function might look daunting, it is simply calculating
a product between a matrix and a vector, and storing the results in a usable format. (Feel free to explore
other decoders such as belief propagation.)

Then, for each syndrome in the syndrome register, the corresponding error is
uncomputed in the error register using controlled bit-flip operations. We will now integrate this
into our ``decoding`` quantum function and see how the syndrome register is uncomputed.

Hadamard transform and sample
```

After the previous step, we obtained the Hadamard transform of the state we were looking for. The final
step is to apply the Hadamard transform to this state to obtain
$|P(f)\\rangle=\\sum\_{\\mathbf{x}} P(f(\\mathbf{x}))|\\mathbf{x}\\rangle$.
Let's write a `DQI` quantum function containing all the steps of the algorithm previously described.

We will collect samples, calculate their objective values, and build a histogram to compare with
the random sampling done at the beginning of the demo.

The histogram shows a significantly greater probability of obtaining a bit string with a high
objective value when sampling from the DQI algorithm compared to uniform sampling. It is also worth
noting that the samples produced by DQI are unbiased, meaning that the probability is uniform for
all solutions with a given objective value.

## Conclusion

In this tutorial, we implemented the Decoded Quantum Interferometry (DQI) algorithm to solve the
max-XORSAT problem. We’ve shown how DQI recasts a combinatorial optimization task as a
decoding problem by leveraging quantum interference and encoding a polynomial of the objective
function in the amplitudes of a quantum state. While we used a simplified problem here, the
principles we’ve explored are applicable to more complex optimization tasks. This algorithm marks
the beginning of an exploration of a different approach for achieving quantum speedups.
Are there any more challenging optimization problems that DQI can be used for? What decoders will
be most suitable to harness a potential advantage over classical algorithms?

## References

Stephen P. Jordan, Noah Shutty, Mary Wootters, Adam Zalcman, Alexander Schmidhuber, Robbie King, Sergei V. Isakov, Tanuj Khattar, and Ryan Babbush.
"Optimization by Decoded Quantum Interferometry.",
`arXiv:2408.08292 <https://arxiv.org/abs/2408.08292>`\_\_, 2024.

Andreas Bärtschi, and Stephan Eidenbenz.
"Deterministic Preparation of Dicke States.",
`arXiv:1904.07358v1 <https://arxiv.org/abs/1904.07358v1>`\_\_, 2019.

Natchapol Patamawisut, Naphan Benchasattabuse, Michal Hajdušek, and Rodney Van Meter.
"Quantum Circuit Design for Decoded Quantum Interferometry."
`arXiv:2504.18334v2 <https://arxiv.org/abs/2504.18334v2>`\_\_, 2025.

Classiq.
“Decoded Quantum Interferometry Algorithm.”
`Classiq library <https://docs.classiq.io/latest/explore/algorithms/search_and_optimization/dqi/dqi_max_xorsat/>`\_\_, 2025.
