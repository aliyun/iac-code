# 加速地域配置约束与排查

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。运行时地域和线路查询方法见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

本专题适用于通过 `ALIYUN::GA::IpSets` 为已有标准型 GA 实例创建、配置 EIP 加速地域，尤其是规划多个地域、分配带宽或更新现有地域时。Anycast 不配置独立加速地域，基础型应查询 `BasicIpSet`，不能套用本页的属性路径。以下静态约束来自 [ROS `ALIYUN::GA::IpSets` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-ipsets)；当前账号、地域和线路是否可用仍须实时查询。

包年包月实例须先绑定基础带宽包，才能添加加速地域并分配带宽；绑定条件、换 ID 与解绑前置见[基础带宽包与实例绑定条件与排查](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md)。

## 创建前核对资源依赖

`ALIYUN::GA::IpSets` 创建加速地域，不是只读查询，也不创建 GA 实例、监听或终端节点组。`AcceleratorId`、`AccelerateRegion` 均为必填：`AcceleratorId` 填目标 GA 实例 ID；每个 `AccelerateRegion` 列表项必填 `AccelerateRegionId` 和 `Bandwidth`，可选 `IpVersion`、`IspType`。完整属性、嵌套定义和可运行示例以官方资源页为准。

复用已有实例时，`AcceleratorId` 绑定用户确认或真实查询得到的 ID；同栈创建实例时，绑定同栈 GA 实例的对应引用。`AccelerateRegion` 只接收地域配置列表，不能绑定其他 GA 资源的输入或流程开关；`AccelerateRegionId`、`Bandwidth` 等列表项字段不能平铺为 `Properties` 顶层属性。列表结构、字段类型和引用目标以当前 Schema 与官方资源页为准。

## 会改变设计或更新结果的约束

不能用 Schema 中较宽的列表长度或取值元数据代替官方资源页明确的产品限制：

- **地域数量**：最多创建 5 个加速地域。
- **单地域带宽**：每项 `Bandwidth` 为整数，单位 Mbps，最小 2 Mbps；低于 2 Mbps 不是有效的节省成本方式。
- **带宽总额**：各地域 `Bandwidth` 之和必须小于或等于所购基础带宽包的带宽。带宽包规格是可用总量，不是各地域可分别使用的额度；逐项满足下限仍可能因合计超包而失败。当前模式未使用基础带宽包时，按该模式的 Schema、计费和售卖规则核对，不虚构已购带宽包。
- **不可更新字段**：`AcceleratorId`、`AccelerateRegionId`、`IpVersion`、`IspType` 均不允许更新。`AccelerateRegion` 整体允许更新，不代表列表项都能原地修改；其中只有 `Bandwidth` 明确允许更新。
- **线路资格**：单线线路仅白名单用户可选，且不同加速地域支持的单线类型不同。`BGP_PRO` 并非通用默认值；官方所述默认条件仅为加速地域是中国香港，且基础型 GA 实例绑定了精品加速带宽类型的基础带宽包，不能推广到其他地域或实例组合。线路的完整定义以官方资源页为准。

变更不可更新字段前，把差异视为可能的替换操作，比较现有配置与目标配置，并依据当前 Schema 评估资源替换、入口 IP 变化、下游引用、业务切换和回退影响。不要假定修改模板后会原地生效，也不要把重复提交当作解决办法；即使字段允许更新，也不表示变更不会影响业务。

## 创建或更新失败的排查顺序

1. **先核对带宽包与分配总额**：确认目标实例使用的基础带宽包规格及绑定关系，再检查地域数量不超过 5、每项带宽不低于 2 Mbps，以及创建或更新后所有保留地域与新增地域的带宽总额不超过包带宽。不要用其他地域的剩余额度解释本地域低于下限，也不要把实例规格当作可分配带宽。
2. **再核实地域可用性**：通过 `ListAvailableAccelerateAreas` 查询目标实例支持的加速地域；已有实例可按当前 API 传 `AcceleratorId`，Anycast 查询按文档处理 `AccessMode`。将返回的地域 ID 与每个 `AccelerateRegionId` 逐项对应，不凭地域显示名称猜测 ID。
3. **核实线路与账号资格**：通过 `ListIspTypes` 按当前 API 文档提供 `BusinessRegionId`、实例类型和可选实例 ID，核对目标地域的线路和账号资格，再检查单线白名单、地域差异及 `BGP_PRO` 的特定默认条件。可选值出现在文档中不等于当前账号可选。
4. **比较更新前后字段**：若失败发生在更新或出现替换提示，定位是否改动 `AcceleratorId`、`AccelerateRegionId`、`IpVersion` 或 `IspType`。仅调整带宽时也要确认没有顺带改动这些字段，并重新检查单地域带宽和总额；涉及不可更新字段时，恢复原计划或先评估替换影响，不直接执行可能改变入口的更新。
5. **核对模板绑定与返回**：确认 `AcceleratorId` 和 `AccelerateRegion` 分别绑定目标实例 ID 与地域列表，没有误接另一资源输入。创建资源需要 IpSet ID 列表时，用 `Fn::GetAtt` 读取 `IpSetIds`，不能用输入参数、`Ref` 或只读 API 响应替代；官方还列出 `AccelerateRegionIds`、`IpVersions`。创建资源与只读查询各自支持的返回属性分别按对应文档核对。

查询为空、账号无资格和接口临时失败是不同结论，不能互相替代。生成前仍须查询当前 ROS Schema，确认必填属性、嵌套类型、可更新性和返回值；运行时可用性查询不能替代 Schema。无法确认时如实报告，不断言云端已创建、已更新或具备资格。
