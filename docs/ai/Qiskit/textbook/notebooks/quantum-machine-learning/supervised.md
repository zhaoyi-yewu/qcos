<!-- 由 ipynb2md.py 从 supervised.ipynb 转换 -->

# Supervised learning

Supervised learning is the machine learning task of learning a function that maps an input to an output based on example input-output pairs. It infers a function from labeled training data consisting of a set of training examples, and its performance is calculated using a set of testing examples.

![](images/supervised/supervised-learning.png)

We can separate supervised learning into two types of problems: **classification** and **regression**.

- **Classification** asks us to assign data into specific categories. E.g.: given a set of labeled images of [chairs](gloss:chair) or tables, try to identify new photos of chairs or tables.
- **Regression** asks us to understand the relationship between dependent and independent variables. It's commonly used to make predictions, e.g. given a series of historical stock prices, predict the future stock price.

The focus of much recent research in near term quantum supervised learning has been in classification, and with two methods in particular:

## Quantum variational classification

![](images/supervised/vqc-circuit.svg)

Given an [input set](gloss:input-set), $\\mathcal{X}$, and quantum [Hilbert space](gloss:hilbert-space), $\\mathcal{H}$, we encode data points $\\vec{x}\_i \\in \\mathcal{X}$ into quantum states using the quantum [feature map](gloss:feature-map), i.e. $ \\class{_feature-map-eq}{U_\\Phi ∶ \\mathcal{X} \\rightarrow \\mathcal{H}}$, then process this state with a parameterized quantum circuit $W(\\theta)$. The resultant states become $ \\class{\_state}{|\\Psi(x_i,\\theta)\\rangle = W(\\theta)| \\Phi(\\vec{x}\_i)\\rangle}$ where parameters are estimated by training to match the target states $|y_i\\rangle $ that represent the $y_i$ labels of the training points.

This is covered in the [next page](./variational-classification).

## Quantum kernel estimation

![](images/supervised/qke-circuit.svg)

Given an input set, $\\mathcal{X}$, and quantum Hilbert space, $\\mathcal{H}$, data points $\\vec{x}_i \\in \\mathcal{X}$ are encoded into a quantum state by means of the quantum feature map, i.e. $U_\\Phi ∶ \\mathcal{X} \\rightarrow \\mathcal{H}$. The inner product of two quantum encoded quantum states define a kernel:

$$ \\class{\_kernel-function}{K(\\vec{x}\_i,\\vec{x}\_j)} \\equiv \\langle \\Phi(\\vec{x}\_i) | \\Phi(\\vec{x}_j)\\rangle_{\\mathcal{H}}$$

which is analogous to a kernel in classical machine learning.

This is covered in the [Quantum kernel estimation page](./quantum-feature-maps-kernels).

Both methods require a way to encode the data into a quantum state. There are several strategies to define the quantum feature map, or encoding, as discussed in a previous [section](./data-encoding). It is a key step in the success of the classification task, and to eventually obtain any [quantum advantage](gloss:quantum-advantage), we need the feature map to be classically intractable.

## References

1. Maria Schuld and Francesco Petruccione, *Supervised Learning with Quantum Computers*, Springer 2018, [doi:10.1007/978-3-319-96424-9](https://www.springer.com/gp/book/9783319964232).
