# 查询 Lindorm 实例：过滤条件与依赖

本专题覆盖 `DATASOURCE::Lindorm::Instances` 的查询决策：何时查询、如何建立依赖、如何选择过滤条件，以及输出引用与易错边界。字段完整定义以 [官方 ROS 数据源文档](https://help.aliyun.com/zh/ros/developer-reference/alibaba-cloud-data-source-resource-lindorm-instances) 为准。

## 何时采用

- 需要复用或盘点已有 Lindorm 实例，并把查询结果交给后续资源或 `Outputs` 时，声明本资源。
- 需要在同栈实例创建完成后查询该实例时，也采用本资源，但必须先建立依赖。
- 查询不到目标实例时，先核对过滤条件与依赖，不要通过重复创建实例解决查询问题；确认需要新建实例时，改用 [创建 Lindorm 实例：存储、引擎与计费](knowledge://clouds/aliyun/products/lindorm/create-lindorm-instance.md)。
- 数据源只负责查询，不导入、接管或更新已有实例。

## 依赖与引用

- 查询栈外已有实例时，不需要依赖栈内实例资源，直接使用已核实的 ID 或过滤条件。
- 查询同栈创建的实例时，把实例 `InstanceId` 传入数据源输入属性 `InstanceIds`，或显式声明依赖，确保查询发生在实例创建完成之后。最短局部片段如下，占位符须替换为实际资源逻辑 ID：

```json
"InstanceIds": [
  { "Fn::GetAtt": ["<InstanceLogicalId>", "InstanceId"] }
]
```

- `QueryStr` 可以经 `Ref` 引用模板参数，由调用方提供实例名称关键字；这不会建立对实例资源的依赖，按名称查询栈外实例时适用。
- 数据源输入属性 `InstanceIds` 位于 `Properties` 下，用于按 ID 过滤；输出属性 `InstanceIds` 通过 `Fn::GetAtt` 获取查询结果，两者同名但层级和含义不同。
- 查询结果可能为空；引用结果前应结合业务处理空列表或空详情，具体行为按 ROS 数据源语义与用户需求确定。

## 过滤选择

所有输入属性均为可选过滤条件，位于数据源 `Properties` 下，按需组合；组合语义与空条件下的默认返回行为以官方数据源文档为准：

- 按实例 ID 精确查询：`InstanceIds`，列表最多 20 项。
- 按名称模糊查询：`QueryStr`，它是实例名称关键字，不是实例 ID。
- 按实例形态筛选：`ServiceType`，schema 允许 `lindorm`、`lindorm_multizone`、`serverless_lindorm`、`lindorm_standalone`、`lts`；形态语义与适用差异以官方数据源文档为准。
- 按引擎能力筛选：`SupportEngine`，常见取值含义包括 1（搜索引擎）、2（时序引擎）、4（宽表引擎）；其余取值与组合规则在官方摘录中被截断，以官方数据源文档为准。引擎能力与业务选型见 [Lindorm 多模能力与引擎选型](knowledge://clouds/aliyun/products/lindorm/lindorm-capabilities.md)。
- 按管理归属查询：`ResourceGroupId` 按资源组过滤；`Tags` 按标签过滤，最多 5 项，标签项结构官方资料未给出，填写前查询官方 schema。
- `RefreshOptions` 控制栈更新时的数据源刷新策略，schema 允许 `Always` / `Never`；完整语义以官方数据源文档为准。

## 输出与易错边界

- 输出属性（`Fn::GetAtt`）为 `InstanceIds`（查询到的实例 ID 列表）与 `Instances`（实例详情列表），可在 `Outputs` 或后续引用中使用。
- `Instances` 的嵌套字段官方资料未给出；引用具体字段前查询官方资源文档，不要凭字段名推断层级。
- 同栈创建与查询之间缺少依赖时，可能在实例未就绪时得到空结果；优先用 `Fn::GetAtt` 隐式依赖或 `DependsOn`。
- 不要把 `QueryStr` 当成实例 ID 查询条件，也不要把输入属性 `InstanceIds` 与输出属性 `InstanceIds` 混用。
- 多个过滤条件可能互相冲突导致空结果；核对 `ServiceType`、`SupportEngine`、资源组与标签条件和目标实例是否匹配。
- 本页只覆盖查询字段与模板关系，不保证账号权限、地域可见性、实例库存或运行时健康。
