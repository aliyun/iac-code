# 创建 DashVector 集群

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。

## 能力与前提

`ALIYUN::DashVector::Cluster` 创建一个向量检索集群，可独立声明，[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)未声明对其他 ROS 资源的强制依赖。使用前需开通 DashVector 服务（[开通向量检索服务DashVector](https://help.aliyun.com/zh/document_detail/2568083.html)）。三个必填属性确定集群身份与容量（硬约束见主入口「关键约束」，规格与副本选择见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)）；创建后应用通过输出属性接入（见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)）。

## 参数化

- 名称、规格由 `String` 参数、副本数由 `Number` 参数承载，属性内用 `Ref` 引用；希望调用方显式传值的参数不设 `Default`。
- 参数侧可用 `AllowedPattern`/`MinLength`/`MaxLength`（名称）、`AllowedValues`（规格）、`MinValue`/`MaxValue`（副本）做前置校验，但**参数约束不替代资源属性约束**，传入值仍须满足主入口「关键约束」的格式、枚举与范围。
- 只声明必填与确需的属性，不主动补齐可选默认值（如 `IgnoreExisting`）；使用 `Label`、`AssociationProperty` 等参数元数据前先查官方[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)核实语法。

## 按环境条件创建

条件创建是 ROS 通用能力（[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)），常用于只在指定环境创建集群：

- 声明选择器 `String` 参数，`AllowedValues` 列出环境值；每个环境值定义一个条件，用 `Fn::Equals` 比较，惯用写法第一个操作数为 `{"Ref": "<选择器参数>"}`，第二个为对应环境字面量。
- 资源及其输出通过 `"Condition": "<条件名>"` 绑定同一条件；条件为 false 时该分支不创建资源，输出也不会引用未创建的资源。

条件定义的最短片段（`<...>` 为占位符）：

```json
{"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<选择器参数>"}, "<环境值>"]}}}
```

属性硬约束与字段核实顺序见主入口「关键约束」「操作与排查」。
