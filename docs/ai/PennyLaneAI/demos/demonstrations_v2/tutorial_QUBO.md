<!-- 由 demo2md.py 从 tutorial_QUBO/demo.py 转换 -->

## Combinatorial Optimization Problems

Combinatorial optimization problems involve finding the
best way to arrange a set of objects or values to achieve a specific goal. The word ‘combinatorial’
refers to the fact that we are dealing with combinations of objects, while ‘optimization’ means
that we are trying to find the best possible arrangement of them.

Let’s start with a basic example. Imagine we have 5 items ⚽️, 💻, 📸, 📚, and 🎸 and we would love
to bring all of them with us. Unfortunately, our knapsack does not fit
all of them 😔. So we need to find the best way to bring the most important items with us.

This is an example of the infamous *Knapsack Problem.* From our problem statement, we know
that we need to maximize the value of the most important items. So we need to assign a value based
on the importance the items have to us:

Additionally, we know that we the knapsack has limited space. For simplicity, let’s assume
there is a limit to the weight it can hold. So we need to assign an estimate of the weight of each
item:

Finally, we need to know the maximum weight we can bring in the knapsack:

Now we have well-defined optimization problem to work with. Let’s start with the easiest way to solve it, i.e.,
by trying all possible combinations of the items. But the number of combinations is equal to $2^n$ where $n$
is the number of items. Why is this the case? For each item, we have two options—“1”
if we bring the item and “0” otherwise. With 2 options for each item and 5 items to choose from, we have
$2 \\cdot 2 \\cdot 2 \\cdot 2 \\cdot 2 = 2^5 = 32$ combinations in our case. For each of these cases, we calculate the sum
of the values and the sum of the weights, selecting the one that fulfills the maximum weight constraint and
has the largest sum of values (this is the optimization step).
Now, let's write some code to solve the Knapsack problem with this brute-force method!

That was easy, right? But what if we have larger cases like 10, 50, or 100? Just to see how this
scales, suppose it takes 1 ns to try one case.

Guess we don’t have the time to try all the possible solutions for 100 items 😅! Thankfully,
we don't need to — there are algorithms to find good solutions to combinatorial
optimization problems, and maybe one day we will show that one of these algorithms is quantum. So
let’s continue with our quest 🫡.

Our next step is to represent our problem mathematically. First, we represent our items by binary
variables $x_i$ that take the value $1$ if we bring the $i$-th item and $0$ otherwise. Next, we know that we want to **maximize**
the value of the items carried, so let’s create a function $f(\\mathrm{x})$ with these
characteristics. To do so, we assign the variables $x_i$ to each of the items
$\\mathrm{x} = {x_0:⚽️ , x_1:💻, x_2:📸, x_3:📚, x_4:🎸},$ multiply each variable by the corresponding item value, and define a function that calculates the weighted sum
value of the item:

This function, called the `objective function`, represents the value of the items we can
transport. Usually, solvers `minimize functions <https://en.wikipedia.org/wiki/Mathematical_optimization>`\_\_, so a simple trick in our case is to minimize the
negative of our function (which ends up being maximizing our original function 🤪)

We can write our equation above using the general form of the `QUBO representation <https://en.wikipedia.org/wiki/Quadratic_unconstrained_binary_optimization>`\_\_, i.e.,
using an upper triangular matrix $Q \\in \\mathbb{R}^{n \\ \\mathrm{x} \\ n}:$

where $\\mathrm{x}$ is a vector representing the items of our problem. Note that
$x_i x_i = x_i$ for binary variables. Let's look at an example of how to calculate the $\\mathrm{x}^TQ \\mathrm{x}$ above:

But just with this function, we cannot solve the problem. We also need the weight restriction. Based
on our variables, the weight list (items_weight = {“⚽️”: $3$, “💻”: $11$, “📸”: $14$, “📚”: $19,$ “🎸”: $5$}), and
the knapsack maximum weight (maximum_weight $W = 26$), we can construct our constraint

Here comes a crucial step in the solution of the problem: we need to find a way to combine our
*objective function* with this *inequality constraint*. One common method is to include the
constraint as a **penalty** term in the objective function. This penalty term should be
zero when the total weight of the items is less or equal to 26 and large otherwise. So to make them
zero in the range of validity of the constraint, the usual approach is to use *slack variables*.
There is an alternative method that has shown to perform better, called
`unbalanced penalization <https://arxiv.org/pdf/2211.13914.pdf>`\_ , but we present this method
later 😉.

The slack variable is an auxiliary variable that allows us to convert inequality constraints into equality
constraints. The slack variable $S$ represents the amount by which the left-hand side of the
inequality falls short of the right-hand side. If the left-hand side is less than the right-hand
side, then $S$ will be positive and equal to the difference between the two sides. In our case

where $0 \\le S \\le 26.$ But let’s take this slowly because we can get lost here, so let’s see
this with some examples:

- Imagine this case. No item is selected {$x_0$: $0$, $x_1$: $0$, $x_2$: $0,$
  $x_3$: $0,$ $x_4$: $0$}, so the overall weight is zero (a valid solution) and the equality

- Now, what if we bring ⚽️ and 📚 {$x_0$: $1$, $x_1$: $0$, $x_2$: $0$, $x_3$: $1,$
  $x_4$: $0$}. In this case, the overall weight is $3+19=22$ (a valid solution) and the equality

- Finally, what if we try to bring all the items {$x_0$: $1$, $x_1$: $1$, $x_2:$ $1,$
  $x_3$: $1,$ $x_4:$ $1$}, the total weight, in this case, is $3+11+14+19+5=52$ (not a valid
  solution), to fulfill the constraint, we need $52 + S = 26 \\rightarrow S=-26$ but the slack

Excellent, now we have a way to represent the inequality constraint. Two further steps are needed.
First, the slack variable has to be represented in binary form so we can cast it as a sum

where $N = \\lfloor\\log_2(\\max S)\\rfloor + 1.$ In our case
$N = \\lfloor\\log_2(26)\\rfloor + 1 = 5.$ We need 5 binary variables to represent the range
of our $S$ variable.

To compact our equation later, let’s rename our slack variables by $s_0=x_5$, $s_1=x_6,$
$s_3=x_7$, $s_4=x_8,$ and $s_5=x_9.$ Then we have

For example, if we need to represent the second case above (⚽️, 📚),
$S = 4 \\rightarrow{x_5:0, x_6:0,x_7:1,x_8:0, x_9:0}.$

We are almost done in our quest to represent our problem in such a way that our quantum computer can
manage it. The last step is to add the penalty term, a usual choice for it is to use a
quadratic penalty

Note that this is simply the difference between the left- and right-hand sides of equation $(4).$ With this
expression, the condition is satisfied only when the term inside the parentheses is zero.
$\\lambda$ is a penalty coefficient that we must tune to make that the constraint will always
be fulfilled.

Now, the objective function can be given by:

or, compacted,

where $v_i$ and $w_i$ are the value and weight of the $i$-th item. Because of
the square in the second term, some $x_i x_i$ terms show up. We can apply the property
$x_i x_i = x_i$ (if $x_i = 0 \\rightarrow x_ix_i = 0\\cdot0 = 0$ or
$x_i = 1 \\rightarrow x_ix_i = 1\\cdot1 = 1$).

The quadratic term on the right-hand side of equation $(7)$ can be rewritten as

where $w_i$ represent the weights for the items and $2^k$ for the slack variables. We
can combine equations $(7)$ and $(8)$ to get the terms of the matrix $Q.$ So we end up with

The term $\\lambda W^2$ is only an offset value that does not affect the optimization result
and can be added after the optimization to represent the right cost. Let's see how it looks
like in our particular example.

## QAOA

We use QAOA `[1] <https://arxiv.org/pdf/1411.4028.pdf>`\_\_ to find the solution to our Knapsack
Problem ([read this demo](demos/tutorial_qaoa_intro) for a more detailed explanation
of the QAOA algorithm). In this case, the cost Hamiltonian, $H_c(Z),$ obtained from the QUBO
formulation is translated into a parametric unitary gate given by

```
   U(H_c, \gamma_i)=e^{-i \gamma_i H_c},\tag{11}


   U(H_c, \gamma_i)=e^{-i \gamma_i \left( \sum_{i<j}^{n-1} J_{ij}Z_iZ_j + \sum_{i}^{n-1} h_iZ_i\right)},
```

where $\\gamma_i \\in {1,..., p}$ is a set of $p$ parameters to be optimized, the term
$e^{-i\\gamma_i J\_{ij}Z_iZ_j}$ is implemented in a quantum circuit using a
$RZZ(2\\gamma_iJ\_{ij})$ gate, and $e^{-i\\gamma_i h_iZ_i}$ using a $RZ(2\\gamma_ih_i)$
gate.

The mixer operator applied is

```
   U(B, \beta_i)=e^{i \beta_i X},\tag{12}
```

where $\\beta_i$ is the second parameter that must be optimized and
$X = \\sum\_{i=1}^n \\sigma_i^x$ with $\\sigma_i^x$ the Pauli-$X$ matrix. We implement Eq.
$(12)$ with $R_X(-2\\beta_i) = e^{i \\beta_i \\sigma_x}$ gates applied to each qubit. We repeat this
sequence of gates $p$ times.

----------------------------- QAOA circuit ------------------------------------

The second thing we must consider is the initialization of the $\\beta_i$ and $\\gamma_i$
parameters and the subsequent classical optimization of these parameters. Alternatively, we can think
of QAOA as a Trotterization of the `quantum adiabatic algorithm <https://openqaoa.entropicalabs.com/parametrization/annealing-parametrization/>`\_\_. We
start in the ground state $|+\\rangle ^{\\otimes n}$ of the mixer Hamiltonian $X$ and move
to the ground state of the cost Hamiltonian $H_c$ slowly enough to always be close to the
ground state of the Hamiltonian. How slow? In our case the rate is determined by the number of layers
$p.$ We can adopt this principle and initialize the $\\beta_i$ and $\\gamma_i$ in
this way, moving $\\beta_i$ from $1$ to $0$ and $\\gamma_i$ from $0$ to $1.$ With this approach,
we can skip the optimization part in QAOA.

This Figure shows the annealing schedule we will use in our QAOA protocol. The y-axis represents the
angle in radians and the x-axis represents the i-th layer of QAOA, from $0$ to $9$ for a total of $p=10$ layers.

As you can see, only a few samples from the 5000 shots give us the right answer, there are only
$2^5 = 32$ options. Randomly guessing the solution will give us on average $5000/32 \\approx 156$
optimal solutions. Why don’t we get good results using QAOA? Maybe we can blame the algorithm
or we look deeper— it turns out our encoding method is really bad. Randomly guessing using the whole set of
variables ($5$ items + $5$ slack) $2^{10} = 1024$ options, $5000/1024 \\approx 5.$ So in fact we have a
tiny improvement.

We have improved the QAOA solution by encoding our QUBO wisely, with almost 2000 out of the 5000 samples
being the optimal solution. Below, we compare the two different methods to encode the problem. The
x-axis is the value of the items we bring based on the optimization (the larger the better) and the
y-axis is the number of samples with that value (in log scale to observe the slack variables
approach). In this sense, QAOA is pointing to the optimal and suboptimal solutions.

## Quantum Annealing Solution

The histogram below shows the results of both encodings on D-Wave Advantage. Once again, we prove
that depending on the encoding method for our problem, we get good or bad results.

## Conclusion

We have come to the end of this demo. We have covered the definition of combinatorial optimization problems
and how to formulate one of them, the Knapsack Problem, using QUBO, and two different encodings: slack
variables and unbalanced penalization. Then, we solved them using optimization-free QAOA and QA. Now,
it’s your turn to experiment with QAOA! If you need some inspiration:

- Look at the `OpenQAOA <https://openqaoa.entropicalabs.com/>`\_\_ set of problems. There are plenty of them like bin packing,

- Play around with larger problems.

## References

[1] Farhi, E., Goldstone, J., & Gutmann, S. (2014). A Quantum Approximate Optimization Algorithm.
http://arxiv.org/abs/1411.4028

[2] Montanez-Barrera, A., Willsch, D., A., Maldonado-Romo, & Michielsen, K. (2022). Unbalanced
penalization: A new approach to encode inequality constraints of combinatorial problems for quantum
optimization algorithms. http://arxiv.org/abs/2211.13914

[3] Montanez-Barrera, J. A., Heuvel, P. van den, Willsch, D., & Michielsen, K. (2023). Improving
Performance in Combinatorial Optimization Problems with Inequality Constraints: An Evaluation of the
Unbalanced Penalization Method on D-Wave Advantage. https://doi.org/10.1109/QCE57702.2023.00067
