<!-- 由 demo2md.py 从 tutorial_tensor_network_basics/demo.py 转换 -->

Then, we can use this to construct a rank-2 tensor (a matrix).

As you might have guessed, we can repeat this procedure to create a rank-3 tensor.

We can create a tensor of arbitrary rank following a similar procedure. This recursive approach illustrates how a rank-$r$ tensor can be seen as consisting of nested rank-$(r-1)$ tensors. This translates into code as adding another level to the nested bracket structure: `[tensor_rank_r-1]`.

Now that we understand what a tensor is—and even know how to code one—let us look at how to combine them to create a tensor network.

The `np.einsum` function takes as inputs the tensors to be contracted and a string showing the indices of each tensor and (optionally) the indices of the output tensor.

The CNOT gate
^^^^^^^^^^^^^

To end this section, we want to discuss a common example of a tensor network contraction arising in quantum computing, namely the **CNOT** gate. The `CNOT gate <https://docs.pennylane.ai/en/stable/code/api/pennylane.CNOT.html>`\_\_ can be expressed in the computational basis as

$$
\\mathrm{CNOT} = |0\\rangle \\langle 0 | \\otimes I + |1\\rangle \\langle 1 | \\otimes X.
$$

That is, if the control qubit is in the $|1\\rangle$ state, we apply the $X$ gate on the target qubit; otherwise, we leave it untouched. However, we can also rewrite this equation as a contraction. To do so, we define two tensors:

$$
T^1 = \\begin{pmatrix}
|0\\rangle \\langle 0|\\
|1\\rangle \\langle 1 |
\\end{pmatrix}
$$

and

$$
T^2 = \\begin{pmatrix}
I \\
X
\\end{pmatrix}.
$$

This means $T^1\_{i,j,k}$ and $T^2\_{l,j,m}$ are two rank-3 tensors, where the index $j$ *picks* the elements in the column vector while the other two indices correspond to the indices of the internal tensors (matrices). Specifically, the $j = 0$ element of $T^1$ and $T^2$ are $|0\\rangle \\langle 0 |$ and $I$, respectively; with $|1\\rangle \\langle 1|$ and $X$ for their $j = 1$ element. This means we can redefine the CNOT expression from above as

$$
\\mathrm{CNOT}_{i,l,k,m} = \\sum_j T^1_{i,j,k} \\otimes T^2\_{l,j,m} .
$$

We recognize this expression as the second definition for the contraction operation we introduced earlier. Hence, the CNOT gate can be seen as the contraction between $T^1$ and $T^2:$

$$
(\\mathrm{CNOT})_{i,l,k,m} = \\sum_j (T^1)_{i,j,k} (T^2)\_{l,j,m}.
$$

It turns out that $T^1$ and $T^2$ are special tensors known as the COPY and XOR tensors, respectively, and therefore have special diagrammatic representations.

![](../_static/demonstration_assets/tn_basics/07-t1-t2.png)

Then, their contraction results in the well-known CNOT quantum circuit representation.

![](../_static/demonstration_assets/tn_basics/08-cnot.png)

By looking at the elements of the COPY tensor, we can interpret them as being equal to $1$ when all the indices have the same value (0 or 1) and vanishing otherwise. On the other hand, the elements of the XOR tensor can be understood as being equal to $1$ when the values of the three indices contain an even number of 1's and vanishing otherwise. We anticipate that the COPY tensor can be used to obtain the diagonal of a matrix. This will be useful in the last section of this demo.

This demonstrates the relation between the CNOT acting as a rank-4 tensor with dimensions $2 \\times 2 \\times 2 \\times 2$ and its decomposition in terms of two rank-3 local tensors ($T^1$ and $T^2$) of dimensions $2 \\times 2 \\times 2$.

More generally, we can find decompositions of multi-qubit gates into local tensors employing the ubiquitous singular value decomposition (`SVD <https://docs.pennylane.ai/en/stable/code/api/pennylane.math.svd.html>`\_\_). This method is explained in detail in our [introduction to matrix product states for quantum practitioners demo](demos/tutorial_mps). This decomposition is helpful when contracting non-local tensors, as is often required in quantum circuits.

Then, we perform the individual contractions between pairs of tensors and time them using `timeit`. We repeat the contraction `20` times and average the computation time to account for smaller fluctuations. First, we start by contracting $A$ and $B$.

Then, we contract the result with $C$.

As expected, the last contraction is much more costly than the first one. We now repeat the procedure, contracting $B$ and $C$ first.

We see that this contraction is of the same order of magnitude as the contraction between $A$ and $B$, as expected from the complexity analysis, since they both yield $\\mathcal{O}(d_i \\times d_m \\times d_j^2 ) = \\mathcal{O}(10^7)$. Then, we perform the contraction between the resulting tensor and $A$.

We can then compare the total time for each of the paths:

From this, we see that the second contraction path results in a lower complexity compared to the first one, just as we expected! 💪

## Connecting tensor networks and quantum circuits

Contraction paths

```

In the previous section, we explored how the choice of the contraction path affects the computational cost of the tensor network contraction through a toy example. As shown in [^Lam1997], finding an optimal contraction path is equivalent to solving the "multiplication problem," and thus, it is in general NP-hard. In this section, we provide a general description of the widespread techniques used to tackle this ubiquitous task.


  In special cases, by restricting the geometry and/or the values of the tensor networks, it is possible to find provably efficient contraction paths. A well-studied tensor network ansatz with efficient contraction schemes is the Matrix Product States (MPS) [^Schollwoeck2011]. This section will, however, focus on tensor networks with arbitrary structures.

First, we set up the framework of the problem. While multiway contractions—contractions between more than 2 tensors at a time—are possible, we will consider only pairwise contractions since the former can always be decomposed in terms of the latter. In addition, contracting a tensor network doesn't need to result in a single tensor. However, here we consider only the single tensor case as it underlies the more general scenario [^Gray2021]. 

The underlying idea behind finding a contraction path is based on the construction of the computational graph, i.e., a rooted binary tree—also known as the **contraction tree**—that specifies the sequence of pairwise contractions to be executed. In this tree structure, a leaf node corresponds to a tensor from the original network (blue tensors) and the pairwise contractions (red lines) give rise to the intermediate tensors (red tensors) corresponding to the rest of the nodes in the contraction tree. 

![](../_static/demonstration_assets/tn_basics/10-contraction-tree.png)

Transforming a tensor network with an arbitrary structure into this binary tree can be achieved by a **tree embedding** of the tensor network graph [^Bienstock1990]. Thus, optimization of the contraction path is equivalent to a search over tree embeddings of the network.


  Besides finding a contraction path that minimizes the computational cost, we can also attempt to find a path that optimizes the memory cost. That is a contraction path in which all intermediate tensors are below a certain size.

Now, how do we traverse the space of trees to optimize over? The most straightforward idea is to perform an exhaustive search through all of them. As explained in [^Pfeifer2014], this can be done (with some additional improvements) using the following well-known algorithms:

- Depth-first search
- Breadth-first search
- Dynamic programming

While the exhaustive approach scales like $\mathcal{O}(N!)$, with $N$ the number of tensors in the network, it can handle a handful of tensors within seconds, providing a good benchmark. In addition, compared to the following algorithms, the exhaustive search guarantees finding the global minimum and optimizing the desired metric - space and/or time.


  A recursive implementation of the depth-first search is used by default in the well-known package ``opt_einsum`` `(see docs) <https://optimized-einsum.readthedocs.io/en/stable/optimal_path.html>`_.

Further approaches introduced in [^Gray2021] are based on alternative common graph-theoretic tasks, rather than searching over the contraction tree space, such as the `balanced bi-partitioning <https://en.wikipedia.org/wiki/Balanced_number_partitioning>`_ and `community detection <https://en.wikipedia.org/wiki/Community_structure>`_ algorithms. And even though these are only heuristics that do not guarantee an optimal contraction path, they can often achieve an arbitrarily close to optimal performance. 

An extra level of optimization, known as **hyper-optimization**, is introduced by the use of different algorithms to find the optimal contraction based on the specific tensor network, as some algorithms are better suited for certain network structures. For an in-depth exploration of these heuristics, please refer to [^Gray2021].

As we will explore in the next section, we can use tensor networks to simulate quantum circuits. In particular, the calculation of an expectation value corresponds to the contraction of the tensor network into a single tensor (scalar). In ``Pennylane``, this simulation can be performed using the :class:`~pennylane.devices.default_tensor.DefaultTensor` device, and the method used to find the contraction path can be chosen via the ``contraction_optimizer`` keyword argument.

The different types of values accepted for ``contraction_optimizer`` are determined by the ``optimize`` parameter in ``Quimb`` (see `docs <https://quimb.readthedocs.io/en/latest/tensor-circuit.html#finding-a-contraction-path-the-optimize-kwarg>`_) as this is the backend behind the :class:`~pennylane.devices.default_tensor.DefaultTensor` device. See our [simulate quantum circuits with tensor networks demo](demos/tutorial_How_to_simulate_quantum_circuits_with_tensor_networks) to learn more about the use of this device in ``Pennylane``.

Slicing
^^^^^^^

The size of (intermediate) tensors can grow exponentially with the number of indices and dimensions, especially for large-scale tensor networks. Thus, we might run into memory problems when performing the contractions. A useful additional technique to split these tensors into more manageable pieces is known as **slicing**. 

The idea is to change space for computation time, by temporarily fixing the values of some indices in the tensors, performing independently the contraction for each fixed value, and summing the results [^Gray2021].

To end this demo, let us answer the question: **how can we use tensor networks to simulate the output of a quantum circuit?**

## Conclusion

And that is it for this demo! 🎉

Although the world of tensor networks and their relation to quantum computing is vastly wider than what we could ever cover in one demo, we hope that after these explanations you now feel equipped with the tools needed to dive deeper into this topic by yourself.

If you want to learn more about using tensor networks as a diagrammatic tool, check out these amazing `lecture notes on quantum tensor networks <https://arxiv.org/pdf/1912.10049>`_ by J.Biamonte. In addition, check out the `Tensor Network website <https://tensornetwork.org/about/>`_ for great explanations on many important algorithms and tensor network structures by Flatiron Institute.
```
