<!-- 由 demo2md.py 从 tutorial_qft_and_groups/demo.py 转换 -->

It's all about groups: From Fast Fourier Transforms to QFTs

Quantum Fourier Transforms (QFTs) are unitary operations that turn a quantum state $\\sum_x f(x) |x \\rangle$ of amplitudes $f(x)$ into
another quantum state whose amplitudes are the Fourier coefficients $\\hat{f}(x)$ of $f(x)$. They appear
literally everywhere in quantum computing: even if you're not interested in `Shor's algorithm <https://pennylane.ai/codebook/shors-algorithm/shors-algorithm>`\_\_, [hidden subgroup problems](demos/tutorial_period_finding),
[quantum phase estimation](demos/tutorial_qpe)
or [quantum arithmetics](demos/tutorial_qft_arithmetics),
you probably have worked with a circuit that applies Hadamard gates to each qubit.
Well, a layer of Hadamards is a Quantum Fourier Transform as well! The reason why you might not have appreciated this fact is that Hadamards do not form the
[famous QFT](demos/tutorial_qft) we know from Nielsen & Chuang's standard textbook. They move into a
Fourier basis nevertheless---only of a different *group*.

![](../_static/demonstration_assets/qft_groups/pennylane-demo-fft-to-qft-hadamard-image.png)

```
Figure 1. Applying Hadamards to each qubit is a Quantum Fourier Transform, but with respect to the "boolean" group $Z_2^n$.
```

Sometimes, knowing about the Fourier-theoretic interpretation of a quantum algorithm helps to understand what is
going on under the hood. But group theory comes with a lot of jargon that can be overwhelming at first. This demo
illuminates the fascinating link between (Quantum) Fourier Transforms and groups, for those who have
not taken a course in group theory yet.

We will see that a group can be used to *define* what a Fourier transform (and hence a Quantum Fourier Transform) is, a fact
that explains a lot of seemingly arbitrary assumptions in the standard Fourier transform.
Groups are also implicitly used to design one of the world's most important scientific subroutines, the *Fast Fourier Transform* (FFT),
which is an algorithmic implementation of a Fourier transform that is polynomially faster than the naive one. (This may not
sound like much to a quantum computing researcher, but the difference between quadratic and near-linear runtime is a game changer
when it comes to data analysis.) Lastly, it turns out [^Moore] that the group-based recipe of a Fast Fourier Transform
can be implemented in "quantum parallel", which offers a way to understand why QFTs are exponentially faster!

In short, groups are the fundamental structure behind quantum and classical Fourier transforms, and exploiting this
structure is one of the reasons we believe that quantum computers could change how humans process information!

But let us start with the basics...

The idea of Cooley-Tukey
+++++++++++++++++++++++++

Consider the Fourier transform of a function on $Z\_{6}$---which for all matters and purposes one can think of
as a function on the integers from 0 to 5:

$$
\\hat{f}(k) = \\sum\_{x=0}^5 f(x) e^{\\frac{2 \\pi i}{6} x k }
$$

The trick of the Cooley-Tukey algorithm is a change of variables such as this:

$$
\\begin{align}
x &\\rightarrow 3 x_1 + x_2, \\quad x_1 = 0,1, ;; x_2 = 0,1,2 \\
k &\\rightarrow 2k_2 + k_1, \\quad k_1 = 0,1,2 ;; k_2 = 0,1
\\end{align}
$$

Implicitly, we are representing the set of integers ${0,1,2,3,4,5}$ first as:

and then as:

While doubling the amount of variables, the
new variables run over fewer integers. This
will allow us to "chop" the full Fourier transform into Fourier transforms over $x_1, k_1$ only, and is the
secret of the runtime reduction.

Rewriting the Fourier transform in the new variables reads

$$
\\hat{f}(k_2, k_1) = \\frac{1}{\\sqrt{3}} \\sum\_{x_2=0}^2 e^{\\frac{2 \\pi i}{6} (2k_2+k_1) x_2} \\frac{1}{\\sqrt{2}} \\sum\_{x_1=0}^1 e^{\\frac{2 \\pi i}{2} x_1 k_1 } f(x_1, x_2).
$$

Besides some reordering, there is one slightly non-trivial identity we used above:

$$
e^{\\frac{2 \\pi i}{6} x_1 3(2k_2+k_1) } = e^{\\frac{2 \\pi i}{2} x_1k_1 } \\underbrace{e^{2 \\pi i x_1 k_2 }}\_{1} = e^{\\frac{2 \\pi i}{2} x_1 k_1 }.
$$

Essentially, the change in variables turns the Fourier basis function of period 6 into a Fourier basis function of period 2,
which makes the dependency on $k_2$ disappear. This effectively turns the Fourier transform into a sum of "smaller" Fourier transforms
over $3x_1$, namely ${0, 3}$, ${1, 4}$, and ${2, 5}$. These are combined with
an appropriate "twiddle factor" $e^{\\frac{2 \\pi i}{6} (2k_2+k_1) x_2}$ that weighs the building blocks.

We explicitly implement this with the function used at the very beginning:

Let's compare the result of this implementation to how we implemented the DFT before.

Quantifying the runtime gains
+++++++++++++++++++++++++++++

The FFT algorithm devises to compute $\\hat{f}(k) = \\hat{f}(2k_2+k_1)$ in two steps:

1. First, compute the terms in the inner sum, $\\tilde{f}(x_2, k_1) = \\sum\_{x_1=0}^1 e^{\\frac{2 \\pi i}{2} x_1 k_1 } f(3 x_1 + x_2)$

   There are 9 such terms (as we have 3 options to pick $k_1$ and 3 options to pick $x_2$). Each term requires

1. Second, combine the 9 terms using the outer sum $\\hat{f}(k_2, k_1) = \\sum\_{x_2=0}^2 e^{\\frac{2 \\pi i}{6} (2k_2+k_1) x_2} \\tilde{f}(k_1, x_2)$.
   This computes $2 \\cdot 3=6$ Fourier coefficients, and each has to sum over 3 terms (as $x_2$ runs over 3 values).
   Overall, there are 12 terms involved.

Together, the FFT algorithm includes 12 + 18 = 30 terms. The naive sum, instead, would compute the 6 Fourier coefficients
with a sum over 6 terms each, using $6 \\cdot 6=36$ terms altogether.

Of course, in this "mini" example the savings are not very
impressive. However, the overall scaling reduces from $O(N^2)$ to $O(N \\mathrm{log}N)$, which is a quadratic
speedup, and made it possible for the FFT to become one of the most important algorithms in science and engineering.

## From FFTs to QFTs

Well then, Fourier transforms are all about groups, and sometimes allow the construction of classical algorithms that
scale almost-linearly with the group size.
But we also claimed that
any FFT can be turned into a QFT which scales logarithmically in the group size.
In other words, there are efficient quantum algorithms that transform the amplitudes
of a quantum state according to any FFT.

The generic blueprint is explained in a paper from 2003 [^Moore] (when QFTs were all the rage in quantum computing).
Essentially, and following the example from before, we start with a quantum state of the form

where $| x_1 x_2 \\rangle$ encodes the two variables $3x_1 + x_2 = x$ in binary representation into
two different computational basis registers of sufficient size. From here, we first prepare a state that encodes
the intermediate functions $\\tilde{f}(k_1, x_2)$,

and then move from there to the final state

(Of course, this is just a didactic sketch, for example, we can be much more frugal with the number of qubits by
sharing the registers in a clever way.)
The crucial point is that the "smaller Fourier transforms", $\\tilde{f}(k_1, x_2)$, can be computed
and combined in quantum parallel!

You can also look closely at the standard textbook circuit for the QFT to recognise
the divide-and-conquer strategy
of the FFT: the algorithm acts recursively on subgroups and their cosets.

![](../_static/demonstration_assets/qft_groups/qft3.jpeg)

```
Figure 3. Circuit of the standard QFT for 3 qubits.
```

To see this, consider that the most significant bit in a binary representation of the cyclic group,
say $Z\_{2^3}$ of elements

"cuts" the integers into a
subgroup $Z\_{2^2}$ with elements

and its coset

Hence, applying gates to qubits 1, 2, 3, and then to
2, 3 and finally to qubit 3 implements an operation on smaller and smaller subgroups, working the divide-and-conquer
strategy backwards!

Furthermore, you should find it suspicious that the controlled operations introduce a phase that looks somewhat like a "twiddle factor" used
to combine the smaller Fourier transforms.
For example, the controlled operations in the blue box apply a phase
$e^{\\frac{2 \\pi i 2^0}{2^3} (2^1 q_2 + 2^0 q_3)}$ to the first qubit, where $q_2, q_3\\in {0,1}$ are
the respective states of the second and third qubit queried by the control.

And lastly, the Hadamard gate, which sums amplitudes,
combines the "smaller" Fourier transforms performed on the $q_1 = 0$ and $q_1=1$
branches together (with a phase that is taken into account by the previously tuned twiddle factor).

In short, and while the details are more complex than we can cover here, our favourite quantum subroutine, the
QFT, is nothing but a Fast Fourier Transform in parallel---enabled by groups!

## References
