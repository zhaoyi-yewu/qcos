<!-- 由 demo2md.py 从 tutorial_quantum_gans/demo.py 转换 -->

Quantum GANs

In this tutorial, we will explore quantum GANs to generate hand-written
digits of zero. We will first cover the theory of the classical case,
then extend to a quantum method recently proposed in the literature. If
you have no experience with GANs, particularly in PyTorch, you might
find `PyTorch's tutorial <https://pytorch.org/tutorials/beginner/dcgan_faces_tutorial.html>`\_\_
useful since it serves as the foundation for what is to follow.

The goal of generative adversarial networks (GANs) [^goodfellow2014] is to generate
data that resembles the original data used in training. To achieve this,
we train two neural networks simultaneously: a generator and a
discriminator. The job of the generator is to create fake data which
imitates the real training dataset. On the otherhand, the discriminator
acts like a detective trying to discern real from fake data. During the
training process, both players iteratively improve with one another. By
the end, the generator should hopefully generate new data very similar
to the training dataset.

Specifically, the training dataset represents samples drawn from some
unknown data distribution $P\_{data},$ and the generator has the
job of trying to capture this distribution. The generator, $G,$
starts from some initial latent distribution, $P_z,$ and maps it
to $P_g = G(P_z).$ The best solution would be for
$P_g = P\_{data}.$ However, this point is rarely achieved in
practice apart from in the most simple tasks.

Both the discriminator, $D$, and generator, $G,$ play in a
2-player minimax game. The discriminator tries to maximise the
probability of discerning real from fake data, while the generator tries
to minimise the same probability. The value function for the game is
summarised by,

\\begin{align}
\\min_G \\max_D V(D,G) &= \\mathbb{E}_{\\boldsymbol{x}\\sim p_{data}}[\\log D(\\boldsymbol{x})] \\
& ~~ + \\mathbb{E}_{\\boldsymbol{z}\\sim p_{\\boldsymbol{z}}}[\\log(1 - D(G(\\boldsymbol{z}))]
\\end{align}

- $\\boldsymbol{x}:$ real data sample

- $\\boldsymbol{z}:$ latent vector

- $D(\\boldsymbol{x}):$ probability of the discriminator

- $G(\\boldsymbol{z}):$ fake data

- $D(G(\\boldsymbol{z})):$ probability of discriminator

In practice, the two networks are trained iteratively, each with
a separate loss function to be minimised,

where $y$ is a binary label for real ($y=1$) or fake
($y=0$) data. In practice, generator training is shown to be more
stable [^goodfellow2014] when made to maximise $\\log(D(G(z)))$ instead of
minimising $\\log(1-D(G(z))).$ Hence, the generator loss function to
be minimised becomes,

In this tutorial, we re-create one of the quantum GAN methods presented
by Huang et al. \[^huang2020\]: the patch method. This method uses several quantum
generators, with each sub-generator, $G^{(i)},$ responsible for
constructing a small patch of the final image. The final image is
constructed by concatenting all of the patches together as shown below.

![](../_static/demonstration_assets/quantum_gans/patch.jpeg)

The main advantage of this method is that it is particularly suited to
situations where the number of available qubits are limited. The same
quantum device can be used for each sub-generator in an iterative
fashion, or execution of the generators can be parallelised across
multiple devices.

In this tutorial, parenthesised superscripts are used to denote

## Data

Next we define some variables and create the dataloader instance.

Let's visualize some of the data.

## Implementing the Discriminator

## Implementing the Generator

Now we define the quantum device we want to use, along with any
available CUDA GPUs (if available).

Quantum simulator

Next, we define the quantum circuit and measurement process described above.

Now we create a quantum generator class to use during training.

## Training

Now putting everything together and executing the training process.

You may have noticed `errG = criterion(outD_fake, real_labels)` and

However, this is simply a trick to be able to use the same
`criterion` function for both the generator and discriminator.
Using `real_labels` forces the generator loss function to use the
$\\log(D(G(z))$ term instead of the $\\log(1 - D(G(z))$ term

## Acknowledgements

Many thanks to Karolis Špukas who I co-developed much of the code with.
I also extend my thanks to Dr. Yuxuan Du for answering my questions
regarding his paper. I am also indebited to the Pennylane community for
their help over the past few years.

## References

Ian J. Goodfellow et al. *Generative Adversarial Networks*.
`arXiv:1406.2661 <https://arxiv.org/abs/1406.2661>`\_\_ (2014).

He-Liang Huang et al. *Experimental Quantum Generative Adversarial Networks for Image Generation*.
`arXiv:2010.06201 <https://arxiv.org/abs/2010.06201>`\_\_ (2020).
