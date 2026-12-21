<!-- 由 ipynb2md.py 从 setting-the-environment.ipynb 转换 -->

# Environment Setup Guide to work with Qiskit Textbook

This is a comprehensive guide for setting up your environment on your personal computer for working with Qiskit Textbook. This will help you reproduce the results as you see them on the textbook website. The Qiskit Textbook is written in [Jupyter notebooks](https://jupyter.org/install). Notebooks and [the website](https://qiskit.org/textbook/preface.html) are the only media in which the Textbook is fully supported.

## Installing the qiskit_textbook Package

The Qiskit Textbook provides some tools and widgets specific to the Textbook. This is not part of Qiskit and is available through the `qiskit_textbook` package. The quickest way to install this with [Pip](http://pypi.org/project/pip/) and [Git](http://git-scm.com/) is through the command:

```code
pip install git+https://github.com/qiskit-community/qiskit-textbook.git#subdirectory=qiskit-textbook-src
```

Alternatively, you can download the folder [qiskit-textbook-src](https://github.com/qiskit-community/qiskit-textbook) from the Github and run:

```code
pip install ./qiskit-textbook-src
```

from the directory that contains this folder.

## Steps to reproduce exact prerendered output as given in qiskit textbook (Optional)

### 1. Setting up default drawer to MatPlotLib

The default backend for <code>QuantumCircuit.draw()</code> or <code>qiskit.visualization.circuit_drawer()</code> is the text backend. However, depending on your local environment you may want to change these defaults to something better suited for your use case. This is done with the user config file. By default the user config file should be located in <code>~/.qiskit/</code> and is the <code>settings.conf</code> file.

Qiskit Textbook uses default circuit drawer as MatPlotLib. To reproduce visualizations as given in qiskit textbook create a <code>settings.conf</code> file (usually found in <code>~/.qiskit/</code>) with contents:

```code
[default]
circuit_drawer = mpl
```

### 2. Setting up default image type to svg

Optionally, you can add the following line of code to the <code>ipython_kernel_config.py</code> file (usually found in <code>~/.ipython/profile_default/</code>) to set the default image format from PNG to the more scaleable SVG format:

```code
c.InlineBackend.figure_format = 'svg'
```

### 3. Installing the LaTeX parser

Te get a rendering similar to the Qiskit Textbook, optionally install the pylatexenc library.
You can do this with [Pip](http://pypi.org/project/pip/) and [Git](http://git-scm.com/) through the command :

<code>pip install pylatexenc</code>

### 4. Syncing with the Qiskit versions used in the Textbook

You will find a code snippet at the end of the most tutorials which will contain the information on which versions of qiskit packages are used in the tutorial. If you find inconsistency in syntax and/or outputs, try to use the same version.

To check the version installed in your computer, run the following in Python shell or Jupyter Notebook:

```python3
import qiskit.tools.jupyter
%qiskit_version_table
```

```
<IPython.core.display.HTML object>
```
