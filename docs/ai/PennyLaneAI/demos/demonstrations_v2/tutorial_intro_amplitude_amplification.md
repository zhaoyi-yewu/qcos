<!-- 由 demo2md.py 从 tutorial_intro_amplitude_amplification/demo.py 转换 -->

Can you find all the subsets that add to zero? 🤔

We will use Amplitude Amplification to solve the problem.
First we define a binary variable $x_i$ that takes the value $1$ if we include the $i$-th element in the
subset and takes the value $0$ otherwise.
We encode the $i$-th variable in the $i$-th qubit of a quantum state. For instance, $|110001\\rangle$
represents the subset $[1,-2,-6]$ consisting of the first, second, and sixth element in the set.
Later on, we will see how to solve it directly with :class:`~.pennylane.AmplitudeAmplification`, but it is worthwhile to go
step by step showing each part of the algorithm.

We can now define the initial state:

$$
|\\Psi\\rangle = \\frac{1}{\\sqrt{2^n}}\\sum\_{i=0}^{2^n-1}|i\\rangle.
$$

This is a uniform superposition of all possible subsets so solutions are guaranteed to have non-zero amplitudes
in $|\\Psi\\rangle.$ Let's generate the state and visualize it.

Initially, the probability of getting any basis state is the same.
The next step is to define the oracle that marks the elements that satisfy our property --- that the sum of the subset is zero.
To do this we first create an operator that stores the sum of the selected subset in some auxiliary qubits.
This operator, which we call $\\text{Sum}$ , is defined as:

$$
\\text{Sum}|x\\rangle|0\\rangle = |x\\rangle|\\sum v_ix_i\\rangle,
$$

where $v_i$ is the $i$-th integer in the input set. For more details of how we build this operation take a
look at [Basic arithmetic with the Quantum Fourier Transform](demos/tutorial_qft_arithmetics).

To create the oracle that performs the reflection around $|\\phi^{\\perp}\\rangle,$ we apply the $\\text{Sum}$ operator to the
state and then flip the sign of those states whose sum is $0.$
This allows us to mark the searched elements. Then we apply the inverse of the sum to clean the auxiliary qubits.

Great, we have flipped the sign of the solution states. Note that in this example we can check every possible subset explicitly, but this becomes exponentially hard for larger input sets. Still, this operator would correctly flip the sign of any solution.
The next step is to reflect on the $|\\Psi\\rangle$ state.
This reflection operator can be built directly in PennyLane with :class:`~.pennylane.Reflection`.
The final circuit is then:

![](../_static/demonstration_assets/intro_amplitude_amplification/sum_zero.jpeg)

Let's now look at the state $|\\Psi\\rangle$ and see how it is changed.

We have now amplified the amplitude of all the states that represent a solution to our problem.
The four peaks are obtained in $0$, $27$, $35$ and $61,$ whose binary
representation corresponds with $|000000\\rangle$, $|011011\\rangle,$ $|100011\\rangle$ and $|111101\\rangle$ respectively.
These states satisfy the property that the sum of the subset is $0.$

Let's use the :class:`~.pennylane.AmplitudeAmplification` to code the problem in a more compact way.
This template expects as input, the unitary $U$ that prepares $|\\Psi\\rangle,$ the reflection with respect
to $|\\phi^{\\perp}\\rangle$ (i.e. the oracle), and the number of iterations.
We increase the number of iterations in order to study the evolution of the initial state:

We can see that as the number of iterations increases, the probability of success increases as well. But we should be careful to not overdo it: after 5 iterations in our example, the amplitudes have in fact decreased. This phenomenon is known as "overcooking" and is a
consequence of rotating the state too much. It can be addressed using fixed-point amplitude amplification, which we discuss below.

![](../_static/demonstration_assets/intro_amplitude_amplification/overcook.gif)

## Fixed-point Amplitude Amplification

In the above example, we have a problem: we do not know the number of solutions. Because of this we cannot
calculate the exact number of iterations needed, so we do not know when to stop and might overcook the state. However, there is a variant
of Amplitude Amplification that solves this issue: the fixed-point quantum search variant [^fixedpoint].

The idea behind this technique is to avoid overcooking by gradually reducing the intensity of the resulting rotation with
the help of an auxiliary qubit.
The speed at which we decrease this intensity is carefully studied
in reference [^fixedpoint] and has a very interesting interpretation related to the approximation of the
sign function [^unification].

To use this variant we simply set `fixed_point = True` and indicate the auxiliary qubit.
Let's see what happens with the same example as before:

Unlike before, we can see that the probability of success does not decrease for a large number of iterations.

## Conclusion

In this demo we have shown the process of finding unknown states with Amplitude Amplification.
We discussed some of its limitations and learned how to overcome them with the fixed-point version.
This algorithm is important in a variety of workflows such as molecular simulation with QPE. This shouldn't be surprising, as it is generally helpful to rapidly amplify the amplitude of a target state. Moreover, the idea of using
the reflections can be extrapolated to algorithms such as Qubitization or QSVT.
PennyLane supports the Amplitude Amplification algorithm and its variants such as fixed-point and Oblivious Amplitude Amplification [^oblivious].
We encourage you to explore them and see how they can help you in your quantum algorithms.

## References

```
Gilles Brassard, Peter Hoyer, Michele Mosca and Alain Tapp.
"Quantum Amplitude Amplification and Estimation",
`arXiv:quant-ph/0005055 <https://arxiv.org/abs/quant-ph/0005055>`__, 2000.


Theodore J. Yoder, Guang Hao Low and Isaac L. Chuang.
"Fixed-point quantum search with an optimal number of queries",
`arXiv:1409.3305 <https://arxiv.org/abs/1409.3305>`__, 2014.
```

John M. Martyn, Zane M. Rossi, Andrew K. Tan, Isaac L. Chuang.
“A Grand Unification of Quantum Algorithms”,
`PRX Quantum 2,040203 <https://arxiv.org/abs/2105.02859>`\_\_, 2021.

Dominic W. Berry, et al.
"Simulating Hamiltonian dynamics with a truncated Taylor series",
`arXiv:1412.4687 <https://arxiv.org/abs/1412.4687>`\_\_, 2014
