# 查询 EAIS 实例

## 何时采用

需要读取一个已有或同栈创建的 EAIS 实例属性，并把结果用于 `Outputs` 或其他资源引用时，声明 `DATASOURCE::EAIS::Instance`。该类型是只读数据源，不创建、不修改实例；需要新建实例时见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md)。

## InstanceId 来源决策

- **查询堆栈外已有实例**：由调用方提供实例 ID，并在 `Properties.InstanceId` 中引用对应 String 参数。适合复用现有资源、不引入创建依赖。
- **查询同模板新建实例**：通过 `Fn::GetAtt` 引用已声明 `ALIYUN::EAIS::Instance` 的 `InstanceId` 输出，例如 `{"Fn::GetAtt": ["<创建实例资源>", "InstanceId"]}`。该引用同时表达“先创建、后查询”的依赖，不要仅靠资源名称或声明顺序表达隐含关系。
- 若考虑直接用 `Ref` 引用 EAIS 实例资源，先核实该资源类型 `Ref` 的返回值语义；不要默认它与 `InstanceId` 输出等价。

## 刷新策略

`RefreshOptions` 控制堆栈更新时数据源的刷新行为。已核实允许值为 `Always`、`Never`，其中 `Never` 表示不刷新；默认值未在摘要中给出。仅在需要控制更新刷新行为时写入，未要求时不主动补默认值。完整语义以 [DATASOURCE::EAIS::Instance Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance) 为准。

## 可引用输出

官方摘要显示 `ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的 `Fn::GetAtt` 输出一致：

`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`、`CreateTime`、`InstanceId`、`InstanceName`、`InstanceType`、`JupyterUrl`、`ResourceGroupId`、`SecurityGroupId`、`VSwitchId`、`ZoneId`。

- 输出目标必须是已声明的资源或数据源逻辑 ID，属性名必须在上表内。
- `ZoneId` 是输出属性，不是创建或查询输入；需要可用区信息时从输出获取。
- 已核实输出列表不含 `Status`，不要凭 API/SDK 响应字段推断 ROS 输出。
- `JupyterUrl` 的返回条件未在摘要中给出；依赖前先查官方 Schema，不要把其存在与否作为非 Notebook 模式的运行判断。
- `Client*` 输出存在不代表模板配置了绑定；绑定边界见[EAIS 产品能力与选型](knowledge://clouds/aliyun/products/eais/product-capabilities.md)。

## 条件化查询

需要按环境开关查询时，数据源资源与对应 `Outputs` 使用同一个已声明条件，避免只对资源或输出一方启用。条件函数与 Outputs 的通用写法见[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- 数据源只读，不能替代创建资源；`InstanceId` 必填，缺失即不满足 Schema。
- 查询已有实例时不要为了取得输出而新建实例；应提供既有实例 ID。
- `RefreshOptions` 默认值未知，不要主动补写或引入历史取值。
- 排查查询结果不符合预期时，先核对 `InstanceId` 是否指向预期实例、`RefreshOptions` 是否被写入、目标实例是否仍存在。

## 官方资料

- `DATASOURCE::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance>
- `ALIYUN::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance>
