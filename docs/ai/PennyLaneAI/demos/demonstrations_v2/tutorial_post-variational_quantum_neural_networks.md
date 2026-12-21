<!-- 由 demo2md.py 从 tutorial_post-variational_quantum_neural_networks/demo.py 转换 -->

Post-variational quantum neural networks

You're sitting in front of your quantum computer, excitement buzzing through your veins as your
carefully crafted Ansatz for a variational algorithm is finally ready. But oh buttersticks —
after a few hundred iterations, your heart sinks as you realize you have encountered the dreaded barren plateau problem, where
gradients vanish and optimisation grinds to a halt. What now? Panic sets in, but then you remember the new technique
you read about. You reach into your toolbox and pull out the *post-variational strategy*. This approach shifts
parameters from the quantum computer to classical computers, ensuring the convergence to a local minimum. By combining
fixed quantum circuits with a classical neural network, you can enhance trainability and keep your
research on track.

This tutorial introduces post-variational quantum neural networks with example code from PennyLane and JAX.
We build variational and post-variational networks through a step-by-step process, and compare their
performance on the `digits dataset <https://archive.ics.uci.edu/dataset/81/pen+based+recognition+of+handwritten+digits>`\_\_.

|image1|

We compare the post-variational strategies to the conventional variational [quantum neural network](demos/tutorial_variational_classifier/) in the
table below.

This example demonstrates how to employ the post-variational quantum neural network on the classical
machine learning task of image classification. In this demo we will solve the problem of identifying handwritten
digits of twos and sixes and obtain training performance better than that of variational
algorithms. This dataset is chosen such that the differences between the variational and post-variational approach
are shown, but we note that the performances may vary for different datasets.

We will begin by training our models on the digits dataset, which we import using `sklearn`. The dataset has greyscale
images the size of $8\\times 8$ pixels. We partition $10%$ of the dataset for
testing.

A visualization of a few data points is shown below.

## Setting up the model

Here, we will create a simple quantum machine learning (QML) model for optimization. In particular:

- We will embed our data through a series of rotation gates, this is called the feature map.
- We will then have an ansatz of rotation gates with parameters' weights.

|image3|

|image4|

## Variational approach

In this example, the variational algorithm is having trouble finding a global minimum (and this
problem persists even if we do hyperparameter tuning). On the other hand, given the general applicability
and consequent hardness of finding suitable ansätze, we introduce three heursitical methods for building
the set of quantum circuits that make up post-variational quantum neural networks, namely the observable
construction heuristic, the ansatz expansion heuristic, and a hybrid of the two.

The observable construction heuristic removes the use of ansätze in the quantum and constructs measurements
directly on the quantum data embedded state.
For simplicity, we measure the data embedded state on different combinations of Pauli observables in this
Demo. We first define a series of $k$-local trial observables
$O_1, O_2, \\ldots , O_m$. After computing the quantum circuits, the measurement results are
then combined classically, where the optimal weights of each measurement are computed via feeding our
measurements through a classical multilayer perceptron.

For each image sample, we measure the output of the quantum circuit using the $k$-local observables
sequence, and perform logistic regression on these outputs. We do this for 1-local, 2-local and
3-local observables in the `for`-loop below.

Initialize lists to store training and testing accuracies for different localities.

We can see that the highest accuracy is achieved with the 3-local observables, which gives the
classical model the most information about the outputs of the circuit. However, this is much
more computationally resource heavy than its lower-locality counterparts. Note, however, that the
complexity of the observable construction method for local observables can be vastly decreased by
introducing the usage of classical shadows. [^huang2020predicting]

The ansatz expansion approach does model approximation by directly expanding the parameterised
ansatz into an ensemble of fixed ansätze. Starting from a variational ansatz, multiple
non-parameterized quantum circuits are constructed by Taylor expansion of the ansatz around a
suitably chosen initial setting of the parameters $\\theta_0$, which we set here as 0. Gradients and higher-order
derivatives of circuits then can be obtained by the [parameter-shift rule](/glossary/parameter_shift/).
The output sof the different circuits are then fed
into a classical neural network.

We construct the circuit and measure the top qubit with Pauli-Z.

For each image sample, we measure the outputs of each parameterised circuit for each feature, and
feed the outputs into a multilayer perceptron.

Initialize lists to store training and testing accuracies for different derivative orders.

Note that similar to the obsewrvable construction method, higher orders give higher testing accuracy.
However, it is similarly more computationally expensive to execute.

When taking the strategy of observable construction, one additionally may want to use ansatz
quantum circuits to increase the complexity of the model. Hence, we discuss a simple hybrid
strategy that combines both the usage of ansatz expansion and observable construction. For each
feature, we may first expand the ansatz with each of our parameters, then use each $k$-local
observable to conduct measurements.

Due to the high number of circuits that need to be computed with this strategy, one may choose to
further prune the circuits used in training, but this is not conducted in this demo.

Note that in our example, we have only tested 3 hybrid samples to reduce the running time of this
script, but one may choose to try other combinations of the 2 strategies to potentially obtain
better results.

Initialize matrices to store training and testing accuracies for different
combinations of locality and order.

Upon obtaining our hybrid results, we may now combine these results with that of the observable
construction and ansatz expansion methods, and plot all the post-variational strategies together on
a heatmap.

## Experimental results

## Conclusion

## References

```
M. Cerezo, A. Arrasmith, R. Babbush, S. C. Benjamin, S. Endo, K. Fujii,
J. R. McClean, K. Mitarai, X. Yuan, L. Cincio, and P. J. Coles,
Variational quantum algorithms,
`Nat. Rev. Phys. 3, 625, (2021) <https://doi.org/10.1038/s42254-021-00348-9>`__.


M. Schuld, V. Bergholm, C. Gogolin, J. Izaac, and N. Killoran,
Evaluating analytic gradients on quantum hardware,
`Phys. Rev. A. 99, 032331, (2019) <https://doi.org/10.1103/PhysRevA.99.032331>`__.


J. R. McClean, S. Boixo, V. N. Smelyanskiy, R. Babbush, and H. Neven,
Barren plateaus in quantum neural network training landscapes,
`Nat. Commun. 9, 4812, (2018) <https://doi.org/10.1038/s41467-018-07090-4>`__.


P.-W. Huang and P. Rebentrost,
Post-variational quantum neural networks (2024),
`arXiv:2307.10560 [quant-ph] <https://arxiv.org/abs/2307.10560>`__.


Y. Du, M.-H. Hsieh, T. Liu, and D. Tao,
Expressive power of parametrized quantum circuits,
`Phys. Rev. Res. 2, 033125 (2020) <https://doi.org/10.1103/PhysRevResearch.2.033125>`__.


H.-Y. Huang, R. Kueng, and J. Preskill,
Predicting many properties of a quantum system from very few measurements,
`Nat. Phys. 16, 1050–1057 (2020) <https://doi.org/10.1038/s41567-020-0932-7>`__.
```
