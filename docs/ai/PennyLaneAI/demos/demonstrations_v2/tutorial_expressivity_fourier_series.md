<!-- 由 demo2md.py 从 tutorial_expressivity_fourier_series/demo.py 转换 -->

Quantum models as Fourier series

This demonstration is based on the paper *The effect of data encoding on
the expressive power of variational quantum machine learning models* by
`Schuld, Sweke, and Meyer (2020) <https://arxiv.org/abs/2008.08605>`\_\_ [^schuld2020].

![](../_static/demonstration_assets/expressivity_fourier_series/scheme_thumb.png)

## Background

The paper shows how such a quantum model can be written as a
Fourier-type sum of the form

As illustrated in the picture below (which is Figure 1 from the paper),
the "encoding Hamiltonians" in $S(x)$ determine the set
$\\Omega$ of available "frequencies", and the remainder of the
circuit, including the trainable parameters, determines the coefficients
$c\_{\\omega}.$

The paper demonstrates many of its findings for circuits in which
$\\mathcal{G}(x)$ is a single-qubit Pauli rotation gate. For
example, it shows that $r$ repetitions of a Pauli rotation-encoding
gate in "sequence" (on the same qubit, but with multiple layers $r=L$) or
in "parallel" (on $r$ different qubits, with $L=1$) creates a quantum
model that can be expressed as a *Fourier series* of the form

where $\\Omega = { -r, \\dots, -1, 0, 1, \\dots, r}$ is a spectrum
of consecutive integer-valued frequencies up to degree $r.$

As a result, we expect quantum models that encode an input $x$ by
$r$ Pauli rotations to only be able to fit Fourier series of at
most degree $r.$

The experiments below investigate this "Fourier-series"-like nature of
quantum models by showing how to reproduce the simulations underlying
Figures 3, 4 and 5 in Section II of the paper:

- **Figures 3 and 4** are function-fitting experiments, where quantum

  Fourier series up to a certain degree. As in the paper, we will use

- **Figure 5** plots the Fourier coefficients of randomly sampled

The code is presented so you can easily modify it in order to play
around with other settings and models. The settings used in the paper
are given in the various subsections.

## Part I: Fitting Fourier series with serial Pauli-rotation encoding

Define a target function

```

Let's have a look at it.

To reproduce the figures in the paper, you can use the following


    -  For the settings

       ::


           coeff0 = 0.1

       $g(x) = \sum_{n=-1}^1 c_{n} e^{-nix}$ from Figure 3 in the
       paper.

    -  To get the ground truth $g'(x) = \sum_{n=-2}^2 c_{n} e^{-nix}$


       ::


    -  The ground truth from Figure 4 can be reproduced by changing the


       ::


           coeff0 = 0.0

We now define the quantum model itself.

You can run the following cell multiple times, each time sampling
different weights, and therefore different quantum models.

No matter what weights are picked, the single qubit model for `L=1` will always be a sine function
of a fixed frequency. The weights merely influence the amplitude, y-shift, and phase of the sine.

This observation is formally derived in Section II.A of the paper.

Finally, let's look at the circuit we just created:

Fit the model to the target
```

To continue training, you may just run the above cell again. Once you
are happy, you can use the trained model to predict function values, and
compare them with the ground truth.

Let's also have a look at the cost during training.

With the initial settings and enough training steps, the quantum model
learns to fit the ground truth perfectly. This is expected, since
the number of Pauli-rotation-encoding gates and the degree of the
ground truth Fourier series are both one.

If the ground truth's degree is larger than the number of layers in the
quantum model, the fit will look much less accurate. And finally, we
also need to have the correct scaling of the data: if one of the models
changes the `scaling` parameter (which effectively scales the
frequencies), fitting does not work even with enough encoding
repetitions.

## Part II: Fitting Fourier series with parallel Pauli-rotation encoding

![](../_static/demonstration_assets/expressivity_fourier_series/parallel_model.png)

The ansatz is PennyLane's layer structure called
:class:`~.pennylane.templates.StronglyEntanglingLayers`, and as the name suggests, it has itself a
user-defined number of layers (which we will call "ansatz layers" to
avoid confusion).

Let's have a quick look at the ansatz itself for 3 qubits by making a
dummy circuit of 2 ansatz layers:

Now we define the actual quantum model.

Again, you can sample random weights and plot the model function:

Training the model

```

To reproduce the right column in Figure 4 from the paper, use the


When we use a trainable ansatz above, it is possible that even with
enough repetitions of the data-encoding Pauli rotation, the quantum
model cannot fit the circuit, since the expressivity of quantum models
also depends on the Fourier coefficients the model can create.

Figure 5 in [^schuld2020] shows Fourier coefficients
from quantum models sampled from a model family defined by an
ansatz for the trainable circuit block. For this we need a
function that numerically computes the Fourier coefficients of a
periodic function f with period $2 \pi.$

Define your quantum model
```

It will also be handy to define a function that samples different random
weights of the correct size for the model.

Now we can compute the first few Fourier coefficients for samples from
this model. The samples are created by randomly sampling different
parameters using the `random_weights()` function.

Let's plot the real vs. the imaginary part of the coefficients. As a
sanity check, the $c_0$ coefficient should be real, and therefore
have no contribution on the y-axis.

Playing around with different quantum models, you will find
that some quantum models create different distributions over
the coefficients than others. For example `BasicEntanglingLayers`
(with the default Pauli-X rotation) seems to have a structure
that forces the even Fourier coefficients to zero, while
`StronglyEntanglingLayers` will have a non-zero variance
for all supported coefficients.

Note also how the variance of the distribution decreases for growing
orders of the coefficients—an effect linked to the convergence of a
Fourier series.

Continuous-variable model

```

Ref. [^schuld2020] mentions that a phase rotation in
continuous-variable quantum computing has a spectrum that supports *all*
Fourier frequencies. To play with this model, we finally show you the
code for a continuous-variable circuit. For example, to see its Fourier
coefficients run the cell below, and then re-run the two cells above.

To find out what effect so-called "non-Gaussian" gates like the
    ``Kerr`` gate have, you need to install the
    `strawberryfields plugin <https://pennylane-sf.readthedocs.io/en/latest/>`_


```
