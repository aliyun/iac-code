# 复用已有 DashVector 集群与引用输出

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。

## 复用已有集群

- 同一账户中不允许两个相同的 `ClusterName` 同时存在（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）；新建前先确认名称不与已有集群冲突。
- `IgnoreExisting`（boolean，可选）控制集群已存在时的处理：取 `False` 时 ROS 执行唯一性检查，同名集群已存在则报错。默认值与取 `True` 时的完整行为以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)或 `GetResourceType` 返回为准，启用前先核实，不凭猜测写入。
- 仅在需要容忍同名集群已存在的场景启用该属性；普通新建不主动补齐。
- 官方 schema 未提供直接导入或引用非本栈已有集群的属性；跨栈复用的接入方式以官方文档为准，不臆造引用字段。

## 输出与下游引用

- 创建资源 `ALIYUN::DashVector::Cluster` 的 `Fn::GetAtt` 输出共三个（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）：`Endpoint`（集群接入地址）、`InstanceId`（实例 ID）、`ClusterName`（实例名称）。实例 ID 一律写 `{"Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"]}`，应用接入地址用 `Endpoint`；资源文档只列出上述三个 `Fn::GetAtt` 返回值，未声明资源级 `Ref` 的返回值，不要用资源级 `Ref`、`ClusterName` 或输入参数值顶替 `InstanceId`。`ClusterName` 是名称不是 ID，`Status` 等不在该列表的属性名不得使用。这些是**本创建资源**的返回属性，按本资源核对，不与其他资源或只读查询的返回属性混用，也不臆造本目录未覆盖的查询类型。
- `Fn::GetAtt` 第一个元素必须是 `Resources` 中实际声明的集群逻辑 ID（[Fn::GetAtt](https://help.aliyun.com/zh/ros/user-guide/function-getatt)），不是 `Outputs` 条目名或类型短名；参数与伪参数只能作为 `Ref` 的目标，不能出现在 `Fn::GetAtt` 第一元素位置，两个函数的合法目标集合不得混用。
- **栈输出取值须落在已声明属性上**：资源文档只声明上述三个 `Fn::GetAtt` 返回值，未声明资源级 `Ref` 返回值；读取本集群返回值的 Output 条目须按语义选定具体属性——实例标识用 `InstanceId`、接入地址用 `Endpoint`、名称用 `ClusterName`，不要臆造裸 `Ref` 输出。调用方要求「导出集群」「对应集群」不能推翻资源文档对返回值的声明；`Endpoint` 等属性的语义细节以 `GetResourceType` 或官方资源文档为准。
- 条件化创建的集群被跳过（条件为 false）时，直接引用其输出属性的下游资源不会自动跳过；下游须共享与集群等价的条件，或改接经核实的替代输入；`DependsOn` 与空值伪参数都不能替代这两种做法。判定口径与写法见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)「条件创建的下游依赖决策」。

新建集群的属性约束、按环境条件创建、输出与资源绑定同一条件，以及下游直接消费者共享条件或改接经核实替代输入的决策，见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。
