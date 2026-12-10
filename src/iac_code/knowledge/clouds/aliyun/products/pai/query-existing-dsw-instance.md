# 查询已有 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`DATASOURCE::PaiDswApi::Instance` 用于按实例 ID 查询单个已有 DSW 实例的基础信息。它是只读数据源，不创建、修改或重启实例。适合调用方已经拥有实例 ID，并希望把实例属性纳入模板引用或输出的场景；需要新建 DSW 环境时，改用[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。

## 实例来源

`InstanceId` 是数据源唯一的必填输入，字符串，位于 `Properties` 下（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)）。

- **查询栈外已有实例**：由调用方通过参数（`{"Ref": "<实例ID参数名>"}`）或已核实字面量提供实例 ID。适合复用由其他流程创建并维护的实例；实例是否存在、账号是否有权限、地域是否匹配均属运行时前提，模板结构核对不能证明这些条件已满足。
- **串联同栈新建实例**：`InstanceId` 取自创建资源的引用（`{"Ref": "<创建资源逻辑ID>"}`）或其输出（`{"Fn::GetAtt": ["<创建资源逻辑ID>", "InstanceId"]}`），与 `ALIYUN::PaiDswApi::Instance` 组合。引用关系会表达先创建实例、再查询信息，无需额外 `DependsOn`。

## 刷新与条件化

- `RefreshOptions`（字符串，可选）已核实 `AllowedValues` 为 `Always`、`Never`，默认 `Never`。`Never` 表示栈更新时不刷新数据源，`Always` 表示更新时重新查询；需要每次更新后读取最新属性时才显式启用 `Always`。
- `Ref` 创建资源返回实例 `InstanceId`（字符串）；`Ref` 该数据源可能返回 `String | Null`。若数据源与某个条件绑定，引用其输出的输出项应与数据源使用同一 `Condition`，避免条件为假时引用被跳过的数据源；条件为假时 ROS 跳过该数据源及相关输出。
- 数据源只控制查询时机，不控制实例生命周期；不要用它表达创建、修改或删除意图。

## 输出与创建资源的差别

数据源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`ImageUrl`、`InstanceId`、`InstanceName`、`Labels`、`PaymentType`、`WorkspaceId`。

该集合是创建资源输出的子集，不含 `EnvironmentVariables`、`UserVpc`、`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`。需要这些属性时必须对创建资源使用 `Fn::GetAtt`，对数据源写这些属性名会校验失败；栈外已有实例需要这些信息时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)并核对官方资料。`PaymentType` 在两类资源中都是输出属性，不是输入属性，不要写入任何一方的 `Properties`。

## 容易踩的坑

- 数据源必填输入是 `InstanceId`，不是 `EcsSpec`、`ImageUrl`、`InstanceName`；不要复制创建资源的必填字段。
- `RefreshOptions` 属于数据源；`SaveImage`、`EnvironmentVariables`、`UserVpc` 属于创建资源，不能混写。
- `InstanceName` 的命名约束只作用于创建资源的输入；数据源没有 `InstanceName` 输入，只输出查询到的名称。
- 查询结果代表查询时点的属性；`RefreshOptions=Never` 时，栈更新不会自动反映实例在栈外的后续变化。
