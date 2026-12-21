<!-- 由 demo2md.py 从 tutorial_barren_gadgets/demo.py 转换 -->

Perturbative Gadgets for Variational Quantum Algorithms

Variational quantum algorithms are seen as one of the most primising candidates
for useful applications of quantum computers in the near term, but there are
still a few hurdles to overcome when it comes to practical implementation.
One of them, is the trainability.
In other words, one needs to ensure that the cost function is not flat.
In this tutorial, we will explore the application of perturbative gadgets in
variational quantum algorithms to outgo the issue of cost-function-dependent
barren plateaus, as proposed in Ref. [^cichy2022]

## Some context

Barren plateaus refer to the phenomenon where the gradients of the cost function
decay exponentially with the size of the problem. Essentially, the cost
landscape becomes flat, with the exception of some small regions, e.g., around
the minimum.
That is a problem because increasing the precision of the cost
function requires more measurements from the quantum device due to shot noise,
and an exponential number of measurements would render the algorithm impractical.
If you are not familiar yet with the concept of barren plateaus, I recommend you
first check out the demonstrations on [barren plateaus](demos/tutorial_barren_plateaus)
and [avoiding barren plateaus with local cost functions](demos/tutorial_local_cost_functions).

As presented in the second aforementioned demo, barren plateaus are more severe when using global
cost functions compared to local ones.
A global cost function requires the simultaneous measurement of all
qubits at once. In contrast, a local one is constructed from terms that only
act on a small subset of qubits.

We want to explore this topic further and learn about one possible mitigation
strategy.\
Thinking about Variational Quantum Eigensolver (VQE) applications, let us consider cost functions that are
expectation values of Hamiltonians such as

Here $|00\\ldots 0\\rangle$ is our initial state,
$V(\\theta)$ is the circuit ansatz and $H$ the Hamiltonian
whose expectation value we need to minimize.
In some cases, it is easy to find a local cost function which can substitute a global one with the same ground state.
Take, for instance, the following Hamiltonians that induce global and local cost functions, respectively.

Those are two different Hamiltonians (not just different formulations of the
same one), but they share the same ground state:

Therefore, one can work with either Hamiltonian to perform the VQE routine.
However, it is not always so simple.
What if we want to find the minimum eigenenergy of
$H = X \\otimes X \\otimes Y \\otimes Z + Z \\otimes Y \\otimes X \\otimes X$ ?\
It is not always trivial to construct a local cost
function that has the same minimum as the cost function of interest.
This is where perturbative gadgets come into play!

## The definitions

Perturbative gadgets are a common tool in adiabatic quantum computing.
Their goal is to find a Hamiltonian with local interactions that mimics
another Hamiltonian with more complex couplings.

Ideally, they would want to implement the target Hamiltonian with complex couplings, but since it's hard to implement more than few-body interactions on hardware, they cannot do so. Perturbative gadgets work by increasing the dimension of the Hilbert space (i.e., the number
of qubits) and "encoding" the target Hamiltonian in the low-energy
subspace of a so-called "gadget" Hamiltonian.

Let us now construct such a gadget Hamiltonian tailored for VQE applications.
First, we start from a target Hamiltonian that is a linear combination of
Pauli words acting on $k$ qubits each:

where $h_i = \\sigma\_{i,1} \\otimes \\sigma\_{i,2} \\otimes \\ldots \\otimes \\sigma\_{i,k},$
$\\sigma\_{i,j} \\in { X, Y, Z },$ and $c_i \\in \\mathbb{R}.$\
Now we construct the gadget Hamiltonian.
For each term $h_i,$ we will need $k$ additional qubits, which we
call auxiliary qubits, and to add two terms to the Hamiltonian:
an "unperturbed" part $H^\\text{aux}\_i$ and a perturbation $V_i$
of strength $\\lambda.$
The unperturbed part penalizes each of the newly added qubits for not being in
the $|0\\rangle$ state

On the other hand, the perturbation part implements one of the operators in the Pauli word
$\\sigma\_{i,j}$ on the corresponding qubit of the target register and a
pair of Pauli $X$ gates on two of the auxiliary qubits:

In the end,

To grasp this idea better, this is what would result from working with a Hamiltonian
acting on a total of $8$ qubits and having $3$ terms, each of them being a
$4$-body interaction.

![](../_static/demonstration_assets/barren_gadgets/gadget-terms-tutorial.png)

For each of the terms $h_1$, $h_2,$ and $h_3$ we add $4$ auxiliary qubits.
In the end, our gadget Hamiltonian acts on $8+3\\cdot 4 = 20$ qubits.

The penalization (red) acts only on the auxiliary registers, penalizing each
qubit individually, while the perturbations couple the target with the auxiliary qubits.

As shown in Ref. [^cichy2022], this construction results in a spectrum that, for low energies, is similar
to that of the original Hamiltonian.
This means that by minimizing the gadget Hamiltonian and reaching its global
minimum, the resulting state will be close to the global minimum of
$H^\\text{target}.$

Since it is a local cost function, it is better behaved with respect to
barren plateaus than the global cost function, making it more trainable.
As a result, one can mitigate the onset of cost-function-dependent barren
plateaus by substituting the global cost function with the resulting gadget
and using that for training instead. That is what we will do in the rest of this tutorial.

First, a few imports. PennyLane and NumPy of course, and a few
functions specific to our tutorial.
The `PerturbativeGadget` class allows the user to generate the gadget Hamiltonian
from a user-given target Hamiltonian in an automated way.
For those who want to check its inner workings,
you can find the code here:
:download:`barren_gadgets.py </_static/demonstration_assets/barren_gadgets/barren_gadgets.py>`.
The functions `get_parameter_shape`, `generate_random_gate_sequence`, and
`build_ansatz` (for the details:
:download:`layered_ansatz.py <../_static/demonstration_assets/barren_gadgets/layered_ansatz.py>`
) are there to build the parameterized quantum circuit we use in this demo.
The first computes the shape of the array of trainable parameters that the
circuit will need. The second generates a random sequence of Pauli rotations
from ${R_X, R_Y, R_Z}$ with the right dimension.
Finally, `build_ansatz` puts the pieces together.

Now, let's take the example given above:

First, we construct our target Hamiltonian in PennyLane.
For this, we use the
:class:`~pennylane.Hamiltonian` class.

Now we can check that we constructed what we wanted.

We indeed have a Hamiltonian composed of two terms with the expected Pauli
words.
Next, we can construct the corresponding gadget Hamiltonian.
Using the class `PerturbativeGadgets`, we can automatically
generate the gadget Hamiltonian from the target Hamiltonian.
The object `gadgetizer` will contain all the information about the settings of
the gadgetization procedure (there are quite a few knobs one can tweak,
but we'll skip that for now).
Then, the method `gadgetize` takes a
:class:`~pennylane.Hamiltonian`
object and generates the
corresponding gadget Hamiltonian.

So, let's see what we got.
We started with 4 target qubits (labelled `0` to `3`) and two 4-body terms.
Thus we get 4 additional qubits twice (`4` to `11`).
The first 16 elements of our Hamiltonian correspond to the unperturbed part.
The last 8 are the perturbation. They are a little scrambled, but one can
recognize the 8 Paulis from the target Hamiltonian on the qubits `0` to
`3` and the cyclic pairwise $X$ structure on the auxiliaries.
Indeed, they are $(X_4X_5, X_5X_6, X_6X_7, X_7X_4)$ and
$(X_8X_9, X_9X\_{10}, X\_{10}X\_{11}, X\_{11}X_8).$

Then we need to set up our variational quantum algorithm.
That is, we choose a circuit ansatz with randomly initialized weights,
the cost function, the optimizer with its step size, the number of
optimization steps, and the device to run the circuit on.
For an ansatz, we will use a variation of the
`qp.SimplifiedTwoDesign <https://pennylane.readthedocs.io/en/latest/code/api/pennylane.SimplifiedTwoDesign.html>`\_,
which was proposed in previous
works on cost-function-dependent barren plateaus [^cerezo2021].
I will skip the details of the construction, since it is not our focus here,
and just show what it looks like.
Here is the circuit for a small example

Now we build the circuit for our actual experiment.

Total number of qubits: target + auxiliary

For the classical optimization, we will use the standard gradient descent
algorithm and perform 500 iterations. For the quantum part, we will simulate
our circuit using the
`default.qubit <https://docs.pennylane.ai/en/stable/code/api/pennylane.device.html>`\_
simulator.

Finally, we will use two cost functions and create a
`QNode <https://docs.pennylane.ai/en/stable/code/api/pennylane.QNode.html>`\_ for each.
The first cost function, the training cost, is the loss function of the optimization.
For the training, we use the gadget Hamiltonian. To ensure
that our gadget optimization is proceeding as intended,
we also define another cost function based on the target Hamiltonian.
We will evaluate its value at each iteration for monitoring purposes, but it
will not be used in the optimization.

The idea is that if we reach the global minimum for the gadget Hamiltonian, we
should also be close to the global minimum of the target Hamiltonian, which is
what we are ultimately interested in.
To see the results and plot them, we will save the cost values
at each iteration.

Now everything is set up, let's run the optimization and see how it goes.
Be careful, this will take a while.

Since our example target Hamiltonian is a single Pauli string, we know
without needing any training that it has only $\\pm 1$ eigenvalues.
It is a very simple example, but we see that the training of our circuit using
the gadget Hamiltonian as a cost function did indeed allow us to reach the
global minimum of the target cost function.

Now that you have an idea of how you can use perturbative gadgets in
variational quantum algorithms, you can try applying them to more complex
problems! However, be aware of the exponential scaling of classical
simulations of quantum systems; adding linearly many auxiliary qubits
quickly becomes hard to simulate.
For those interested in the theory behind it or more formal statements of
"how close" the results using the gadget are from the targeted ones,
check out the original paper [^cichy2022].
There you will also find further discussions on the advantages and limits of
this proposal,\
as well as a more general recipe to design other gadget
constructions with similar properties.\
Also, the complete code with explanations on how to reproduce the
figures from the paper can be found in
`this repository <https://github.com/SimonCichy/barren-gadgets>`\_.

## References

Cichy, S., Faehrmann, P.K., Khatri, S., Eisert, J.
"A perturbative gadget for delaying the onset of barren plateaus in variational quantum algorithms." `arXiv:2210.03099    <https://arxiv.org/abs/2210.03099>`\_\_, 2022.

Cerezo, M., Sone, A., Volkoff, T. et al.
"Cost function dependent barren plateaus in shallow parametrized quantum circuits." `Nat Commun 12, 1791    <https://doi.org/10.1038/s41467-021-21728-w>`\_\_, 2021.
