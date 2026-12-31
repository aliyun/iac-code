# 阿里云 GPU 识别与可售范围

**推荐具体 GPU 实例规格前，必须调用 `DescribeInstanceTypes` 核实每个候选规格。** 可批量查询或复用本次会话中已查到的同一规格。按 `InstanceTypeId` 逐项核对 `GPUSpec`（GPU 型号）、`GPUAmount`（每台卡数）和 `GPUMemorySize`（单卡显存，GiB）。不要从规格名称、CPU 型号或核数推断显卡配置。

用户指定 GPU 型号和卡数时，两项都须匹配。方案声称的卡数或显存与查询结果不符时，先修正方案或换用已核实的匹配规格，再展示和报价。查不到匹配规格时，保留配置需求并说明缺口，不默认替换。

可售性按目标地域、可用区和计费方式查询 `DescribeAvailableResource`。库存查询和 `DescribePrice` 询价都不能代替 GPU 规格核实。

[B70 硬件事实](knowledge://common/hardware/intel-arc-pro-b70.md)。Intel 已有该型号不等于阿里云已有对应实例；本资料不预设在售或未售结论。

未查全分页、只查一个地域或仅检索到部分文档时，结论限定为“在本次已查范围内未查到，其他范围尚未确认”；不能据此断言阿里云全球不提供 Intel GPU。库存为空也不能推出硬件型号不存在或产品不支持。
