量子错误缓解
================

量子错误缓解（Quantum Error Mitigation, QEM）通过作业提交参数
``qem_options`` 启用，提供读出错误缓解（REM）、零噪声外推（ZNE）和
动力学解耦（DD）三种策略，在不额外引入物理量子比特资源的前提下抑制
噪声对计算结果的影响。

命令行通过 ``submit-job`` 命令的 ``--qem-options`` 参数启用错误缓解
（JSON 字符串，技术名为 ``readout`` / ``zne`` / ``dd``）：

.. code-block:: bash

   # 启用 ZNE（倍率 1/2/3，一阶多项式外推）
   qcos-cli submit-job --code-type qasm --shots 1024 --backend quafu_dongling \
       --qem-options '{"zne": {"enabled": true, "scale_factors": [1, 2, 3]}}' \
       -f ./samples/qasm/2.0/simple-qasm.qasm

   # 启用 REM + ZNE 级联（先读出校正，后零噪声外推）
   qcos-cli submit-job --code-type qasm --shots 1024 --backend quafu_dongling \
       --qem-options '{"readout": {"enabled": true, "calibration_shots": 8192}, "zne": {"enabled": true, "scale_factors": [1, 2, 3]}}' \
       -f ./samples/qasm/2.0/simple-qasm.qasm

   # 启用 DD（XY4 序列，需设备配置 gate_times）
   qcos-cli submit-job --code-type qasm --shots 1024 --backend quafu_dongling \
       --qem-options '{"dd": {"enabled": true, "sequence": "XY4", "gate_times": {"h": 0.02, "cz": 0.04, "x": 0.02}}}' \
       -f ./samples/qasm/2.0/simple-qasm.qasm

``--qem-options`` 完整配置结构如下：

.. code-block:: python

   {
       "readout": {"enabled": True, "calibration_shots": 8192},
       "zne": {
           "enabled": True,
           "scale_factors": [1, 2, 3],
           "extrapolation_method": "polynomial",
           "polynomial_degree": 1,
       },
       "dd": {
           "enabled": True,
           "sequence": "XY4",
           "gate_times": {"h": 0.02, "cz": 0.04, "x": 0.02},
       },
   }

.. note::

   - 提交时会对 ``--qem-options`` 做严格校验：未知技术名或未知字段
     将被拒绝（HTTP 400），不会静默跳过
   - 各字段的取值约束详见 :doc:`/user-guide/scenario/qem` 的
     ``qem_options`` 参数说明
   - ``--qem-options`` 亦可与 ``--dry-run`` 之外的其他参数组合使用；
     dry-run 模式下错误缓解不生效

错误缓解的端到端操作流程（含 SDK 等价用法与结果解读）详见
:doc:`/user-guide/scenario/qem`，各策略算法细节与级联顺序详见
:doc:`/design/module-design/qem`。
