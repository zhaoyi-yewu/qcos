<!-- 由 ipynb2md.py 从 describing-quantum-computers.ipynb 转换 -->

# Describing quantum computers

This chapter will introduce the different mathematical objects and notations that we’re going to be using to describe quantum computers. Symbols, equations and specialist vocabulary allow us to communicate and work with maths in a very concise way, they’re incredibly powerful tools, but they also come at a cost; they are difficult to understand if you don’t know what all the symbols mean, and this can alienate people. To counter this, in this textbook, equations are interactive. You can move your mouse over symbols to see what they mean. We will also slowly sprinkle in some [esoteric](gloss:esoteric) words so you can start speaking the language of mathematics and quantum computing, and you can see explanations of these words by moving your mouse over these words too.

## Amplitudes

A classical probability is often represented by a [real number](gloss:real-number) between 0 and 1, but amplitudes also have a direction. A natural candidate to represent an amplitude is a [complex number](gloss:complex-number), as a complex number can also be completely described by both a magnitude and a direction, but in this course we will only work with amplitudes that can point in two directions (e.g. left and right) and we won’t worry about anything else.

![Image comparing amplitudes and probabilities](images/quantum-states/prob-vs-amp.svg)

This makes the maths a lot simpler, as we can now describe any amplitude as a number between -1 and +1; if the number is positive, the amplitude is facing forward, and if it's negative, it's facing backwards. It turns out that this is still enough to do interesting things!

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="intro-describing-0") -->

<!-- ::: .question -->

Which of these is a valid amplitude but _not_ a valid probability?

<!-- ::: -->

<!-- ::: .option(correct) -->

1. $-1$

<!-- ::: -->

<!-- ::: .option -->

2. $1/3$

<!-- ::: -->

<!-- ::: .option -->

3. $1.01$

<!-- ::: -->

<!-- ::: .option -->

3. $\\sqrt{-2}$

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

## State vectors

We saw in the last page that we can predict the behaviour of a quantum system by keeping track of the probability amplitudes for each outcome at each point in our computation. We also saw that, for n qubits, there are $2^n$ possible outcomes, and we can store these amplitudes in lists of length $2^n$ which we call vectors. Since these vectors describe the state of our qubits, we call them “state vectors”.

Here is an example of a state vector for a quantum computer with two qubits:

$$\\class{x-ket}{|x\\rangle} \\class{def-equal}{:=} \\begin{bmatrix}\\cssId{\_amp-0-0}{\\sqrt{\\tfrac{1}{2}}} \\ \\cssId{\_amp-1-0}{\\sqrt{\\tfrac{1}{2}}} \\ \\cssId{\_amp-2-0}{0} \\ \\cssId{\_amp-3-0}{0} \\end{bmatrix}$$

Spend some time reading the tooltips on the equation above, then answer the questions below.

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="intro-describing-1") -->

<!-- ::: .question -->

In the state vector above, what is the _amplitude_ of the outcome ‘01’?

<!-- ::: -->

<!-- ::: .option -->

1. $1$

<!-- ::: -->

<!-- ::: .option(correct) -->

2. $\\sqrt{\\tfrac{1}{2}}$

<!-- ::: -->

<!-- ::: .option -->

3. $1/2$

<!-- ::: -->

<!-- ::: .option -->

3. $0$

<!-- ::: -->

<!-- ::: -->

______________________________________________________________________

<!-- ::: q-quiz(goal="intro-describing-2") -->

<!-- ::: .question -->

If the state vector above described the state of some qubits, what would be the _probability_ of measuring ‘00’?

<!-- ::: -->

<!-- ::: .option -->

1. $1$

<!-- ::: -->

<!-- ::: .option -->

2. $\\sqrt{\\tfrac{1}{2}}$

<!-- ::: -->

<!-- ::: .option(correct) -->

3. $1/2$

<!-- ::: -->

<!-- ::: .option -->

3. $0$

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

## Adding and multiplying vectors

If you study other areas of mathematics, you’ll find that lots of things can be considered vectors. We’ve introduced vectors as ‘lists of numbers’, because this is how we will consider them both in this textbook and in Qiskit. But what separates a vector from any old list of numbers is that mathematicians decided on some well defined rules for adding two vectors, and for multiplying vectors by [scalars](gloss:scalar-gloss).

### Multiplying vectors by scalars

For example, here is a vector multiplied by a scalar:

$$
\\cssId{\_number-three}{3}
\\begin{bmatrix}
\\class{\_vec-el-0}{1} \\
\\class{\_vec-el-1}{2} \\
\\class{\_vec-el-2}{-1} \\
\\class{\_vec-el-3}{\\tfrac{1}{2}} \\
\\end{bmatrix}
\\class{equals}{=}
\\begin{bmatrix}
\\class{\_vec-el-0}{3} \\
\\class{\_vec-el-1}{6} \\
\\class{\_vec-el-2}{-3} \\
\\class{\_vec-el-3}{\\tfrac{3}{2}} \\
\\end{bmatrix}
$$

We can see that each element of the vector has been multiplied by 3. The more general rule for a vector with $N$ elements is:

$$
\\class{scalar}{s}
\\begin{bmatrix}
\\class{\_vec-el-0}{e_0} \\
\\class{\_vec-el-1}{e_1} \\
\\class{\_vec-el-2}{e_2} \\
\\class{dots}{\\vdots} \\
\\class{_vec-el-n}{e_{N-1}} \\
\\end{bmatrix}
\\class{equals}{=}
\\begin{bmatrix}
\\class{\_vec-el-0}{s\\times e_0} \\
\\class{\_vec-el-1}{s\\times e_1} \\
\\class{\_vec-el-2}{s\\times e_2} \\
\\class{dots}{\\vdots} \\
\\class{_vec-el-n}{s\\times e_{N-1}} \\
\\end{bmatrix}
$$

So we could have written the state vector $|x\\rangle$ we defined above more neatly like this:

$$
\\class{x-ket}{|x\\rangle} = \\class{scalar}{\\sqrt{\\tfrac{1}{2}}} \\begin{bmatrix}
\\cssId{\_amp-0-1}{1} \\
\\cssId{\_amp-1-1}{1} \\
\\cssId{\_amp-2-1}{0} \\
\\cssId{\_amp-3-1}{0} \\
\\end{bmatrix}
$$

### Adding two vectors

The second rule is for adding two vectors together. This is only defined when the two vectors have the same number of elements, and gives a new vector with the same number of elements. Here is the general rule:

$$
\\begin{bmatrix}
\\class{\_vec-el-0}{a_0} \\
\\class{\_vec-el-1}{a_1} \\
\\class{\_vec-el-2}{a_2} \\
\\class{\_vec-el-3}{a_3} \\
\\class{dots}{\\vdots} \\
\\class{_vec-el-n}{a_{N-1}} \\
\\end{bmatrix}
\+
\\begin{bmatrix}
\\class{\_vec-el-0}{b_0} \\
\\class{\_vec-el-1}{b_1} \\
\\class{\_vec-el-2}{b_2} \\
\\class{\_vec-el-3}{b_3} \\
\\class{dots}{\\vdots} \\
\\class{_vec-el-n}{b_{N-1}} \\
\\end{bmatrix}
\\class{equals}{=}
\\begin{bmatrix}
\\class{\_vec-el-0}{a_0 + b_0} \\
\\class{\_vec-el-1}{a_1 + b_1} \\
\\class{\_vec-el-2}{a_2 + b_2} \\
\\class{_vec-el-3}{a_3 + b_3} \\
\\class{dots}{\\vdots} \\
\\class{_vec-el-n}{a_{N-1} + b_{N-1}} \\
\\end{bmatrix}
$$

This means we can add and subtract vectors to make new vectors. For example, if we define the the vectors $|00\\rangle$ and $|01\\rangle$ like so:

$$
\\class{def-00}{|00\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{1} \\
\\class{\_amp-1-general}{0} \\
\\class{\_amp-2-general}{0} \\
\\class{\_amp-3-general}{0}
\\end{bmatrix},
\\quad
\\class{def-01}{|01\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{0} \\
\\class{\_amp-1-general}{1} \\
\\class{\_amp-2-general}{0} \\
\\class{\_amp-3-general}{0}
\\end{bmatrix}
$$

We can write $\\class{x-ket}{|x\\rangle}$ in the form:

$$\\class{x-ket}{|x\\rangle} = \\sqrt{\\tfrac{1}{2}}(\\class{def-00}{|00\\rangle} + \\class{def-01}{|01\\rangle})$$

We call adding quantum states like this “superposing” them, so we can say “$|x\\rangle$ is a superposition of the states $|00\\rangle$ and $|01\\rangle$.” In fact, it’s convention in quantum computing to define the computational basis states like so:

$$
\\class{def-00}{|00\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{1} \\
\\class{\_amp-1-general}{0} \\
\\class{\_amp-2-general}{0} \\
\\class{\_amp-3-general}{0}
\\end{bmatrix},
\\quad
\\class{def-01}{|01\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{0} \\
\\class{\_amp-1-general}{1} \\
\\class{\_amp-2-general}{0} \\
\\class{\_amp-3-general}{0}
\\end{bmatrix},
\\quad
\\class{def-10}{|10\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{0} \\
\\class{\_amp-1-general}{0} \\
\\class{\_amp-2-general}{1} \\
\\class{\_amp-3-general}{0}
\\end{bmatrix},
\\quad
\\class{def-11}{|11\\rangle} \\class{def-equal}{:=}
\\begin{bmatrix} \\class{\_amp-0-general}{0} \\
\\class{\_amp-1-general}{0} \\
\\class{\_amp-2-general}{0} \\
\\class{\_amp-3-general}{1}
\\end{bmatrix}
$$

And we can write any quantum state as a superposition of these state vectors, if we multiply each vector by the correct number and add them together:

$$
\\cssId{\_psi-ket}{|\\psi\\rangle} =
\\class{_amp-0-general}{a_{00}}\\class{def-00}{|00\\rangle}

- \\class{_amp-1-general}{a_{01}}\\class{def-01}{|01\\rangle}
- \\class{_amp-2-general}{a_{10}}\\class{def-10}{|10\\rangle}
- \\class{_amp-3-general}{a_{11}}\\class{def-11}{|11\\rangle} \\class{equals}{=}
  \\begin{bmatrix}
  \\class{_amp-0-general}{a_{00}} \\
  \\class{_amp-1-general}{a_{01}} \\
  \\class{_amp-2-general}{a_{10}} \\
  \\class{_amp-3-general}{a_{11}} \\
  \\end{bmatrix}
  $$

Since we can write any vector as a combination of these four vectors, we say these four vectors form a basis, which we will call the _computational basis_. The computational basis is not the only basis. For single qubits, a popular basis is formed by the vectors $\\class{plus-ket}{|{+}\\rangle}$ and $\\class{minus-ket}{|{-}\\rangle}$:

<!-- ::: column -->

![image showing both the |0>, |1> basis and the |+>, |-> basis on the same plane](images/quantum-states/basis.svg)

<!-- ::: column -->

$$
\\class{plus-ket}{|{+}\\rangle} =
\\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
\\class{\_sq-amp0}{1} \\
\\class{\_sq-amp1}{1}
\\end{bmatrix}
$$
$$
\\class{minus-ket}{|{-}\\rangle} =
\\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
\\class{\_sq-amp0}{1} \\
\\class{\_sq-amp1}{-1}
\\end{bmatrix}
$$

<!-- ::: -->

<!-- ::: q-block.exercise -->

### Try it

Find values for $\\alpha$, $\\beta$, $\\gamma$ and $\\delta$ such that these equations are true:

- $\\alpha|{+}\\rangle + \\beta|{-}\\rangle = |0\\rangle$
- $\\gamma|{+}\\rangle + \\delta|{-}\\rangle = |1\\rangle$

<!-- ::: -->

## How many different state vectors are there?

We know that we can represent any quantum state using vectors, but is any vector a valid quantum state? In our case, no; since we square our amplitudes to find the probability of outcomes occurring, we need these squares to add to one, otherwise it doesn't make sense.

$$
\\cssId{sum}{\\sum^{N-1}\_{i=0}} \\cssId{\_amp-i}{a_i}^2 = 1
$$

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="quiz2") -->

<!-- ::: .question -->

Which of these is a valid quantum state? (Try adding up the squared amplitudes.)

<!-- ::: -->

<!-- ::: .option(correct) -->

1. $\\sqrt{\\tfrac{1}{3}}\\begin{bmatrix} 1 \\\\ -1 \\\\ 1 \\\\ 0 \\end{bmatrix}$

<!-- ::: -->

<!-- ::: .option -->

2. $\\sqrt{\\tfrac{1}{2}}\\begin{bmatrix} 1 \\\\ -1 \\\\ -1 \\\\ 1 \\end{bmatrix}$

<!-- ::: -->

<!-- ::: .option -->

3. $\\tfrac{1}{2}\\begin{bmatrix} 1 \\\\ 1 \\end{bmatrix}$

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

Another factor is something we call "global phases" of state vector. Since we only know phase exists because of the interference effects it produces, we can only ever measure phase _differences_. If we rotated all the amplitudes in a state vector by the same amount, we'd still see the exact same behaviour.

<!-- ::: column -->

![image showing interference effects with different starting phases](images/quantum-states/global-phase-L.svg)

<!-- ::: column -->

![image showing interference effects with different starting phases](images/quantum-states/global-phase-R.svg)

<!-- ::: -->

For example, there is no experiment we could perform that would be able to distinguish between these two states:

<!-- ::: column -->

$$
|a\\rangle = \\sqrt{\\tfrac{1}{2}}\\begin{bmatrix} 1 \\ 0 \\ 0 \\ 1 \\end{bmatrix}
$$

<!-- ::: column -->

$$
-|a\\rangle = \\sqrt{\\tfrac{1}{2}}\\begin{bmatrix} -1 \\ 0 \\ 0 \\ -1 \\end{bmatrix}
$$

<!-- ::: -->

Because the differences between each of the amplitudes is the same. You could say these two vectors are different _mathematically_, but the same _physically_.

## Quantum operations

So now we know all about the different states our qubits can be in, it’s time to look at how we represent the operations that transform one state to another.

In the same way there is a transition probability that a certain action will transform a coin from heads to tails, there is a transition amplitude for each starting state and end state of our qubits. We can describe any quantum operations through these transition amplitudes.

![Image showing two state vectors before and after an operation](images/quantum-states/quantum-operation.svg)

So, what possible transformations are there? Say we have a starting state $|a\\rangle$ that’s transformed to a new state $|b\\rangle$. If we want our representation to cover every possible transformation, then each amplitude in $|a\\rangle$ must have a transition amplitude to each amplitude in $|b\\rangle$.

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="intro-describing-3") -->

<!-- ::: .question -->

An $n$-qubit state vector can contain up to $2^n$ amplitudes. What’s the largest number of transition amplitudes we’d need to represent any quantum operation on $n$ qubits?

<!-- ::: -->

<!-- ::: .option -->

1. $2\\cdot 2^n$

<!-- ::: -->

<!-- ::: .option(correct) -->

2. $(2^n)^2$

<!-- ::: -->

<!-- ::: .option -->

3. $2n$

<!-- ::: -->

<!-- ::: .option -->

3. $2^{2^n}$

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

Drawing lines like this is a bit of a messy way of doing it, so instead we can put all these numbers into a [matrix](gloss:matrix):

$$
\\cssId{u-gate}{U} =
\\begin{bmatrix}
\\class{_t_amp_00_00}{t_{00\\to 00}} & \\class{_t_amp_01_00}{t_{01\\to 00}} & \\class{_t_amp_10_00}{t_{10\\to 00}} & \\class{_t_amp_11_00}{t_{11\\to 00}} \\
\\class{_t_amp_00_01}{t_{00\\to 01}} & \\class{_t_amp_01_01}{t_{01\\to 01}} & \\class{_t_amp_10_01}{t_{10\\to 01}} & \\class{_t_amp_11_01}{t_{11\\to 01}} \\
\\class{_t_amp_00_10}{t_{00\\to 10}} & \\class{_t_amp_01_10}{t_{01\\to 10}} & \\class{_t_amp_10_10}{t_{10\\to 10}} & \\class{_t_amp_11_10}{t_{11\\to 10}} \\
\\class{_t_amp_00_11}{t_{00\\to 11}} & \\class{_t_amp_01_11}{t_{01\\to 11}} & \\class{_t_amp_10_11}{t_{10\\to 11}} & \\class{_t_amp_11_11}{t_{11\\to 11}} \\
\\end{bmatrix}
$$

For example, here is the matrix that represents the CNOT operation we saw in the atoms of computation:

$$
\\cssId{\_cnot-gate}{\\text{CNOT}} =
\\begin{bmatrix}
\\class{\_t_amp_00_00}{1} & \\class{\_t_amp_01_00}{0} & \\class{\_t_amp_10_00}{0} & \\class{\_t_amp_11_00}{0} \\
\\class{\_t_amp_00_01}{0} & \\class{\_t_amp_01_01}{0} & \\class{\_t_amp_10_01}{0} & \\class{\_t_amp_11_01}{1} \\
\\class{\_t_amp_00_10}{0} & \\class{\_t_amp_01_10}{0} & \\class{\_t_amp_10_10}{1} & \\class{\_t_amp_11_10}{0} \\
\\class{\_t_amp_00_11}{0} & \\class{\_t_amp_01_11}{1} & \\class{\_t_amp_10_11}{0} & \\class{\_t_amp_11_11}{0} \\
\\end{bmatrix}
$$

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="intro-maths-0") -->

<!-- ::: .question -->

What is the transition amplitude of the CNOT operation (as shown above) transforming the state $|10\\rangle$ to $|01\\rangle$?

<!-- ::: -->

<!-- ::: .option -->

1. $1$

<!-- ::: -->

<!-- ::: .option(correct) -->

2. $0$

<!-- ::: -->

<!-- ::: .option -->

3. $\\begin{bmatrix} 1 & 0 & 0 & 0\\end{bmatrix}$

<!-- ::: -->

<!-- ::: .option -->

3. $\\begin{bmatrix} 0 \\\\ 0 \\\\ 1 \\\\ 0\\end{bmatrix}$

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

And here is the matrix for the H-gate we saw in the previous page:

$$
H = \\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
\\class{\_t_amp_0_0}{1} & \\class{\_t_amp_1_0}{1} \\
\\class{\_t_amp_0_1}{1} & \\class{\_t_amp_1_1}{-1} \\
\\end{bmatrix}
$$

(we use the same rule for multiplying a matrix by a scalar as we do with vectors). And when we want to see what effect an operation will have on some qubits, we multiply each transition amplitude by the amplitude of each state in our input state vector, and then add up the amplitudes for each state to get our output state vector. This is exactly the same as multiplying along each branch in a probability (or amplitude) tree and adding up the total probabilities (or amplitudes) at the end.

For any mathematicians in the audience, this is just standard matrix multiplication.

$$
H|0\\rangle = \\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
\\class{\_t_amp_0_0}{1} & \\class{\_t_amp_1_0}{ 1} \\
\\class{\_t_amp_0_1}{1} & \\class{\_t_amp_1_1}{-1} \\
\\end{bmatrix}
\\begin{bmatrix}
\\class{\_sq-amp0}{1} \\
\\class{\_sq-amp1}{0} \\
\\end{bmatrix}
= \\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
(1 \\class{dot}{\\cdot} 1) & + & (1 \\class{dot}{\\cdot} 0) \\
(1 \\class{dot}{\\cdot} 1) & + & (-1 \\class{dot}{\\cdot} 0) \\
\\end{bmatrix}
= \\sqrt{\\tfrac{1}{2}}
\\begin{bmatrix}
\\class{\_sq-amp0}{1} \\
\\class{\_sq-amp1}{1} \\
\\end{bmatrix}
$$

![image showing how the H-gate transforms the state |0> into the state |+>](images/quantum-states/h-gate.svg)

## Rules of quantum operations

In the same way that not every vector is a valid state vector, not every matrix is a valid quantum operation. If a matrix is to make sense as a real operation, it needs to keep the total probability of the output states equal to 1. So for example, this couldn’t be a real operation:

$$
\\begin{bmatrix}
\\class{\_t_amp_0_0}{1} & \\class{\_t_amp_1_0}{0} \\
\\class{\_t_amp_0_1}{1} & \\class{\_t_amp_1_1}{0} \\
\\end{bmatrix}
$$

Because if it acts on the state $|0\\rangle$ we get:

# $$ \\begin{bmatrix} \\class{\_t_amp_0_0}{1} & \\class{\_t_amp_1_0}{0} \\ \\class{\_t_amp_0_1}{1} & \\class{\_t_amp_1_1}{0} \\ \\end{bmatrix}\\begin{bmatrix} 1 \\ 0 \\end{bmatrix}

\\begin{bmatrix} \\class{\_sq-amp0}{1} \\ \\class{\_sq-amp1}{1} \\end{bmatrix}
$$

and the total probabilities add to two, which doesn't make any sense. Alternatively, if it acted on the state $|1\\rangle$, then the total probabilities would add up to zero, which also doesn't make sense. To preserve the total probability in all cases, our operations need to be reversible. This means we can perform our quantum gates backwards to 'undo' them (remembering to reverse any rotations) and be left with the state we started with. We say matrices with this property are _unitary_. You will often see quantum gates referred to as 'unitaries' or 'unitary gates'.
