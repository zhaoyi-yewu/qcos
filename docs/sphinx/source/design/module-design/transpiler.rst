转译器管理和转译器
==================

本模块的功能是将传入的openqasm指令转义成底层硬件支持的基础门列表。

.. plantuml:: ../../_static/design/module-design/transpiler-plugins.puml
   :caption: 转译器模块架构图
   :alt: 转译器模块架构图
   :width: 50%
   :align: center

插件式转译器
--------------------
本模块内置三个转译器插件：WUYUEQbit量子转译器(cmss)、Qiskit转译器(qiskit)和Dummy转译器(dummy)。并且本模块可扩展性较好，支持用户在提交作业时, 动态配置转译器。

.. plantuml:: ../../_static/design/module-design/transpiler-class-er.puml
   :caption: 插件式转译器类关系图
   :alt: 插件式转译器类关系图
   :width: 50%
   :align: center

cmss转译器
--------------------
如下图所示，模块的入口为transpiler.py。整个模块由3个子功能组成：

.. plantuml:: ../../_static/design/module-design/cmss-transpiler-module.puml
   :caption: cmss转译器调用关系图
   :alt: cmss转译器调用关系图
   :width: 50%
   :align: center

- compiler: 负责将传入的openqasm指令转换成硬件支持的基础门。
- mapper: 负责逻辑量子比特和物理量子比特的映射。
- optimizer: 负责对量子线路和量子门的优化。

本模块提供一个基础的门定义的文件：gate.py，这个文件提供了量子门的定义。

复杂量子门分解
****************
由于openqasm 中定义了数十种量子门，如X，Y, Z, RX, RY, RZ, H, CNOT, S, SDG等等。但是底层量子真机往往只支持两种单量子门和一种双量子门，因此需要将复杂量子门分解为底层真机支持的基础门。

量子门优化
****************

量子门优化用于减少线路中的量子门数量，降低线路在真机上的执行时间和噪声影响。
优化器先把操作序列（IR）转换成有向无环图（DAG），再在 DAG 上依次执行多个优化 pass（子算法）。
每个 pass 只完成一类局部改写，并返回本次减少的门数。优化器会循环执行整个 pass 列表，
直到一轮执行下来线路的门数不再减少。

C++ 实现位于 ``src_cpp/transpiler_cpp/src/optimizer/``，通过 ``high_performance`` 扩展提供 Python 接口，
供 ``high_performance_cmss`` 转译器使用。``cmss`` 转译器使用 Python 实现的简化版本，
两者的差异见 :ref:`cmss-compile-optimization`。

优化级别
^^^^^^^^

通过 ``optimization_level`` 参数选择优化级别，取值范围为 0 到 3，默认值为 1。
高级别包含低级别的全部 pass。级别越高，优化效果越好，编译耗时也越长。

.. list-table:: 优化级别
   :widths: 10 62 28
   :header-rows: 1
   :align: left

   * - 级别
     - 包含的 pass（按执行顺序）
     - 说明
   * - 0
     - 无
     - 不做优化
   * - 1
     - 逆门消除、相邻相位门合并、等价模板替换
     - 默认级别
   * - 2
     - 级别 1 的全部 pass、Hadamard 门消减、Rz 交换性优化、CX 交换性优化、相位多项式合并
     - 执行 Rz 交换性优化之前，先把离散相位门转换为 ``rz`` 门
   * - 3
     - 级别 2 的全部 pass、酉矩阵综合
     - 耗时最长

逆门消除（InverseCancellation）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

在 DAG 上收集同一组量子位上的连续门，相邻的两个门互为逆门时，将两者同时删除。支持的规则如下：

- 自反门成对消除：两个相同的门相邻时相互抵消，包括 ``h``、``x``、``y``、``z``、``cx``、``swap``、
  ``cz`` 和 ``ccx``。连续奇数个相同的门相互抵消后，保留第一个门。
- 互逆门对消除：``s`` 与 ``sdg``、``t`` 与 ``tdg`` 相邻时相互抵消，前后顺序不限。

相邻相位门合并（AdjacentPhaseOptPass）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

合并同一组量子位上相邻的两个同名旋转门，合并后的旋转角等于两个旋转角之和。
合并后的角度如果是 2π 的整数倍，该门等同于恒等门，直接删除。

处理的门包括单比特旋转门 ``rx``、``ry``、``rz``、``u1`` 和受控旋转门 ``crx``、``cry``、``crz``。

.. note::

   ``s``、``sdg``、``t``、``tdg``、``z`` 等离散相位门不在处理范围内。级别 2 及以上会先把它们统一转换为
   ``rz`` 门，因此两个 ``t`` 门合并为 ``s`` 门、两个 ``s`` 门合并为 ``z`` 门这类优化从级别 2 开始才会发生。

等价模板替换（EquivalencePass）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

在线路中查找连续三个作用在同一量子位上的单比特门，与下表左侧模式一致时，替换为右侧的等价线路。

.. list-table:: 等价模板
   :widths: 50 50
   :header-rows: 1
   :align: left

   * - 替换前的线路
     - 替换后的线路
   * - ``h``、``z``、``h``
     - ``x``
   * - ``h``、``x``、``h``
     - ``z``
   * - ``x``、``ry(θ)``、``x``
     - ``ry(-θ)``

指定基础门集后，只有替换后的门全部属于基础门集的模板才会启用。例如基础门集中没有 ``x`` 时，
第一个模板不会执行。

Hadamard 门消减（HadamardGateReduction）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

通过模板匹配减少 ``h`` 门的数量，并调整 ``h`` 门与相位门的相对位置，为后面的 Rz 交换性优化和
CX 交换性优化提供更多的对消机会。模板如下：

.. list-table:: Hadamard 门消减模板
   :widths: 58 42
   :header-rows: 1
   :align: left

   * - 替换前的线路
     - 替换后的线路
   * - ``h(0)``、``s(0)``、``h(0)``
     - ``sdg(0)``、``h(0)``、``sdg(0)``
   * - ``h(0)``、``sdg(0)``、``h(0)``
     - ``s(0)``、``h(0)``、``s(0)``
   * - ``h(0)``、``h(1)``、``cx(0,1)``、``h(0)``、``h(1)``
     - ``cx(1,0)``
   * - ``h(1)``、``s(1)``、``cx(0,1)``、``sdg(1)``、``h(1)``
     - ``sdg(1)``、``cx(0,1)``、``s(1)``
   * - ``h(1)``、``sdg(1)``、``cx(0,1)``、``s(1)``、``h(1)``
     - ``s(1)``、``cx(0,1)``、``sdg(1)``

括号中的数字表示门作用的量子位编号，``cx`` 的第一个参数是控制位，第二个参数是目标位。

Rz 交换性优化（RzCommuteOptimization）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

利用 ``rz`` 门与部分门可以交换顺序的性质，把 ``rz`` 门沿所在量子位向后移动，直到与另一个 ``rz``
门相遇后合并，从而消除分散在各处的相位门。

处理每个 ``rz`` 门时，旋转角接近 0 的门直接删除。其余的 ``rz`` 门沿所在量子位向后逐个检查后继门：
遇到 ``rz`` 门，把旋转角合并到后继门上并删除当前门；遇到下表中可以被 ``rz`` 门跨过的子电路，
则继续向后检查；遇到其他门则停止。

.. list-table:: rz 门可以跨过的子电路
   :widths: 72 28
   :header-rows: 1
   :align: left

   * - 子电路（按执行顺序）
     - ``rz`` 门所在的量子位
   * - ``h``、``cx``、``h``
     - 中间 ``cx`` 的目标位
   * - ``cx``、``rz``、``cx``
     - 两侧 ``cx`` 的目标位
   * - ``cx``
     - 该 ``cx`` 的控制位
   * - ``cx(1,0)``、``cx(0,2)``、``cx(1,0)``
     - 两侧 ``cx`` 的目标位
   * - ``h``、``x``、``h``
     - 与子电路相同的量子位

CX 交换性优化（CxCommuteOptimization）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

与 Rz 交换性优化类似，利用 ``cx`` 门与部分门可以交换顺序的性质，让两个 ``cx`` 门相邻后相互抵消。

优化时从每个 ``cx`` 门出发，沿控制位和目标位两条线路同时向后检查后继门。线路上遇到可以跨过的门时，
跳过该门继续向后检查，可以跨过的门见下表。当两条线路上遇到的下一个门是同一个 ``cx`` 门，
并且控制位和目标位与起始的 ``cx`` 门相同时，这两个 ``cx`` 门相互抵消。被跨过的子电路不能涉及
另一侧的量子位，例如控制位上被跨过的门不能作用于目标位。

.. list-table:: cx 门可以跨过的门
   :widths: 24 76
   :header-rows: 1
   :align: left

   * - 检查的线路
     - 可以跨过的门
   * - 控制位
     - ``cx``、``rz``
   * - 目标位
     - ``cx``、``x``，以及子电路 ``h``、``cx``、``h``

相位多项式合并（PhasePolynomialMerging）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

相位多项式合并用于优化只由 ``x``、``cx`` 和 ``rz`` 门组成的子电路。算法先提取出这类子电路，
再用线性函数表示每个 ``rz`` 门的作用对象（单项式）：量子位的线性函数初值是该量子位本身，
``cx`` 门使目标位的线性函数异或上控制位的线性函数，``x`` 门翻转线性函数的常数项。

作用在同一个单项式上的多个 ``rz`` 门表示同一个相位项，它们的旋转角带符号累加后合并为一个 ``rz`` 门，
其余的 ``rz`` 门被删除；累加后的旋转角为 0 时，这个 ``rz`` 门也被删除。

酉矩阵综合（UnitarySynthesis）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

前面的 pass 都按局部规则改写线路，酉矩阵综合则从整体上重新合成子电路。算法交替执行以下两个阶段，
直到线路不再变化：

1. 收集每个量子位上连续的单比特门，计算整体的酉矩阵后重新分解，合并连续的单比特门段。
2. 收集作用在不超过两个量子位上的子电路块，计算整体的酉矩阵后，按目标基础门集重新分解。

重新分解的结果比原子电路块的门数少，或者原子电路块中含有不属于基础门集的门时，才用分解结果替换
原子电路块。单比特酉矩阵按 ZYZ 欧拉角分解，两比特酉矩阵按 KAK 分解。
这类整体上的等价关系是局部规则难以发现的。例如，同一量子位上连续的 4 个旋转门可以被合并为
1 个 ``u3`` 门，示例见下文的线路优化独立接口。

执行流程
^^^^^^^^

.. plantuml:: ../../_static/design/module-design/cmss-optimizer-flow.puml
   :caption: 线路优化流程图
   :alt: 线路优化流程图
   :width: 50%
   :align: center

1. ``id`` 门等同于恒等操作，在级别 1 及以上都会被直接删除。
2. ``measure`` 门不参与优化，优化完成后统一追加到线路末尾。测量之后还有量子门的线路，测量位置会因此改变。
3. 当前级别的 pass 列表被循环执行，直到一轮结束后线路的门数不再减少。
   通过 ``fast_mode`` 参数可以改为只执行一轮，不再迭代到收敛。
4. 基础门集会影响优化的执行。模板替换只在替换结果全部属于基础门集时生效。级别 2 中合并后的 ``rz``
   门，只有在未指定基础门集，或者基础门集包含 ``s``、``sdg``、``t``、``tdg``、``z`` 全部五个门时，
   才会还原为离散相位门。
5. 当基础门集为 ``{'u', 'cz'}`` 或 ``{'u3', 'cz'}`` 时，不执行上文的 pass 列表，只执行酉矩阵综合，
   把线路转换为该基础门集。

并行执行
^^^^^^^^

通过 ``num_threads`` 参数可以选择并行优化：

- ``1``：串行执行，默认值。
- ``0``：自动选择线程数，线程数为 CPU 的硬件线程数。
- 大于 ``1``：使用指定的线程数。

并行时，优化器按拓扑层把操作序列切分成若干段，每个线程独立优化其中一段，最后按拓扑顺序合并。
实际使用的线程数受线路规模限制：级别 1 和级别 2 要求每个线程至少分配 30000 个操作，
级别 3 要求至少分配 10000 个操作，线路较小时自动改为串行执行。各段独立优化，
位于不同段中的门之间不会相互抵消。并行模式下不统计每个 pass 的耗时。

.. _cmss-compile-optimization:

量子编译优化
****************

大规模量子线路的编译耗时可能超过它在真机上的执行时间。为兼顾优化效果和编译耗时，转译流程分两次
调用线路优化，并提供了 ``cmss`` 和 ``high_performance_cmss`` 两种转译器实现。

**转译流程中的两次优化**

1. 映射前优化：在比特映射和路由之前执行，优化级别上限为 1，并且不限制基础门集。
   这一步先消除冗余门，缩小后续门分解和路由的规模。
2. 映射后优化：在路由完成、门被分解为基础门之后执行，使用用户设置的完整优化级别，
   并把设备支持的基础门集作为过滤条件，保证优化结果只包含设备支持的门。

``cmss`` 转译器处理中性原子线路（``enable_na_move`` 为 ``true``）时是个例外：映射前使用完整的优化级别，
映射后因为线路中含有路由插入的 ``move`` 门，不再执行优化。

**两种转译器的线路优化对比**

.. list-table:: 两种转译器的线路优化对比
   :widths: 22 39 39
   :header-rows: 1
   :align: left

   * - 对比项
     - ``cmss``
     - ``high_performance_cmss``
   * - 实现语言
     - Python
     - C++
   * - 级别 1
     - 逆门消除、相邻相位门合并
     - 逆门消除、相邻相位门合并、等价模板替换
   * - 级别 2
     - 级别 1 的全部 pass、等价模板替换
     - 级别 1 的全部 pass、Hadamard 门消减、Rz 交换性优化、CX 交换性优化、相位多项式合并
   * - 级别 3
     - 级别 2 的全部 pass、Clifford Rz 优化
     - 级别 2 的全部 pass、酉矩阵综合
   * - 相邻相位门合并处理的门
     - 旋转门，以及 ``s``、``sdg``、``t``、``tdg``、``z``
     - 仅旋转门
   * - 并行执行
     - 不支持
     - 支持

``high_performance_cmss`` 转译器把线路解析、优化、路由和门分解都交给 C++ 实现，适合大规模线路。
上文对优化级别和各个 pass 的描述，如无特别说明，均指 ``high_performance_cmss`` 转译器使用的
C++ 实现。

线路优化独立接口
****************

C++ 优化器还通过 ``wy_transpiler`` 包（源码位于 ``src_cpp/packages/wy_transpiler/``）单独提供
Python 接口，可以在不执行路由和门分解的情况下单独优化一段线路。

.. list-table:: wy_transpiler 包中的线路优化接口
   :widths: 46 54
   :header-rows: 1
   :align: left

   * - 接口
     - 说明
   * - ``optimize_qasm(qasm_str, opt_level=1, basis_gates=None)``
     - 输入 OpenQASM 2.0 或 3.0 线路字符串，返回优化后的线路字符串，输出与输入的 QASM 版本一致。
       采用串行执行并迭代到收敛。线路的量子比特数不能超过 300，量子门数不能超过 30 万。
   * - ``optimize(ir, opt_level=1, verbose=False, basis_gates=None, num_threads=1, fast_mode=False)``
     - 输入操作序列（``qasm_to_ir`` 的返回值），返回优化后的操作序列。
   * - ``qasm_stats(qasm_str)``
     - 返回线路的 ``(depth, size)``，即线路深度和量子门数量。统计时不包含 ``measure``、``reset``、
       ``sync``、``move`` 和 ``barrier``。

``optimize`` 接口的参数说明如下：

.. list-table:: optimize 接口参数
   :widths: 18 82
   :header-rows: 1
   :align: left

   * - 参数
     - 说明
   * - ``ir``
     - 待优化的操作序列
   * - ``opt_level``
     - 优化级别，取值范围为 0 到 3，默认值为 1
   * - ``verbose``
     - 是否打印每个 pass 减少的门数，默认值为 ``False``
   * - ``basis_gates``
     - 基础门集，默认值为 ``None``，表示不限制门集
   * - ``num_threads``
     - 线程数：``1`` 表示串行执行，``0`` 表示自动选择线程数，大于 ``1`` 表示使用指定的线程数
   * - ``fast_mode``
     - 是否只执行一轮 pass 列表，默认值为 ``False``，表示迭代到收敛

下面的例子使用 ``optimize_qasm`` 优化一段线路，并用 ``qasm_stats`` 查看优化前后的线路深度和量子门数量：

.. code-block:: python

   from wy_transpiler import optimize_qasm, qasm_stats

   qasm = """OPENQASM 2.0;
   include "qelib1.inc";
   qreg q[2];
   rx(0.3) q[0];
   ry(0.5) q[0];
   rz(0.7) q[0];
   rx(1.2) q[0];
   cx q[0],q[1];
   cx q[0],q[1];
   """

   optimized = optimize_qasm(qasm, opt_level=3)
   print(qasm_stats(qasm))  # (6, 6): 优化前深度为 6，量子门 6 个
   print(qasm_stats(optimized))  # (1, 1): 优化后深度为 1，量子门 1 个

这段线路在级别 1 和级别 2 下，两个相邻的 ``cx`` 门被逆门消除，结果为深度 4、量子门 4 个。
在级别 3 下，4 个连续的单比特门被酉矩阵综合合并成 1 个 ``u3`` 门。

**量子比特映射和路由**

本模块负责将逻辑量子比特映射到物理量子比特，并执行路由以满足硬件拓扑约束，
分为初始映射和路由两个环节。对于超导设备（如 spinq_rpc 后端），系统支持两种路由算法：
MCTS（蒙特卡罗树搜索）和 SABRE。Python 实现位于 ``src/wy_qcos/transpiler/cmss/mapping/``，
C++ 实现位于 ``src_cpp/transpiler_cpp/src/mapping/``，两条实现的对照见
:ref:`mapping-routing-compare`。

.. plantuml:: ../../_static/design/module-design/cmss-mapping-routing-flow.puml
   :caption: 映射与路由流程图
   :alt: 映射与路由流程图
   :width: 60%
   :align: center

路由算法选择
********************
系统通过 ``routing_algorithm`` 参数来选择使用的路由算法：

- ``"mct"`` 或 ``"sc"``: 使用蒙特卡罗树搜索算法（默认）
- ``"sabre"``: 使用SABRE算法

``routing_algorithm`` 属于 ``sc_mapping_options`` 参数，只在 ``cmss`` 转译器
（Python 路径）中生效；``high_performance_cmss`` 转译器（C++ 路径）固定使用 SABRE 算法。

初始映射
********************

含两比特门的电路在路由前先计算初始映射，即逻辑比特到物理比特的初始分配。
``layout_method`` 参数选择初始映射方法：

- ``"vf2_layout"`` （默认）：使用 VF2 子图同构算法，把电路的两比特门交互图嵌入耦合图。
  找到完美嵌入时，所有两比特门在拓扑上直接可执行，路由不引入 ``swap`` 门；
  存在多个有效嵌入时，选择保真度最高的一个。
- ``"dense_layout"``：先在耦合图中选取与逻辑比特数相同、内部连接最密集的连通子图，
  再通过 SABRE 前向-后向路由精化比特的排列。子图评分是密度分与保真度分的加权和，
  ``fidelity_weight`` 为 ``0`` 时纯密度优先，为 ``1`` 时纯保真度优先。

``vf2_layout`` 找不到完美嵌入时，自动回退到 ``dense_layout``。
不含两比特门的电路不计算初始映射：指定了 ``target_bits`` 时直接映射到这些比特，
未指定时按单比特保真度选择最优的一组比特。

多连通分量映射
********************

实际芯片的耦合图可能不是连通图，而是由多个连通分量组成，例如模块化拼接的芯片，
或者 ``target_bits`` 在全芯片耦合图上诱导出的非连通子图。在非连通耦合图上，
VF2 与 DenseLayout 无法整体求解，此时 SABRE 使用多连通分量映射计算初始映射。
Python 版实现在 ``src/wy_qcos/transpiler/cmss/mapping/utils/component_routing.py``，
C++ 版实现在 ``src_cpp/transpiler_cpp/src/mapping/component_routing.cpp``，两侧行为一致：

1. 按门的交互关系把逻辑比特拆分为逻辑连通分量：相互之间存在两比特门作用的比特属于
   同一分量。每个两比特门的两个比特总属于同一个逻辑分量，因此只要把逻辑分量完整地
   放入某个物理分量，分量内的门就不会跨物理分量执行。
2. 把每个逻辑分量按容量分配到一个物理连通分量，使用回溯搜索寻找可行组合。
   电路能放进最大物理分量时只使用最大分量，否则使用全部物理分量；
   任何逻辑分量都放不进任何物理分量组合时，映射失败并报错。
3. 对每个物理分量，把分配到的逻辑比特重新编号为连续编号，在该分量的耦合边上按
   ``layout_method`` 计算局部映射；只包含一个逻辑比特的分量，直接选择该物理分量内
   单比特保真度最高的物理比特。
4. 把各分量的局部映射合并为全局初始映射，并校验每个逻辑比特都被分配、
   物理比特没有被重复分配。

下面的例子中，耦合图 ``[(0, 1), (2, 3)]`` 包含两个分量，电路中的两个 ``cx`` 门分别
作用在两组互不相关的逻辑比特上。多连通分量映射把两组比特分别放入两个物理分量，
路由结果不引入 ``swap`` 门：

.. code-block:: python

   from copy import deepcopy

   from wy_qcos.common.cmss.gate_operation import CX
   from wy_qcos.transpiler.cmss.mapping.routing.sabre_routing import SABRE

   coupling = [(0, 1), (2, 3)]
   gates = [CX([0, 1]), CX([2, 3])]

   sabre = SABRE(coupling)
   sabre.execute(deepcopy(gates))
   print(list(sabre.initial_l2p))  # [0, 1, 2, 3]，两组比特分别进入两个分量
   print(list(sabre.logic2phy))  # [0, 1, 2, 3]
   # sabre.phy_exe_gates 中不含 swap 门，两个 cx 门均直接执行

MCTS路由算法参数
********************
MCTS（Monte Carlo Tree Search）算法基于蒙特卡罗树搜索，通过树搜索策略找到最优的SWAP门插入方案。

.. list-table:: MCTS路由算法参数说明
   :widths: 20 30 50
   :header-rows: 1
   :align: left

   * - 参数名
     - 类型
     - 说明
   * - **routing_algorithm**
     - str
     - 路由算法名称，设置为 ``"mct"`` 或 ``"sc"`` 以使用MCTS算法。默认值: ``"mct"``
   * - **select_mode**
     - list
     - 选择策略，格式为 ``["KS", K值]``，其中K值控制选择策略的强度。默认值: ``["KS", 15]``
   * - **use_prune**
     - int
     - 是否启用剪枝优化。``1`` 表示启用，``0`` 表示禁用。启用剪枝可以减少搜索空间，提高效率。默认值: ``1``
   * - **use_hash**
     - int
     - 是否启用哈希优化。``1`` 表示启用，``0`` 表示禁用。启用哈希可以避免重复搜索相同状态。默认值: ``1``
   * - **score_layer**
     - int
     - 评分层数，控制评分计算的深度。值越大，评分越准确，但计算开销越大。默认值: ``5``
   * - **mode_sim**
     - list
     - 模拟模式，格式为 ``["fix_cx_num", [N_sim, G_sim]]``，其中 ``N_sim`` 是模拟次数，``G_sim`` 是模拟门数。默认值: ``["fix_cx_num", [50, 10]]``
   * - **score_decay_rate_size**
     - float
     - 大小评分衰减率，用于优化线路大小（门数量）。取值范围: ``0.0`` 到 ``1.0``。值越小，衰减越快。默认值: ``0.7``
   * - **score_decay_rate_depth**
     - float
     - 深度评分衰减率，用于优化线路深度。取值范围: ``0.0`` 到 ``1.0``。值越小，衰减越快。默认值: ``0.85``

.. note::

   上表为 ``sc_mapping_options`` 中实际可配置的参数，与代码中的
   ``SC_MAPPING_OPTIONS_SCHEMA`` 一致。``selec_times`` 和 ``objective`` 是 MCTS
   实现内部使用的固定值（分别为 ``5`` 和 ``"size"``），不在 ``sc_mapping_options``
   的可配置范围内。

SABRE路由算法
********************

SABRE（Stochastic Allocation of Blocks for Routing and Execution）是一种启发式路由算法。
路由过程维护前沿层（当前待执行的门集合）和扩展集（前瞻的门集合），按启发式代价选择
要插入的 ``swap`` 门，直到所有门都可在拓扑上直接执行。除基本的路由循环外，实现中
还包含以下机制：

- 保真度过滤：提供 ``edge_fidelities`` 时，先过滤低于阈值的耦合边。
  ``fidelity_threshold`` 小于 0（默认）时自适应计算阈值（均值减标准差，限制在
  ``[0.3, 0.9]`` 区间）。
- 卡死回退：连续插入过多 ``swap`` 仍无法推进时（阈值与逻辑比特数相关），回退到
  检查点，改用最短路径算法沿路径插入 ``swap``，保证路由收敛。
- 目标比特限制：``target_bits`` 非空时，路由限制在这些物理比特的诱导子图上。
  诱导子图可以是非连通的，前提是电路的各逻辑分量能分别放入各物理分量。
- 全单比特捷径：不含两比特门时直接建立映射，不做路由。
- 逻辑比特稠密化：输入电路的逻辑比特编号稀疏时，先压缩为连续编号再路由，
  结束后还原为原始编号。
- measure 处理：``measure`` 不参与路由，路由后追加到门序列末尾并把测量比特替换为
  物理编号；电路缺少 ``measure`` 时自动补充。

SABRE路由算法参数
********************
``sc_mapping_options`` 中与 SABRE 相关的参数如下：

.. list-table:: SABRE路由算法参数说明
   :widths: 20 30 50
   :header-rows: 1
   :align: left

   * - 参数名
     - 类型
     - 说明
   * - **routing_algorithm**
     - str
     - 路由算法名称，设置为 ``"sabre"`` 以使用SABRE算法
   * - **sabre_extension_size**
     - int
     - 扩展集大小，用于前瞻策略。值越大，前瞻越远，但计算开销越大。默认值: ``20``
   * - **sabre_weight**
     - float
     - 用于组合基本和扩展启发式成本的权重参数。取值范围: ``0.0`` 到 ``1.0``。``0.0`` 表示只考虑基本成本，``1.0`` 表示只考虑扩展成本。默认值: ``0.5``
   * - **sabre_decay**
     - float
     - 用于减少频繁交换量子比特影响的衰减因子。取值范围: ``0.0`` 到 ``1.0``。值越大，对频繁交换的惩罚越大。默认值: ``0.001``

.. note::

   ``sc_mapping_options`` 中的 ``sabre_*`` 参数目前只在 ``cmss`` 转译器（Python 路径）
   中生效。``high_performance_cmss`` 转译器调用 C++ 路由时未传入这些参数，
   始终使用 C++ 侧的默认值（``extension_size=20``、``weight=0.5``、``decay=0.001``，
   与上表一致）。``layout_method``、``fidelity_threshold`` 和 ``fidelity_weight``
   只能在直接调用下文的 SABRE 接口时指定，QCOS 转译流程内使用默认值
   （``vf2_layout``、自适应阈值、``0.5``）。

参数配置示例
********************
以下示例展示了如何在 ``transpiler_options`` 中配置路由算法参数。``sc_mapping_options`` 作为 ``transpiler_options`` 的嵌套字典传入：

使用MCTS算法（默认配置）:

.. code-block:: python

   transpiler_options = {
       "optimization_level": 2,
       "sc_mapping_options": {
           "routing_algorithm": "mct",
           "select_mode": ["KS", 15],
           "use_prune": 1,
           "use_hash": 1,
           "score_layer": 5,
           "mode_sim": ["fix_cx_num", [50, 10]],
           "score_decay_rate_size": 0.7,
           "score_decay_rate_depth": 0.85
       }
   }

使用SABRE算法:

.. code-block:: python

   transpiler_options = {
       "optimization_level": 1,
       "sc_mapping_options": {
           "routing_algorithm": "sabre",
           "sabre_extension_size": 20,
           "sabre_weight": 0.5,
           "sabre_decay": 0.001
       }
   }

命令行示例:

.. code-block:: shell

   # 使用MCTS算法提交作业
   qcos-cli submit-job \
       -f ./samples/qasm/2.0/benchmark/gcm_h6_2447.qasm \
       --backend spinq_rpc \
       --transpiler cmss \
       --transpiler-options '{"optimization_level": 2, "sc_mapping_options": {"routing_algorithm": "mct", "select_mode": ["KS", 2], "use_prune": 1, "use_hash": 1, "score_layer": 1, "mode_sim": ["fix_cx_num", [10, 3]]}}'

   # 使用SABRE算法提交作业
   qcos-cli submit-job \
       -f ./samples/qasm/2.0/simple-qasm.qasm \
       --backend spinq_rpc \
       --transpiler cmss \
       --transpiler-options '{"sc_mapping_options": {"routing_algorithm": "sabre", "sabre_extension_size": 20, "sabre_weight": 0.5, "sabre_decay": 0.001}}'

.. _mapping-routing-compare:

Python 与 C++ 的映射路由接口
****************************

两条实现的映射与路由能力对照如下：

.. list-table:: 映射与路由能力对照
   :widths: 24 38 38
   :header-rows: 1
   :align: left

   * - 能力
     - Python（``cmss`` 转译器）
     - C++（``high_performance_cmss`` 转译器）
   * - 初始映射
     - VF2 完美嵌入（多个嵌入中按保真度择优），失败时回退 DenseLayout
     - 与 Python 版一致
   * - 多连通分量映射
     - ``mapping/utils/component_routing.py``
     - ``src/mapping/component_routing.cpp``
   * - SABRE 路由
     - ``mapping/routing/sabre_routing.py``
     - ``src/mapping/sabre_routing.cpp``
   * - MCTS 路由
     - ``mapping/routing/mcts_routing.py``，通过 ``routing_algorithm`` 选择
     - 转译流程固定使用 SABRE
   * - SABRE 参数
     - ``sc_mapping_options`` 中的 ``sabre_*`` 参数
     - 使用固定默认值
   * - ``target_bits``
     - ``SABRE`` 类支持，转译流程内不传入
     - 通过 ``transpiler_options`` 的 ``target_bits`` 键传入

两条实现的 SABRE 接口签名保持一致：

- Python 版是 ``SABRE`` 类，位于
  ``wy_qcos.transpiler.cmss.mapping.routing.sabre_routing``。构造参数为
  ``coupling_list``、``edge_fidelities``、``single_qubit_fidelities``、
  ``layout_method``、``target_bits``、``fidelity_threshold``、
  ``fidelity_weight``、``extension_size``、``weight``、``decay``。
  ``execute(gates_list, initial_l2p)`` 执行路由，结果通过 ``phy_exe_gates``、
  ``initial_l2p``、``logic2phy`` 属性获取。
- C++ 版通过 ``wy_transpiler`` 包的 ``high_performance`` 模块提供 ``SABRE`` 类，
  构造参数与 Python 版相同，``execute(gates_list, initial_l2p)`` 执行路由，
  结果通过 ``get_physical_gates()``、``get_initial_mapping()``、
  ``get_final_mapping()`` 获取。该模块还提供模块级函数 ``sabre_routing``
  （一步完成路由）、``sabre_initial_mapping`` （前向-反向迭代计算初始映射）、
  ``vf2_layout_mapping`` 和 ``dense_layout_mapping`` （单独调用两种初始映射方法）。

``execute`` 的 ``initial_l2p`` 参数可以传入初始映射，按输入电路的逻辑比特编号索引；
``-1`` 表示该逻辑比特未分配，由路由补位；为空时使用上文描述的自动初始映射。

转译开关
********************
系统通过 ``enable_transpiler`` 参数控制是否执行转译核心流程。该参数同时适用于
cmss 转译器（Python 主路径）与 high_performance_cmss 转译器（C++ 高性能路径），
默认值为 ``true``：

- ``true``: 执行完整转译流程（量子门优化、比特映射与路由、复杂门分解）。
- ``false``: 跳过转译核心逻辑，``transpile`` 只负责把 ``parse`` 返回的解析结果
  直接赋值给 ``basis_gate_list``，不做任何优化、映射与门分解；此时
  ``mapping_dict`` 与 ``final_layout_dict`` 均置为 ``None``。适用于线路已完成
  转译、仅需透传给后端执行的场景。

.. list-table:: 转译开关参数说明
   :widths: 20 30 50
   :header-rows: 1
   :align: left

   * - 参数名
     - 类型
     - 说明
   * - **enable_transpiler**
     - bool
     - 是否执行转译核心流程。默认值: ``true``。设为 ``false`` 时跳过优化、映射
       与门分解，直接透传 ``parse`` 返回结果，``mapping_dict`` 与
       ``final_layout_dict`` 置为 ``None``

使用示例:

.. code-block:: python

   # 提交作业时关闭转译核心流程
   transpiler_options = {
       "enable_transpiler": False
   }

   # 或构造转译器实例时指定
   transpiler = TranspilerCmss(enable_transpiler=False)

命令行示例:

.. code-block:: shell

   # 提交作业时跳过转译核心逻辑
   qcos-cli submit-job \
       -f ./samples/qasm/2.0/simple-qasm.qasm \
       --backend spinq_rpc \
       --transpiler cmss \
       --transpiler-options '{"enable_transpiler": false}'

**转译管理器初始化**

.. code-block:: python

   # init transpilers
   transpiler_manager = TranspilerManager()
   transpiler_manager.load_transpilers()  # 加载转译器
   transpiler_manager.init_transpilers()  # 初始化转译器

**转译器初始化**

.. code-block:: python

   class TranspilerManager(object):
       """
       Transpiler manager
       """

       def load_transpilers(self):
           """Scan and load transpilers."""
           logger.info("Loading transpilers ...")
           base_module_name = "qcos.transpiler"
           ...

       def init_transpilers(self):
           """
           初始化转译器
           """
           for _, transpiler in self.transpilers.items():
               # 初始化转译器
               tanspiler.init_transpiler()


**量子计算机/测控转译器示例**

.. code-block:: python

   class TranspilerCmss(TranspilerBase):
       """Transpiler Class for CMSS."""

       def __init__(
           self,
           optimization_level: int = Constant.DEFAULT_OPTIMIZATION_LEVEL,
           enable_na_move: bool = False,
           enable_mapping: bool = True,
       ):
           super().__init__()
           self.total_qubits = 0
           self.name = Constant.TRANSPILER_CMSS
           # alias name
           self.alias_name = "五岳转译器"
           # version
           self.version = "0.1"
           # supported code types
           self.supported_code_types = [
               Constant.CODE_TYPE_QASM,
               Constant.CODE_TYPE_QASM2,
           ]
           # transpiler_options
           if (
               optimization_level < Constant.MIN_OPTIMIZATION_LEVEL
               or optimization_level > Constant.MAX_OPTIMIZATION_LEVEL
           ):
               raise TranspilerException(
                   f"""
                   optimization_level should be between
                   {Constant.MIN_OPTIMIZATION_LEVEL} and
                   {Constant.MAX_OPTIMIZATION_LEVEL}
                   """
               )
           self.transpiler_options = {
               # default optimization level
               "optimization_level": optimization_level,
               "enable_na_move": enable_na_move,
               "enable_mapping": enable_mapping,
               # sc_mapping options
               "sc_mapping_options": {},
           }
           # transpiler_options schema used in submit-job from user
           self.transpiler_options_schema = {
               Optional("optimization_level"): int,
               Optional("enable_na_move"): bool,
               Optional("enable_mapping"): bool,
               Optional("sc_mapping_options"): SC_MAPPING_OPTIONS_SCHEMA,
           }
           # qpu_config
           self.qpu_config = None

       def init_transpiler(self):
           """Init transpiler."""

       def mapping(self, qpu_cfg, opt_result_dict):
           """Mapping.

           Args:
             qpu_cfg: qpu_cfg
             opt_result_dict: opt_result_dict
           :return mapping result dict
           """
           factory = MappingFactory()

           enable_na_move = self.transpiler_options.get("enable_na_move", False)
           mapper = factory.get_mapper_by_type(
               trans_cfg_inst.get_tech_type(), enable_na_move
           )
           mapping_dict = {}
           if len(opt_result_dict) == 1:
               key, value = list(opt_result_dict.items())[0]
               mapping_dict[key] = value[0]
               mapper.prepare_data(value[0], value[1], qpu_cfg)
               mapping_res = mapper.execute_with_order()
               logger.info(f"after mapping: {mapping_res}")
               return mapping_res, mapping_dict
           else:
               ht = HierarchyTree(qpu_cfg)
               ht.construct()
               mapping_res = []
               for key, value in opt_result_dict.items():
                   # 不使用b+树进行block查找
                   blk = get_block(ht, value[0])
                   # 使用b+树进行block查找
                   # TODO (wangjujun): use b+ tree by parameter.
                   # blk = get_block_bplus(ht, value[0])
                   if blk is None:
                       # TODO (xudong): need to remove the task item.
                       self.total_qubits -= value[0]
                       continue
                   mapping_dict[key] = value[0]
                   if not isinstance(mapper, SCRoute):
                       qpu_cfg["operate_area"] = blk
                       qpu_cfg["storage_area"] = [
                           qpu_cfg["closest"][o] for o in blk
                       ]
                   mapper.prepare_data(value[0], value[1], qpu_cfg)
                   mapping_res += mapper.execute_with_order()
               return mapping_res, mapping_dict

       def parse(self, src_code_dict, code_type: str = Constant.CODE_TYPE_QASM):
           """Parse src_code_dict.

           Args:
             src_code_dict: src_code_dict
             code_type: code_type

           :return parse result
           """
           # compile
           parse_result_dict = {}
           self.total_qubits = 0
           if isinstance(src_code_dict, dict):
               for key, value in src_code_dict.items():
                   logger.info(f"source_code:\n{value}")
                   num_qubits = 0
                   parse_result = []
                   if code_type in [
                       Constant.CODE_TYPE_QASM,
                       Constant.CODE_TYPE_QASM2,
                   ]:
                       num_qubits, parse_result = compile(value)
                   else:
                       circuit = openqasm3_parse(value)
                       num_qubits = circuit.num_qubits
                       parse_result = circuit.get_operations()
                   if self.total_qubits + num_qubits > trans_cfg_inst.max_qubits:
                       # TODO (xudong): need to remove the remained task item.
                       break
                   self.total_qubits += num_qubits
                   parse_result_dict[key] = (num_qubits, parse_result)
               return parse_result_dict
           else:
               raise TranspilerException("unsupported input")

       def transpile(self, parse_result, supp_basis_gates: list):
           """CMSS transpiler function.

           Args:
             parse_result: parse result
             supp_basis_gates: supported basis gates

           Returns:
               basis gate list(list): basis gate list by cmss transpiler
               mapping_dict(dict): mapping dict by cmss mapping.
               only for neutral atom now
           """
           qpu_cfg = trans_cfg_inst.get_qpu_cfg()
           if not qpu_cfg:
               err_msg = "Missing qpu configs"
               logger.error(err_msg)
               raise ValueError(err_msg)

           opt_result_dict = {}
           opt_level = self.transpiler_options.get(
               "optimization_level", Constant.DEFAULT_OPTIMIZATION_LEVEL
           )
           for key, value in parse_result.items():
               opt_result = optimize(value[1], opt_level=min(1, opt_level))
               opt_result_dict[key] = (value[0], opt_result)

           mapping_res, mapping_dict = self.mapping(qpu_cfg, opt_result_dict)

           # transpiler options
           enable_na_move = self.transpiler_options.get("enable_na_move", False)

           # support cz gate for NARoute
           if enable_na_move:
               supp_basis_gates = [
                   Constant.SINGLE_QUBIT_GATE_RX,
                   Constant.SINGLE_QUBIT_GATE_RY,
                   Constant.TWO_QUBIT_GATE_CZ,
               ]
           parsed_circuit = decompose_gates(mapping_res, supp_basis_gates)

           # optimize circuit
           basis_gate_list = optimize(
                parsed_circuit, opt_level, basis_gates=set(supp_basis_gates)
           )
           logger.debug(f"final basis_gate_list: {basis_gate_list}")
           return basis_gate_list, mapping_dict
