# 创建与查询 EAIS 实例

主参考：[弹性加速计算实例 EAIS](knowledge://clouds/aliyun/products/eais/eais.md)。本页覆盖 `ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的创建、复用、依赖和易错边界；字段以官方 [ALIYUN::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance) 和 [DATASOURCE::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance) 为准。

## 何时采用

- 需要新的 EAIS 加速实例并希望由堆栈管理创建与后续变更时，用 `ALIYUN::EAIS::Instance`。
- 只需在模板中引用已有 EAIS 实例的属性而不改动实例时，用 `DATASOURCE::EAIS::Instance`；它是只读数据源，不创建、不修改资源。
- 同一模板既要创建实例又要查询其属性时，两者可并存：数据源的 `InstanceId` 用 `Fn::GetAtt` 引用创建资源的 `InstanceId` 输出，引用同时表达依赖。
- 需要绑定到 ECS 或 ECI 客户端实例时，另用 `ALIYUN::EAIS::ClientInstanceAttachment`，见[绑定 EAIS 到客户端实例](knowledge://clouds/aliyun/products/eais/bind-eais-to-client-instance.md)。

## 创建路径与依赖

`ALIYUN::EAIS::Instance` 的必填输入为 `CreateWithNotebook`、`InstanceType`、`SecurityGroupId`、`VSwitchId`。

- `CreateWithNotebook` 是必填 Boolean：`true` 时经 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 时经 `CreateEai` 创建。需要官方 Notebook 环境时选 `true`；仅需要附加加速资源时选 `false`。经参数提供时，对应参数类型为 `Boolean`。
- `InstanceType` 是 EAIS 独立规格体系，与 ECS 实例规格不同；已核对 Schema 未给出完整可取值列表，选择前查官方资源 Schema 或产品文档，不要虚构或套用 ECS 规格。库存相关规格应在部署前确认可用性。
- `SecurityGroupId`、`VSwitchId` 指向已有安全组和交换机：可由调用方参数提供，也可引用同模板声明的网络资源；EAIS 资源本身不默认创建网络资源。
- 可选能力按业务需要启用，不需要时不主动补默认值：需要实例命名时用 `InstanceName`，需要资源组治理时用 `ResourceGroupId`。已核实的 `PaymentType` 取值为 `PayAsYouGo`。`EnvironmentVar` 用于实例初始化时设置环境变量，类型为 List；列表项结构未在官方 Schema 中展开，写入子字段前先查官方 Schema。

`JupyterUrl` 是输出属性；其返回条件未在官方资料中展开，需要时先查官方资源定义，不要推断。

## 查询、复用与更新策略

`DATASOURCE::EAIS::Instance` 必填 `InstanceId`，常见来源有两种：查询堆栈外已有实例时，由已声明 String 参数提供；查询同模板新建实例时，用 `Fn::GetAtt` 引用 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出。若考虑直接用 `Ref` 引用实例资源，先核实该资源类型 `Ref` 的返回值语义，不能默认它与 `InstanceId` 输出等价。

`RefreshOptions` 只在需要控制堆栈更新时的刷新行为时写入。已核实的常见取值为 `Always`、`Never`，其中 `Never` 表示堆栈更新时不刷新数据源；完整语义与默认值以官方数据源 Schema 为准。

## 可用输出与易错边界

`ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的可用输出一致：`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`、`CreateTime`、`InstanceId`、`InstanceName`、`InstanceType`、`JupyterUrl`、`ResourceGroupId`、`SecurityGroupId`、`VSwitchId`、`ZoneId`。这些属性经 `Fn::GetAtt` 获取，被取属性的目标必须是已声明资源（含数据源资源）。

- `ZoneId` 只出现在输出列表，不要写入 Properties。
- 数据源不是创建资源：缺少 `InstanceId` 即不合法，也不要用 `DATASOURCE::EAIS::Instance` 代替创建。
- `EnvironmentVar` 是 List：不要当对象写；子字段未核实前不要凭字段名推断。
- 不要把 `CreateEai` / `CreateEaiJupyter` 的 API 参数当作 ROS 属性；ROS 属性层级以官方资源 Schema 为准。
- 不要凭 API/SDK 响应字段推断输出属性：已核实输出列表不含 `Status`。
- `Client*` 输出只反映实例上的关联客户端信息，不代表当前模板已配置绑定；绑定必须显式使用 `ALIYUN::EAIS::ClientInstanceAttachment`。
- 条件部署、通用函数与 Outputs 写法见[ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)；条件不影响资源自身必填要求。
