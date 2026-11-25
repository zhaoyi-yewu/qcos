<!-- 由 ipynb2md.py 从 introduction.ipynb 转换 -->

# Introduction

Machine learning has established itself as a successful interdisciplinary field which seeks to find patterns in data. Throwing in quantum computing gives rise to interesting areas of research that aim to use the principles of quantum mechanics to augment machine learning, or vice-versa. On this page, we aim to give you a glimpse into the exciting and rapidly changing field of near-term quantum machine learning.

## Machine Learning (ML)

Before we dive into quantum machine learning, let's do a whirlwind overview of machine learning. For our purposes, machine learning can be split roughly into three subfields: supervised learning, unsupervised learning, and reinforcement learning.

<!-- ::: q-block.tabs -->

### Fields of quantum machine learning

<!-- ::: tab -->

### Supervised Learning

<!-- ::: column(width=250) -->

![abstract illustration of supervised learning](images/introduction/tabs/0/supervised.png)

<!-- ::: column(width=350) -->

Given tuples of labeled data $(x_i,y_i)$, we aim to learn the function that maps $f: x \\mapsto y$ and generalizes to unseen inputs. For example, given a set of labeled photos of cats or dogs, we want to identify new photos of cats or dogs.

<!-- ::: -->

<!-- ::: tab -->

### Unsupervised Learning

<!-- ::: column(width=250) -->

![abstract illustration of unsupervised learning](images/introduction/tabs/0/unsupervised.png)

<!-- ::: column(width=350) -->

Given a collection of unlabeled data $(x_i)$, we aim to learn some structure of the data; for example, grouping a set of viewers based on their movie viewing history in order to recommend new movies.

<!-- ::: -->

<!-- ::: tab -->

### Reinforcement Learning

<!-- ::: column(width=250) -->

![abstract illustration of reinforcement learning](images/introduction/tabs/0/reinforcement.png)

<!-- ::: column(width=350) -->

Given access to an environment that rewards us based on our actions, we aim to maximise our expected rewards; for example, algorithmically learning how to play PAC-MAN.

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

## Quantum Machine Learning (QML)

There are four different approaches to combining quantum computing and machine learning, differentiated by whether the data is classical _(**C**)_ or quantum _(**Q**)_, or whether the algorithm runs on a classical _(**C**)_ or quantum _(**Q**)_ computer. This is illustrated below from Reference 1.

In this context, a quantum dataset consists of observations from a natural or artificial quantum system, such as measurements of qubit interactions, while a classical dataset consists of observations from a classical system, such as time series, text, or images.

<!-- ::: q-block.tabs.qml-approaches -->

### QML Approaches

#### Type of algorithm

#### Type of data

<!-- ::: tab -->

### CC

**CC** refers to processing Classical data using Classical computers, but using algorithms inspired by quantum computing, such as this [recommendation system](https://doi.org/10.1145/3313276.3316310) algorithm.

<!-- ::: tab -->

### CQ

**CQ** refers to processing _Classical_ data using _Quantum_ machine learning algorithms, and will be what this chapter focuses on.

<!-- ::: tab -->

### QC

**QC** refers to processing _Quantum_ data using _Classical_ machine learning algorithms. This is an active area of investigation, with classical machine learning algorithms used in many areas in the quantum computing, such as qubit [characterization](https://doi.org/10.1038/s41524-020-0282-0), [control](https://doi.org/10.1038/s41534-019-0141-3) and [readout](https://link.aps.org/doi/10.1103/PhysRevLett.114.200501).

<!-- ::: tab -->

### QQ

**QQ** refers to processing _Quantum_ data using _Quantum_ machine learning algorithms. This is an interesting topic, but very much still in its infancy.

<!-- ::: -->

<!-- ::: -->

<!-- vale QiskitTextbook.Spelling = NO -->

<!-- ::: q-block.exercise -->

### Quick quiz

<!-- ::: q-quiz(goal="qml-intro-0") -->

<!-- ::: .question -->

In this course, we'll focus on processing...

<!-- ::: -->

<!-- ::: .option -->

1. _**C**lassical_ data using _**C**lassical_ algorithms

<!-- ::: -->

<!-- ::: .option(correct) -->

2. _**C**lassical_ data using _**Q**uantum_ algorithms

<!-- ::: -->

<!-- ::: .option -->

3. _**Q**uantum_ data using _**C**lassical_ algorithms

<!-- ::: -->

<!-- ::: .option -->

4. _**Q**uantum_ data using _**Q**uantum_ algorithms

<!-- ::: -->

<!-- ::: -->

<!-- ::: -->

There are two distinct categories of **QC** algorithms: those that require quantum random access memory ([qRAM](gloss:qram)), where data can be accessed in superposition, and those that don't. The various proposed qRAM-based QML algorithms, e.g. [qPCA](https://doi.org/10.1038/nphys3029), [qSVM](https://doi.org/10.1103/PhysRevLett.113.130503) and [qClustering](https://arxiv.org/abs/1307.0411), boast exponential speedups compared to their classical algorithms, however there are currently no viable hardware candidates for realizing qRAM.

Recently, most of the focus of **CQ** approaches to machine learning has been on near-term algorithms that can be executed on the current quantum devices. Classical machine learning techniques have made great strides in the past decade, enabled in large part by the availability of sufficiently powerful hardware. Maybe the existence of quantum hardware might enable further advances in the field.

Note that this is a very dynamic area of current investigation by multiple research teams worldwide, and there are still many open questions, as well as confusing terminology and notation. We will try and be as consistent as possible in this course, but also point out when concepts have been referred to by different names, or how different concepts relate to each other.

## References <a id="references"></a>

1. Vedran Dunjko, Jacob M. Taylor and Hans J. Briegel, *Quantum-Enhanced Machine Learning*, Physical Review Letters 117 (13), 130501 (2016) [doi:10.1103/PhysRevLett.117.130501](https://doi.org/10.1103/PhysRevLett.117.130501) [arXiv:1610.08251](https://arxiv.org/abs/1610.08251)
