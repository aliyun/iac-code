# 查询已有 PAI-DSW 实例

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`DATASOURCE::PaiDswApi::Instance` 用于按实例 ID 查询单个已有 DSW 实例的基础信息。它是只读数据源，不创建、修改、删除或重启实例。适合调用方已经拥有实例 ID，并希望把实例属性纳入模板引用或输出的场景；需要新建 DSW 环境时，改用[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。

## 实例来源

`InstanceId` 是数据源唯一必填输入，位于 `Properties` 下（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)）。已核实的输入只有 `InstanceId`（必填、允许更新）与 `RefreshOptions`（可选、允许更新）；本页的必填集合、`RefreshOptions` 取值与输出集合均已对照该官方资源页核实，可直接作为 schema 依据；其他部署模式若出现条件必选项，仍按官方资源定义核对。资料分工、查询顺序与冲突处理见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。

- **查询栈外已有实例**：由调用方通过参数或已核实字面量提供实例 ID。适合复用由其他流程创建并维护的实例；实例是否存在、账号是否有权限、地域是否匹配均属运行时前提，模板结构核对不能证明这些条件已满足。
- **串联同栈新建实例**：从创建资源或其 `InstanceId` 输出取得实例标识，可与 `ALIYUN::PaiDswApi::Instance` 组合。引用关系会表达先创建实例、再查询信息，不需要仅为依赖再添加冗余依赖字段。

把旧栈引用的栈外实例换成另一台时，改绑前判别、刷新选择与改绑后输出核对见[跨栈复用已有 PAI-DSW 实例并改绑查询目标](knowledge://clouds/aliyun/products/pai/reuse-existing-dsw-instance-across-stacks.md)。

## 刷新与条件化

- `RefreshOptions` 已核实取值 `Always`、`Never`，默认 `Never`。`Never` 表示栈更新时不刷新数据源，`Always` 表示更新时重新查询；需要每次更新后读取最新属性时才显式启用 `Always`。
- `Ref` 该数据源可能返回 `String | Null`。若数据源与某个条件绑定，引用其输出的输出项应与数据源使用同一 `Condition`，避免条件为假时引用被跳过的数据源。
- 数据源只控制查询时机，不控制实例生命周期；不要用它表达创建、修改或删除意图。

## 输出

数据源可通过 `Fn::GetAtt` 输出：`Accessibility`、`Datasets`、`EcsSpec`、`ImageUrl`、`InstanceId`、`InstanceName`、`Labels`、`PaymentType`、`WorkspaceId`。

`InstanceId` 既是唯一必填输入，也在上述输出集合中：输入是查询条件（指定要查哪台实例），输出是查询到的实例 ID。把已有实例的 ID 交给下游引用或栈输出时，直接 `Fn::GetAtt` 读该输出即可。

该集合是创建资源输出的子集，不含 `EnvironmentVariables`、`UserVpc`、`InstanceUrl`、`JupyterlabUrl`、`TerminalUrl`、`WebIDEUrl`。同栈创建的实例可从创建资源取这些输出；栈外已有实例需要这些信息时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)并核对官方资料。

需要确认已有实例的实际可见性时，读取 `Accessibility` 输出，不要按实例用途或名称推断；两值语义与边界见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。

## 容易踩的坑

- 数据源必填输入是 `InstanceId`，不是 `EcsSpec`、`ImageUrl`、`InstanceName`；不要复制创建资源的必填字段。
- 必填输入 `InstanceId` 经参数绑定时，必填性由不提供 `Default` 表达，不要额外写 `Required` 字段；`Required` 的前端展示语义与通用参数规则见[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)。
- `RefreshOptions` 属于数据源；`SaveImage`、`EnvironmentVariables`、`UserVpc` 属于创建资源，不能混写。
- `InstanceName` 的命名约束作用于创建输入；数据源没有 `InstanceName` 输入，只输出查询到的名称。
- 查询结果代表查询时点的属性；`RefreshOptions=Never` 时，栈更新不会自动反映实例在栈外的后续变化。
- 数据源只读，不能用来修改 `Accessibility` 或其他实例属性；可见性调整属于创建资源的更新操作。
