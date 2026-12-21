<!-- 由 demo2md.py 从 tutorial_contextuality/demo.py 转换 -->

Contextuality and inductive bias in QML

What machine learning problems are quantum computers likely to excel
at?

In the article *Contextuality and inductive bias in quantum machine
learning* [^paper] by Joseph Bowles,
Victoria J Wright, Máté Farkas, Nathan Killoran and Maria Schuld, we
look to contextuality for answers to this question.

Contextuality is a nonclassical phenomenon exhibited by quantum
systems, and it is necessary for computational advantage relative to
classical machines. To be a little more specific, we focus on the
framework of *generalized
contextuality* [^contextuality],
which was introduced by Robert Spekkens in 2004. We find learning
problems for which contextuality plays a key role, and these problems
may therefore be good areas where quantum machine learning algorithms
shine. In this demo we will:

- Describe a specific example of a contextuality-relevant problem that is based on the
  well-known rock-paper-scissors game, and
- Construct and train a quantum model that is tailored to the

Throughout the demo we will make use of JAX to vectorise and just-in-time compile
certain functions, which will speed things up. For more information on how to
combine JAX and PennyLane, see the PennyLane
`documentation <https://docs.pennylane.ai/en/stable/introduction/interfaces/jax.html>`\_\_.

![](../_static/demonstration_assets/contextuality/socialthumbnail_large_Contextuality.png)

Suppose we want to prepare the maximally mixed state of a single qubit,
with $\\rho = \\frac{1}{2}\\mathbb{I}.$ Although this corresponds to a
single density matrix, there are many ways we could prepare the state.
For example, we could mix the states $\\vert 0 \\rangle$ or
$\\vert 1 \\rangle$ with equal probability. Alternatively, we could
use the $X$ basis, and mix the states $\\vert + \\rangle$ or
$\\vert - \\rangle.$ Even though this may not strike us as particularly
strange, a remarkable coincidence is in fact going on here: an
experimentalist can perform two physically distinct procedures (namely,
preparing $\\rho$ in the $Z$ or $X$ basis), however it
is impossible to distinguish which procedure was performed, since they
both result in the same density matrix and therefore give identical
predictions for all future measurements.

Such a coincidence demands an explanation. Something that one might expect
is the following: the description of the experiment in terms of quantum
states is not the most fundamental, and there are in fact other states
(we’ll write them as $\\lambda$), that comprise our quantum states.
In contextuality these are called *ontic states*, although they also go
by the name of *hidden variables*. When we prepare a state
$\\vert 0 \\rangle$, $\\vert 1 \\rangle,$
$\\vert + \\rangle$, $\\vert - \\rangle,$ what is really going
on is that we prepare a mixture $P\_{\\vert 0 \\rangle}(\\lambda),$
$P\_{\\vert 1 \\rangle}(\\lambda),$
$P\_{\\vert + \\rangle}(\\lambda),$
$P\_{\\vert - \\rangle}(\\lambda)$ over the true ontic states. One may
imagine that the corresponding mixtures over the $\\lambda$ s are
the same for the $Z$ and $X$ basis preparation:

This is a rather natural explanation of our coincidence: the two
procedures are indistinguishable because they actually correspond to the
same mixture over the fundamental states $\\lambda.$ This sort of
explanation is called *non-contextual*, since the two mixtures do not
depend on the basis (that is, the context) in which the state is
prepared. It turns out that if one tries to apply this logic to all the
indistinguishabilities in quantum theory, one arrives at contradictions:
it simply cannot be done. For this reason we say that quantum theory is
a *contextual* theory.

In the paper we frame generalized contextuality in the machine learning
setting, which allows us to define what we mean by a contextual learning
model. In a nutshell, this definition demands that if a learning model
is non-contextual, then any indistinguishabilities in the model should
be explained in a non-contextual way similar to the above. This results
in constraints on the learning model, which limits their expressivity.
Since quantum models are contextual, they can of course go beyond these
constraints, and understanding when and how they do this may shed light
on the non-classical features that separate quantum models from
classical ones.

Below we describe a specific learning problem that demonstrates this
approach. As we will see, the corresponding indistinguishability relates
to an *inductive bias* of the learning model.

The learning problem we will consider involves three players
(we'll call them players 0, 1 and 2) playing a
variant of the rock-paper-scissors game with a referee.
The game goes as follows. In each round, a player can choose to play
either rock (R), paper (P) or scissors (S). Each player also has a
‘special’ action. For player 0 it is R, for player 1 it is P and for
player 2 it is S. The actions of the players are then compared pairwise,
with the following rules:

- If two players play different actions, then one player beats the

  paper, paper beats rock).

- If two players play the same action, the one who plays their special

  a draw.

A referee then decides the winners and the losers of that round: the
winners receive $$1$ and the losers lose $$1$ (we will
call this their *payoff* for that round).

Naturally, the more players a given player beats, the higher the
probability that they get a positive payoff. In particular, if we denote
the payoff of player $k$ by $y_k=\\pm1$ then

where $n^k\_{\\text{win}},$ $n^k\_{\\text{lose}}$ is the number
of players that player $k$ beats or loses to in that round. This
ensures that a player is certain to get a positive (or negative) payoff
if they beat (or lose) to everyone.

To make this concrete, we will construct three 3x3 matrices `A01`,
`A02`, `A12` which determine the rules for each pair of players.
`A01` contains the expected payoff values of player 0 when playing
against player 1. Using the rules of the game it looks as follows.

The matrices `A02` and `A12` are defined similarly.

We can also define the matrices `A10`, `A20`, `A21`. Since
switching the players corresponds to taking the transpose matrix and
a positive payoff for one player implies a negative for the other,
these matrices are given by
the negative of the transposed matrix:

Note that the above game is an example of a *zero-sum game*: if player 1 beats
player 2 then necessarily player 2 loses to player 1. This implies
$\\sum_k n^k\_{\\text{wins}}=\\sum_kn^k\_{\\text{lose}}$ and so in every
round we have

Here we construct a dataset based on the above game. Our data points
correspond to probability
distributions over possible actions: in the zero-sum game literature
these are called *strategies*.
For example, a strategy for player k is a
vector

where $a_k$ denotes player $k$\\ ’s action. We collect these
into a strategy matrix X

X = \\begin{pmatrix}
P(a_0=R) & P(a_0=P) & P(a_0=S) \\
P(a_1=R) & P(a_1=P) & P(a_1=S) \\
P(a_2=R) & P(a_2=P) & P(a_2=S) .
\\end{pmatrix}

The labels in our dataset correspond to payoff values $y_k$ of the
three players. Following the rules of probability we find that if the
players use strategies $x_0, x_1, x_2$ the expected values of
$n\_{\\text{wins}}^k - n\_{\\text{lose}}^k$ are given
by

Since we have seen that
$\\mathbb{E}(y_k) = \\frac{n^k\_{\\text{win}}-n^k\_{\\text{lose}}}{2}$
it follows that the probability for player $k$ to receive a
positive payoff given strategies $X$ is

Putting all this together we can write some code to generate the labels
for our data set.

Note that since strategies are probabilistic mixtures of actions, our
data labels satisfy a zero-sum condition

We can verify this using the payoff probability matrix `P` that we
used to sample the labels:

## The learning problem

## Building inductive bias into a quantum model

![](../_static/demonstration_assets/contextuality/model.png)

The second unitary is a *bias invariant layer*: it preserves the value
of $\\langle Z_0+Z_1+Z_2 \\rangle$ for all input states into the
layer. To achieve this, the generators of the unitaries in this layer
must commute with the operator $Z_0+Z_1+Z_2.$ For example the
operator $X\\otimes X + Y\\otimes Y + Z\\otimes Z$ (on any pair of
qubits) commutes with $Z_0+Z_1+Z_2$ and so a valid parameterised
gate could be

This kind of reasoning is an example of geometric quantum machine
learning (check out [^reptheory] and [^equivariant] or our own
[demo](demos/tutorial_geometric_qml) for an awesome introduction to the subject).
Below we construct the
bias invariant layer: note that all the generators commute with
$Z_0+Z_1+Z_2.$ The variables `blocks` and `layers` are model
hyperparameters that we will fix as `blocks=1` and `layers=2`.

With our `input_prep` and `bias_inv_layer` functions we can now
define our quantum model.

To investigate the effect of the encoded inductive bias, we will compare
this model to a generic model with the same data encoding and similar
number of parameters (46 vs 45 parameters).

**Warning**: Since we are using JAX it is important that our `model`
and `generic model` functions are functionally pure (read more
`here <https://jax.readthedocs.io/en/latest/notebooks/Common_Gotchas_in_JAX.html>`\_\_).
This means we cannot change the values of `blocks` or `layers` from
hereon since these values have been cached for JIT compilation.

To train the model we will minimise the negative log likelihood of the
labels given the data

Here $\\mathcal{P}\_k$ is the probability distribution of the
$k$ label from the model, $y_i^{(k)}$ is the kth element
of the payoff vector $\\vec{y}\_i$ in the dataset, and $N$ is
the size of the training dataset. We remark that
training the negative log likelihood is in some sense cheating, since
for large quantum circuits we don’t know how to estimate it efficiently.
As generative modeling in QML progresses, we can hope however that
scalable methods that approximate this type of training may appear.

For evaluation we will use the average KL divergence between the true
data distribution and the model distribution

To estimate this we sample a test set of strategies, calculate their
payoff probabilities, and estimate the above expectation via the sample
mean.

To optimise the model we make use of the JAX optimization library optax.
We will use the adam gradient descent optimizer.

We are now ready to generate a data set and optimize our models!

generate data

Let’s plot the average KL divergence and the negative log likelihood for
both models.

We see that the model that encodes the inductive bias achieves both a
lower training error and generalisation error, as can be expected.
Incorporating knowledge about the data into the model design is
generally a very good idea!

In this demo we have constructed a dataset whose structure is
connected to generalized contextuality, and have shown how to encode
this structure as an inductive bias of a quantum model class. As is
often the case, we saw that this approach outperforms a generic model
class that does not take this knowledge into account. As a general rule,
considerations like this should be at the front of one's mind when
building a quantum model for a specific task.

That is all for this demo. In our paper [^paper], it is also shown how models of
this kind can perform better than classical surrogate
models [^surrogates] at this specific task,
which further strengthens the claim that the inductive bias of the
quantum model is useful. For more information and to read more about the
link between contextuality and QML, check out the full paper.

## References

```
J. Bowles, V. J. Wright, M. Farkas, N. Killoran, M. Schuld
"Contextuality and inductive bias in quantum machine learning."
`arXiv:2302.01365 <https://arxiv.org/abs/2302.01365>`__, 2023.


R. W. Spekkens
"Contextuality for preparations, transformations, and unsharp measurements."
`Phys. Rev. A 71, 052108 <https://journals.aps.org/pra/abstract/10.1103/PhysRevA.71.052108>`__, 2005.


M. Ragone, P. Braccia, Q. T. Nguyen, L. Schatzki, P. J. Coles, F. Sauvage, M. Larocca, M. Cerezo
"Representation Theory for Geometric Quantum Machine Learning."
`arXiv:2210.07980 <https://arxiv.org/abs/2210.07980>`__, 2023.


Q. T. Nguyen, L. Schatzki, P. Braccia, M. Ragone, P. J. Coles, F. Sauvage, M. Larocca, M. Cerezo
"Theory for Equivariant Quantum Neural Networks."
`arXiv:2210.08566 <https://arxiv.org/abs/2210.08566>`__, 2022.


F. J. Schreiber, J. Eiser, J. J. Meyer
"Classical surrogates for quantum learning models."
`arXiv:2206.11740 <https://arxiv.org/abs/2206.11740>`__, 2022.
```
