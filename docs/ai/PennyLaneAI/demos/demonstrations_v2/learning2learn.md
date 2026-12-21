<!-- 由 demo2md.py 从 learning2learn/demo.py 转换 -->

Learning to learn with quantum neural networks

In this demo we recreate the architecture proposed
in *Learning to learn with quantum neural networks via
classical neural networks* [^l2l], using **PennyLane** and **TensorFlow**.
We use classical recurrent neural networks to assist
the optimization of variational quantum algorithms.

We start with a brief theoretical overview explaining the problem
and the setup used to solve it. After that, we deep dive into the
code to build a fully functioning model, ready to be further developed
or customized for your own needs. Without further ado, let’s begin!

## Problem: Optimization of Variational Quantum Algorithms

Recently, a big effort by the quantum computing community has been
devoted to the study of variational quantum algorithms (VQAs)
which leverage quantum circuits with fixed shape and tunable
parameters. The idea is similar to
classical neural networks, where the weights of the network are
optimized during training. Similarly, once the shape of the variational quantum
circuit is chosen — something that is very difficult and sensitive to
the particular task at hand — its tunable parameters are optimized
iteratively by minimizing a cost (or loss) function, which measures how
good the quantum algorithm is performing (see [^vqas] for a
thorough overview on VQAs).

A major challenge for VQAs relates to the optimization of tunable
parameters, which was shown to be a very hard task [^barren], [^vqas] .
Parameter initialization plays a key role in this scenario,
since initializing the parameters in the proximity of an optimal
solution leads to faster convergence and better results. Thus, a good initialization
strategy is crucial to promote the convergence of local optimizers to
local extrema and to select reasonably good local minima. By local
optimizer, we mean a procedure that moves from one solution to another
by small (local) changes in parameter space. These are opposed to global
search methods, which take into account large sections of
parameter space to propose a new solution.

One such strategy could come from the classical machine learning
literature.

## Solution: Classical Recurrent Neural Networks

By building on results from the *meta-learning* literature in machine learning,
authors in [^l2l] propose to use a Recurrent Neural Network (RNN)
as a black-box controller to optimize the parameters of
variational quantum algorithms, as shown in the figure below. The cost
function used is the expectation value $\\langle H \\rangle\_{\\boldsymbol{\\theta}} = \\langle \\psi\_{\\boldsymbol{\\theta}} | H | \\psi\_{\\boldsymbol{\\theta}}\\rangle$
of a Hamiltonian $H$ with respect to the parametrized state
$|\\psi\_\\boldsymbol{\\theta}\\rangle$ evolved by applying the variational quantum circuit to the zero state $|00\\cdots0\\rangle.$

![](../_static/demonstration_assets/learning2learn/HybridLSTM.png)

Given parameters $\\boldsymbol{\\theta}_{t-1}$ of the variational quantum circuit,
the cost function $y_{t-1},$ and the hidden state of the
classical network $\\boldsymbol{h}\_{t-1}$ at the previous time step, the
recurrent neural network proposes a new
guess for the parameters $\\boldsymbol{\\theta}\_t,$ which are
then fed into the quantum computer to evaluate the
cost function $y_t.$ By repeating this cycle a few times, and
by training the weights of the recurrent neural network to minimize
the loss function $y_t,$ a good initialization heuristic is
found for the parameters $\\boldsymbol{\\theta}$ of the variational
quantum circuit.

At a given iteration, the RNN receives as input the previous cost
function $y_t$ evaluated on the quantum computer, where
$y_t$ is the estimate of $\\langle H\\rangle\_{t},$ as well as
the parameters $\\boldsymbol{\\theta}\_t$ for which the variational
circuit was evaluated. The RNN at this time step also receives
information stored in its internal hidden state from the previous time
step $\\boldsymbol{h}\_t.$ The RNN itself has trainable parameters $\\phi,$
and hence it applies the parametrized mapping:

which generates a new suggestion for the variational parameters as well
as a new internal state.
Upon training the weights $\\phi,$ the RNN
eventually learns a good heuristic to suggest optimal parameters for the
quantum circuit.

Thus, by training on a dataset of graphs, the RNN can subsequently be used to
provide suggestions for starting points on new graphs! We are not directly optimizing the variational parameters of
the quantum circuit, but instead, we let the RNN figure out how to do that.
In this sense, we are learning (training the RNN) how to learn (how to optimize a variational quantum circuit).

**VQAs in focus: QAOA for MaxCut**

There are multiple VQAs for which this hybrid training routine could
be used, some of them directly analyzed in [^l2l]. In the
following, we focus on one such example, the
Quantum Approximate Optimization Algorithm (QAOA) for solving
the MaxCut problem [^maxcut]. Thus, referring to the picture above,
the shape of the variational circuit is the one dictated by the QAOA
ansatz, and such a quantum circuit is used to evaluate the cost
Hamiltonian $H$ of the MaxCut problem.
You can check out a great tutorial on
[how to use QAOA for solving graph problems](demos/tutorial_qaoa_intro).

**Importing the required packages**

During this tutorial, we will use
**PennyLane** for executing quantum circuits and for integrating
seamlessly with **TensorFlow**, which will be used for creating the RNN.

Quantum Machine Learning

## Generation of training data: graphs

The first step is to gather or
create a good dataset that will be used to train the model
and test its performance. In our case, we are analyzing MaxCut,
which deals with the problem of finding a good binary partition
of nodes in a graph such that the number of edges *cut* by such a
separation is maximized. We start by generating some
random graphs $G\_{n,p}$ where:

- $n$ is the number of nodes in each graph,
- $p$ is the probability of having an edge between two nodes.

An example of a random graph generated using the function
`generate_graphs` just defined:

Define parameters of the graphs

![](../_static/demonstration_assets/learning2learn/rendered_Graph0.png)

Before continuing, let’s see how to use these functions.

Create an instance of a QAOA circuit given a graph.

tf.Tensor(-3.193267957255582, shape=(), dtype=float64)

First of all, let’s define the elemental building block of the model,
an LSTM cell (see `TensorFlow documentation <https://www.tensorflow.org/api_docs/python/tf/keras/layers/LSTMCell>`\_\_
for further details).

Set the number of layers in the QAOA ansatz.
The higher the better in terms of performance, but it also gets more
computationally expensive. For simplicity, we stick to the single layer case.

Using the `qaoa_from_graph` function, we create a list
`graph_cost_list` containing the cost functions of a set of graphs.
You can see this as a preprocessing step of the data.

We create the QAOA MaxCut cost functions of some graphs

At this stage, we seek to reproduce the recurrent behavior depicted in
the picture above, outlining the functioning of an RNN as a black-box
optimizer. We do so by defining two functions:

- `rnn_iteration`: accounts for the computations happening on a single time step in the figure.
  It performs the calculation inside the CPU and evaluates the quantum circuit on the QPU to obtain
  the loss function for the current parameters.

- `recurrent_loop`: as the name suggests, it accounts for the creation of the recurrent loop
  of the model. In particular, it makes consecutive calls to the `rnn_iteration` function,
  where the outputs of a previous call are fed as inputs of the next call.

**The cost function**

A key part in the `recurrent_loop` function is given by the
definition of the variable `loss`. In order to drive the learning
procedure of the weights in the LSTM cell, a cost function is needed.
While in the original paper the authors suggest using a measure called
*observed improvement*, for simplicity here we use an easier cost
function $\\cal{L}(\\phi)$ defined as:

where ${\\bf y}\_t(\\phi) = (y_1, \\cdots, y_5)$ contains the
Hamiltonian cost functions from all iterations, and ${\\bf w}$ are
just some coefficients weighting the different steps in the recurrent
loop. In this case, we used ${\\bf w}=\\frac{1}{5} (0.1, 0.2, 0.3, 0.4, 0.5),$
to give more importance to the last steps rather than the initial steps.
Intuitively in this way the RNN is more free (low coefficient) to
explore a larger portion of parameter space during the first steps of
optimization, while it is constrained (high coefficient) to select an
optimal solution towards the end of the procedure. Note that one could
also use just the final cost function from the last iteration to drive
the training procedure of the RNN. However, using values also from
intermediate steps allows for a smoother suggestion routine, since even
non-optimal parameter suggestions from early steps are penalized using
$\\cal{L}(\\phi).$

We are now ready to start the training. In particular, we will perform a
stochastic gradient descent in the parameter space of the weights of the
LSTM cell. For each graph in the training set, we evaluate gradients and
update the weights accordingly. Then, we repeat this procedure for
multiple times (epochs).

Select an optimizer

Epoch 1
\> Graph 1/20 - Loss: -1.6641689538955688
\> Graph 6/20 - Loss: -1.4186843633651733
\> Graph 11/20 - Loss: -1.3757232427597046
\> Graph 16/20 - Loss: -1.294339656829834
\>> Mean Loss during epoch: -1.7352586269378663
Epoch 2
\> Graph 1/20 - Loss: -2.119091749191284
\> Graph 6/20 - Loss: -1.4789190292358398
\> Graph 11/20 - Loss: -1.3779840469360352
\> Graph 16/20 - Loss: -1.2963457107543945
\>> Mean Loss during epoch: -1.8252217948436738
Epoch 3
\> Graph 1/20 - Loss: -2.1322619915008545
\> Graph 6/20 - Loss: -1.459418535232544
\> Graph 11/20 - Loss: -1.390620470046997
\> Graph 16/20 - Loss: -1.3165746927261353
\>> Mean Loss during epoch: -1.8328069806098939
Epoch 4
\> Graph 1/20 - Loss: -2.1432175636291504
\> Graph 6/20 - Loss: -1.476362943649292
\> Graph 11/20 - Loss: -1.3938289880752563
\> Graph 16/20 - Loss: -1.3140206336975098
\>> Mean Loss during epoch: -1.8369774043560028
Epoch 5
\> Graph 1/20 - Loss: -2.1429405212402344
\> Graph 6/20 - Loss: -1.477513074874878
\> Graph 11/20 - Loss: -1.3909202814102173
\> Graph 16/20 - Loss: -1.315887689590454
\>> Mean Loss during epoch: -1.8371947884559632

## Results

Let’s see how to use the optimized RNN as an initializer for the angles
in the QAOA algorithm.

First, we pick a new graph, not present in the training dataset:

![](../_static/demonstration_assets/learning2learn/rendered_Graph1.png)

**Plot of the loss function**

We can plot these losses to see how well the RNN proposes new guesses for
the parameters.

![](../_static/demonstration_assets/learning2learn/rendered_LossLSTM.png)

That’s remarkable! The RNN learned to propose new parameters such that
the MaxCut cost is minimized very rapidly: in just a few iterations the
loss reaches a minimum. Actually, it takes just a single step for the LSTM
to find a very good minimum. In fact, due to the recurrent loop, the loss
in each time step is directly dependent on the previous ones, with the first
iteration thus having a lot of influence on the loss function defined above.
Changing the loss function, for example giving less importance to initial
steps and just focusing on the last one, leads to different optimization
behaviors, but with the same final results.

Step 1 - Loss = -4.1700805
Step 2 - Loss = -4.67503588
Step 3 - Loss = -5.09949909
Step 4 - Loss = -5.40388533
Step 5 - Loss = -5.59529203
Step 6 - Loss = -5.70495197
Step 7 - Loss = -5.7642561
Step 8 - Loss = -5.79533198
Step 9 - Loss = -5.81138752
Step 10 - Loss = -5.81966529
Step 11 - Loss = -5.82396722
Step 12 - Loss = -5.82624537
Step 13 - Loss = -5.82749126
Step 14 - Loss = -5.82820626
Step 15 - Loss = -5.82864379
Final cost function: -5.828932361904984
Optimized angles: \[[ 0.5865477 ]
[-0.3228858]\]

![](../_static/demonstration_assets/learning2learn/rendered_LossConfrontation.png)

## Final remarks

In this demo, we saw how to use a recurrent neural network
as a black-box optimizer to initialize the parameters in
a variational quantum circuit close to an optimal solution.
We connected MaxCut QAOA quantum circuits in PennyLane
with an LSTM built with TensorFlow, and we used a custom hybrid training
routine to optimize the whole network.

Such architecture proved itself to be a good candidate for the
initialization problem of Variational Quantum Algorithms, since it
reaches good optimal solutions in very few iterations. Besides, the
architecture is quite general since the same machinery can be used for
graphs having a generic number of nodes (see "Generalization Performances"
in the Appendix).

**What’s next?**

But the story does not end here. There are multiple ways this work could
be improved. Here are a few:

- Use the proposed architecture for VQAs other than QAOA for MaxCut.
  You can check the paper [^l2l] to get some inspiration.

- Scale up the simulation, using bigger graphs and longer recurrent
  loops.

- While working correctly, the training routine is quite basic and it

  *observed improvement* loss function, as used in the original paper
  [^l2l].

- Depending on the problem, you may wish to transform the functions
  `rnn_iteration` and `recurrent_loop` to actual `Keras Layers`

If you're interested, in the Appendix below you can find some more details
and insights about this model. Go check it out!

If you have any doubt, or wish to discuss about the project don’t
hesitate to contact me, I’ll be very happy to help you as much as I can
😁

Have a great quantum day!

## Appendix

In this appendix you can find further details about the Learning to Learn approach
introduced in this tutorial.

Generalization performances

```

A very interesting feature of this model, is that it can be
straightforwardly applied to graphs having a different number of nodes. In
fact, until now our analysis focused only on graphs with the same number
of nodes for ease of explanation, and there is no actual restriction in
this respect. The same machinery works fine for any graph, since the
number of QAOA parameters are only dependent on the number of layers in
the ansatz, and not on the number of qubits (equal to the number of
nodes in the graph) in the quantum circuit.

Thus, we might want to challenge our model to learn a good
initialization heuristic for a non-specific graph, with an arbitrary
number of nodes. For this purpose, let’s create a training dataset
containing graphs with a different number of nodes $n,$ taken in
the interval $n \in [7,9]$ (that is, our dataset now contains
graphs having either 7, 8 and 9 nodes).

So far, we have created an equally balanced dataset that contains graphs with
a different number of nodes. We now use this dataset to train the LSTM.


Select an optimizer

Epoch 1
       > Graph 1/15 - Loss: [[-1.4876363]]
       > Graph 6/15 - Loss: [[-1.8590403]]
       > Graph 11/15 - Loss: [[-1.7644017]]
       >> Mean Loss during epoch: -1.9704322338104248
       Epoch 2
       > Graph 1/15 - Loss: [[-1.8650053]]
       > Graph 6/15 - Loss: [[-1.9578737]]
       > Graph 11/15 - Loss: [[-1.8377447]]
       >> Mean Loss during epoch: -2.092947308222453
       Epoch 3
       > Graph 1/15 - Loss: [[-1.9009062]]
       > Graph 6/15 - Loss: [[-1.9726204]]
       > Graph 11/15 - Loss: [[-1.8668792]]
       >> Mean Loss during epoch: -2.1162660201390584

![](../_static/demonstration_assets/learning2learn/rendered_Graph10.png)

![](../_static/demonstration_assets/learning2learn/rendered_LossGeneralization.png)

![](../_static/demonstration_assets/learning2learn/rendered_LossLandscape.png)


Ideas for creating a Keras Layer and Keras Model
```

Definition of a `Keras Layer` containing a single pass through the
LSTM and the Quantum Circuit. That’s equivalent to the function
`rnn_iteration` from before.

Code for creating an actual `Keras Model` starting from the previous
layer definition.

Model: "functional_1"
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
Layer (type) Output Shape Param # Connected to
\==================================================================================================
input_1 (InputLayer) [(None, 1)] 0
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
input_2 (InputLayer) [(None, 2)] 0
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
input_3 (InputLayer) [(None, 2)] 0
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_
input_4 (InputLayer) [(None, 2)] 0
\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

```
                                    (None, 2),                     input_2[0][0]
                                    (None, 2),                     input_3[0][0]
                                    (None, 2)]                     input_4[0][0]
                                                                   qrnn[0][0]
                                                                   qrnn[0][1]
                                                                   qrnn[0][2]
                                                                   qrnn[0][3]
                                                                   qrnn[1][0]
                                                                   qrnn[1][1]
                                                                   qrnn[1][2]
                                                                   qrnn[1][3]
   __________________________________________________________________________________________________
   tf.math.multiply (TFOpLambda)   (1, 1)               0           qrnn[0][0]
   __________________________________________________________________________________________________
   tf.math.multiply_1 (TFOpLambda) (1, 1)               0           qrnn[1][0]
   __________________________________________________________________________________________________
   tf.math.multiply_2 (TFOpLambda) (1, 1)               0           qrnn[2][0]
   __________________________________________________________________________________________________
   average_147 (Average)           (1, 1)               0           tf.math.multiply[0][0]
                                                                   tf.math.multiply_1[0][0]
                                                                   tf.math.multiply_2[0][0]
   ==================================================================================================
   Total params: 48
   Trainable params: 48
   Non-trainable params: 0
```

Step 1 - Loss = \[[-1.5563084]\] - Cost = -4.762684301954701
Step 2 - Loss = \[[-1.5649065]\] - Cost = -4.799981173473755
Step 3 - Loss = \[[-1.5741502]\] - Cost = -4.840036354736862
Step 4 - Loss = \[[-1.5841404]\] - Cost = -4.883246647056216
Step 5 - Loss = \[[-1.5948243]\] - Cost = -4.929228976649736
Final Loss: \[[-1.5948243]\]
Final Outs:
\>out0: \[[-0.01041588 0.01016874]\]
\>out1: \[[-0.04530389 0.38148248]\]
\>out2: \[[-0.10258182 0.4134117 ]\]
\>Loss: \[[-1.5948243]\]
