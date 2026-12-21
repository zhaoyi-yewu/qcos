<!-- 由 demo2md.py 从 tutorial_quantum_dropout/demo.py 转换 -->

Are you struggling with overfitting while training Quantum Neural Networks (QNNs)?

In this demo, we show how to exploit the quantum version of the dropout technique to avoid the problem of
overfitting in overparametrized QNNs. What follows is based on the paper “A General
Approach to Dropout in Quantum Neural Networks” by F. Scala, et al. [^dropout].

![](../_static/demonstration_assets/quantum_dropout/socialthumbnail_large_QuantumDropout_2024-03-07.png)

## What is overfitting and dropout?

Neural Networks (NNs) usually require highly flexible models with lots of trainable parameters in
order to *learn* a certain underlying function (or data distribution).
However, being able to learn with low in-sample error is not enough; *generalization* — the ability to provide
good predictions on previously unseen data — is also desirable.

Highly expressive models may suffer from **overfitting**, which means that
they are trained too well on the training data, and as a result perform poorly on new, unseen
data. This happens because the model has learned the noise in the training data, rather than the
underlying pattern that is generalizable to new data.

**Dropout** is a common technique for classical Deep Neural Networks (DNNs) preventing computational units
from becoming too specialized and reducing the risk of overfitting [^Hinton2012], [^Srivastava2014]. It consists of randomly removing
neurons or connections *only during training* to block the flow of information. Once the
model is trained, the DNN is employed in its original form.

## Why dropout for Quantum Neural Networks?

Recently, it has been shown that the use of overparametrized QNN models
changes the optimization landscape by removing lots of local minima [^Kiani2020], [^Larocca2023]. On the one hand, this increased number of
parameters leads to faster and easier training, but on the other hand, it may drive
the model to overfit the data. This is also strictly related to the [repeated encoding](demos/tutorial_expressivity_fourier_series) of classical
data to achieve nonlinearity in the computation. This is why, inspired from classical DNNs, one
can think of applying some sort of dropout to QNNs. This would correspond to randomly dropping some
(groups of) parameterized gates during training to achieve better generalization.

## Quantum dropout of rotations in a sine regression

In this demo we will exploit quantum dropout to avoid overfitting during the regression of noisy
data originally coming from the *sinusoidal* function. In particular, we will randomly “drop”
rotations during the training phase. In practice, this will correspond to temporarily setting parameters to a value of 0.

Let’s start by importing Pennylane and `numpy` and fixing the random seed for reproducibility:

The circuit

````

Now we define the embedding of classical data and the variational ansatz that will then be combined
to construct our QNN. Dropout will happen inside the variational ansatz. Obtaining dropout with standard
Pennylane would be quite straightforward by means of some "if statements", but the training procedure
will take ages. Here we will leverage JAX in order to speed up the training process with
Just In Time (JIT) compilation. The drawback is that the definition of the variational ansatz becomes a
little elaborated, since JAX has its own language for conditional statements. For this purpose we
define two functions ``true_cond`` and ``false_cond`` to work with ``jax.lax.cond```, which is the JAX
conditional statement. See this [demo](demos/tutorial_How_to_optimize_QML_model_using_JAX_and_JAXopt)
for additional insights on how to optimize QNNs with JAX.

Practically speaking, rotation dropout will be performed by passing a list to the ansatz.
The single qubit rotations are applied depending on the values stored in this list:
if the value is negative the rotation is dropped (rotation dropout), otherwise it is applied.
How to produce this list will be explained later in this demo (see the ``make_dropout`` function).

And then we define the hyperparameters of our QNN, namely the number of qubits,
the number of sublayers in the variational ansatz (``inner_layers``) and the resulting
number of parameters per layer:

Now we actually build the QNN:

Let’s have a look at a single layer of our QNN:

We now build the model that we will employ for the regression task.
Since we want to have an overparametrized QNN, we will add 10 layers and we exploit
``JAX`` to speed the training up:

Dropping rotations
````

As anticipated, we need to set some random parameters to 0 at each optimization step. Given a layer
dropout rate $p_L$ (this will be called `layer_drop_rate`) and the gate dropout rate $p_G$
(this will be called `rot_drop_rate`), the probability $p$ that a
gate is dropped in a layer can be calculated with the conditioned probability law:

p=p(A\\cap B)=p(A|B)p(B)=p_Gp_L

where $B$ represents the selection of a specific layer and
$A$ the selection of a specific gate within the chosen layer.

In the following cell we define a function that produces the list of the indices of rotation gates that
are kept. For gates which are dropped, the value `-1` is assigned to the corresponding index. The structure of the list
is nested; we have one list per `inner_layer` inside one list per each layer, all contained in another list.
This function will be called at each iteration.

We can check the output of the `make_dropout` function:

setting the drop probability

Noisy sinusoidal function

```

To test the effectiveness of the dropout technique, we will use a prototypical dataset
with which it is very easy to overfit: the sinusoidal function. We produce some
points according to the $\sin$ function and then we add some white Gaussian noise
(noise that follows a normal distribution) $\epsilon.$ The noise is essential to obtain overfitting;
when our model is extremely expressive, it is capable of exactly fit each point and some parameters
become hyper-specialized in recognizing the noisy features. This makes predictions on new unseen
data difficult, since the overfitting model did not learn the true underlying data distribution.
The dropout technique will help in avoiding co-adaptation and hyper-specialization,
effectively reducing overfitting.

Since our circuit is only able to provide outputs in the range $[-1,1],$ we rescale all the
noisy data within this range. To do this we leverage the `MinMaxScaler` from `sklearn`.
It is common practice to fit the scaler only from training data and then apply it also to the
test. The reason behind this is that in general one only has knowledge about the training dataset.
(If the training dataset is not exhaustively representative of the underlying distribution,
this preprocessing may lead to some outliers in the test set to be scaled out of the desired range.)

Optimization
~~~~~~~~~~~~

At this point we have to set the hyperparameters of the optimization, namely the number of epochs, the
learning rate, and the optimizer:

We define the cost function as the Mean Square Error:

## Training the model

And now we can try to train the model. We execute different runs of the training to understand the
average behaviour of quantum dropout. To see the effect of dropout we can set different values of
``layer_drop_rate`` and ``rot_drop_rate``:

## Performance evaluation

Let’s compare the difference in performance with a plot:

On the left you can see that without dropout there is a deep minimization of the training loss,
moderate values of dropout converge, whereas high drop probabilities impede any learning. On
the right, we can see the difference in generalization during the optimization process. Standard
training without dropout initially reaches a low value of generalization error, but as the
model starts to learn the noise in the training data (overfitting), the generalization error grows
back. Oppositely, moderate values of dropout enable generalization errors comparable to the respective
training ones. As the learning is not successful for elevated drop probabilities, the generalization
error is huge. It is interesting to notice that the “not-learning” error is very close to the final
error of the QNN trained without dropout.

Hence, one can conclude that low values of dropout greatly improve the generalization performance of
the model and remove overfitting, even if the randomness of the technique inevitably makes the
training a little noisy. On the other hand, high drop probabilities only hinder the training
process.

Validation
~~~~~~~~~~

To validate the technique we can also check how the model predicts in the whole $[-1,1]$ range
with and without quantum dropout.

The model without dropout overfits the noisy data by trying to exactly predict each of them,
whereas dropout actually mitigates overfitting and makes the approximation of the underlying sinusoidal
function way smoother.

## Conclusion
In this demo, we explained the basic idea behind quantum dropout and
how to avoid overfitting by randomly "dropping" some rotation gates
of a QNN during the training phase. We invite you to check out the paper [^dropout]
for more dropout techniques and additional analysis. Try it yourself and develop new
dropout strategies.


## References
```
