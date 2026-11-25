<!-- 由 demo2md.py 从 tutorial_adversarial_attacks_QML/demo.py 转换 -->

This demo is based on the paper *A Comparative Analysis of Adversarial Robustness for Quantum and
Classical Machine Learning Models* [^Wendlinger] by M. Wendlinger, K. Tscharke and P. Debus, which dives into the
world of adversarial attacks on quantum computers to find relations to classical adversarial machine
learning. In the following, we briefly cover the necessary theoretical baselines of adversarial
attacks on classification networks before giving a hands-on example of how to construct such an
attack and how we can make QML models more robust. Let’s go!

![](../_static/demonstration_assets/adversarial_attacks_QML/QAML_overview.png)

## Why are adversarial attacks dangerous?

Machine learning (ML) is becoming essential in many security-critical applications, for example in
`cybersecurity <https://arxiv.org/abs/1901.03407>`_, the `medical sector <https://arxiv.org/abs/1606.05718>`_, or `autonomous vehicles <https://arxiv.org/abs/1604.07316>`\_. In cybersecurity, ML models are used,
amongst others, for malware detection or the prevention of attacks on networks. Given their critical
roles, any successful attack of these ML models can lead to severe consequences, ranging from
financial losses and privacy violations to threats to human life. As we have seen above, adversarial
attacks are imperceptible to humans, and hence difficult to detect. For this reason, it is essential
that ML models in security-critical applications are robust against these types of attacks.

`Quantum machine learning (QML) <[/whatisqml](https://pennylane.ai/whatisqml/)>`\_\_ has been shown to have theoretical advantages over classical ML methods [^Liu]
and is becoming increasingly popular. However, first works in this direction suggest that QML
suffers from the same vulnerabilities as classical ML [^Lu]. How the vulnerability of QML models
relates to classical models and how robust the models are in comparison is evaluated in [^Wendlinger]. But
enough talk, let’s see how we can actually attack a QML model!

Visualization of the dataset

```

As in the paper [^Wendlinger], we make use of the `PlusMinus <https://pennylane.ai/datasets/single-dataset/plus-minus>`_ dataset (available via `PennyLane Datasets <https://pennylane.ai/datasets/>`_), which serves as a good baseline for
evaluating a QML image classification model’s ability to find useful features in the input. It also
allows us to define the usefulness of attacks on the QML model while being low-dimensional enough to
perform scalable training (more info on the dataset can be found in [^Wendlinger]). It consists of four
classes of $16\times16$ pixel grayscale images which show one of the four symbols
$\{+,-,\vdash,\dashv\}.$ Below we visualize one sample of each class to get an understanding
of the dataset.

The data can be loaded directly from `PennyLane Datasets <https://pennylane.ai/datasets/>`_ for easy integration into PennyLane circuits and optimization code.


we can use the dataset hosted on PennyLane

Building the QML circuit for classification
```

We will make use of a [data-reuploading](demos/tutorial_data_reuploading_classifier) scheme to encode the 256 input pixels into the latent space
of the quantum classifier. To this end, the :class:`~pennylane.StronglyEntanglingLayers` template provides an
easy-to-use structure for the circuit design. The output of our classifier is a four-dimensional
vector resulting from Pauli Z oberservables along the first four qubits. These outputs (unnormalized
probability scores — i.e. logits) are then used in the `CrossEntropyLoss <https://pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html>`\_ function to optimize the
model parameters. Together with the PyTorch integration mentioned above, the classifier code looks
like the following:

### Hyperparameters

Training the classifier

```

The ’test’ set will be used as validation in each training step to verify the generalization
capabilities of our classifier.


### Hyperparameters ####

Evaluation - benign data
```

show accuracy

Let’s break stuff!

```

As described before, the mathematical notation for an adversarial attack is as follows:


This equation can be summarized in a simple step-by-step recipe. In basic terms, we
perform a forward and backward pass through the model and loss function (just like we do during
training) for the specific samples that we want to find perturbations for. The difference to
training steps is that the gradients we calculate are **with respect to the input features** of the
data samples. Using these gradients, we find the direction of ascent in the loss function (as we
want to force high losses, i.e. bad model performance for the specific samples). Finally, we clip
the delta (perturbations), such that they lie within the epsilon boundary we set beforehand (this is
just some hyperparameter which limits the attack strength). All of these steps can be seen in the
code below:


simple implementation of projected gradient descent (PGD) attack (without randomized starting points — cf. BIM)
for an introduction to PGD, see https://adversarial-ml-tutorial.org/adversarial_examples/#projected-gradient-descent

Evaluation — model under attack
```

We can see the devastating effect of a simple PGD (projected gradient descent) attack using a perturbation strength
$\\varepsilon=0.1,$ where the model misclassifies each of the four samples we used for
visualization of the dataset. For humans, the images are still very easily classifiable, the
perturbations look mostly like random noise added to the images. All in all, the accuracy of the
model for the perturbed trainset decreases to around $0.1,$ so almost all samples of the
dataset are misclassified!

Using the code above, you can try the attack on your own and check which samples are more robust
against attacks and which labels the model (wrongly) assigns to the data. The remaining question is:
Can we defend against such attacks? How can we train our (QML) models to be more robust against
adversarial attacks? This is a field of much active research and in general a very hard problem to
solve for different kinds of attacks, model architectures and input data, but a very simple approach
is given below.

Evaluation of the retrained model

```

We can see that the model now correctly classifies three out of the four perturbed input images. As
before, you can adapt the code above and test the retrained model for the whole dataset to see how
much the accuracy under attack improves overall.

## References
```
