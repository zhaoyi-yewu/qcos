<!-- 由 ipynb2md.py 从 unsupervised.ipynb 转换 -->

# Unsupervised learning

Unsupervised learning is the machine learning task of finding and learning patterns and trends in data based on only unlabelled data.

![](images/unsupervised/hero.png)

There are a number of classical and quantum algorithms for different unsupervised learning tasks such as principal component analysis (PCA), clustering, variational autoencoders (VAE), and generative adversarial networks (GAN). In the following page we will focus on GANs.

The focus of much recent research in near term quantum unsupervised learning has been on the quantum analogues of GANs, which are covered in detail in the linked sections:

## Quantum generative adversarial networks

![](images/qgan/gan_general_flow.svg)

Given a set of data (either classical or quantum) from the probability distribution $P\_\\text{real}$, generative adversarial networks train a generator, $G\_\\theta$, and discriminator, $D\_\\phi$, simultaneously to create samples from $P_G$ that are indistinguishable from $P\_\\text{real}$. The GAN optimization problem is formalized as:

$$\\min_G \\max_D \\vec{E}_{x \\sim P_\\text{real}} \\left [ \\log D(x) \\right ] + \\vec{E}\_{z \\sim P_G} [\\log ( 1- D(G(z)))] $$

$G\_\\theta$ and $D\_\\phi$ can both be classical or quantum machine learning models.

This is covered in the [next page](./quantum-generative-adversarial-networks).

## References

1. Goodfellow, I., Pouget-Abadie, J., Mirza, M., Xu, B., Warde-Farley, D., Ozair, S., ... & Bengio, Y. (2014). Generative adversarial Networks. Advances in neural information processing systems, 27., [doi.org:10.48550/arXiv.1406.2661](https://doi.org/10.48550/arXiv.1406.2661), [arXiv:1406.2661](https://arxiv.org/abs/1406.2661)

<!-- vale QiskitTextbook.Spelling = NO -->

2. Zoufal, C., Lucchi, A., & Woerner, S. (2019). Quantum generative adversarial networks for learning and loading random distributions. npj Quantum Information, 5(1), 1-9., [doi.org:10.1038/s41534-019-0223-2](https://doi.org/10.1038/s41534-019-0223-2), [arXiv:1904.00043](https://arxiv.org/abs/1904.00043)

1. Amin, M. H., Andriyash, E., Rolfe, J., Kulchytskyy, B., & Melko, R. (2018). Quantum Boltzmann machine. Physical Review X, 8(2), 021050., [doi.org:10.1103/PhysRevX.8.021050)](https://doi.org/10.1103/PhysRevX.8.021050), [arXiv:1601.02036](https://arxiv.org/abs/1601.02036)
