# 分布式子实例查询条件与漏查排查

相关入口：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 何时采用

`DATASOURCE::REDIS::Instances` 用于查询多个 Redis 实例的信息，是只读数据源：读取已有实例，不创建、修改或释放实例，也不接管实例生命周期。适合迁移前盘点实例、核对分布式实例的子实例清单，以及为白名单、公网地址等配置核对准备对象列表。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-redis-instances)

该入口用于查询实例信息；需要创建实例或写入白名单、公网地址、审计保留天数等配置时，使用对应的资源类型，不要把本数据源当作纳管入口。

## 查询条件与结果范围

返回范围由筛选条件共同决定：`ResourceGroupId` 限定资源组，`InstanceIds` 按实例 ID 精确查询（多个 ID 用英文逗号分隔），`SearchKey` 按实例名称或 ID 模糊搜索；`ArchitectureType`、`InstanceStatus` 等条件可继续收窄范围。以上为常见筛选条件，完整属性与可运行示例见官方资源定义，未填写筛选条件时的完整返回范围也以该定义为准。

`GlobalInstance` 用于控制是否返回分布式实例中的子实例，依据[官方实例查询定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-redis-instances)：

- `GlobalInstance=true`：只返回子实例信息。目标是分布式实例的子实例时选该值，并以子实例结果作为迁移与配置核对清单；它不是父实例与子实例的全量，结果不含父实例。
- `GlobalInstance=false`：不返回子实例信息。该取值只说明结果中不含子实例，不能据此判断实例没有子实例（结果不含子实例≠不存在子实例），也不能承诺结果一定返回父实例或全部实例。
- `GlobalInstance` 为可选的 String 属性，允许更新；改取值会改变返回范围。该属性的默认值、完整返回字段与父实例的查询方式以官方资源定义为准，本页不补默认值、未列出的返回字段或父实例查询方式。

## 取值选择

| 核对目标 | 取值 | 结果范围 |
|---|---|---|
| 分布式实例的子实例清单 | `GlobalInstance=true` | 只返回子实例，不含父实例 |
| 结果中不需要子实例 | `GlobalInstance=false` | 不返回子实例，不等于返回全部实例 |
| 父实例清单 | 不能用 `false` 推断 | 以官方资源定义为准 |

决策规则：目标为子实例时选 `true`；`false` 只表示不返回子实例，不能作为「返回全部实例」或「没有子实例」的依据；需要父实例时按官方定义确认查询方式。

## 漏查排查

1. 确认查询入口：使用 `DATASOURCE::REDIS::Instances` 查询实例信息，不要把创建、配置类资源当作查询入口。
2. 核对 `GlobalInstance` 的实际取值：要查子实例时应显式设为 `true`；未设置或设为 `false` 时，不能假定结果包含子实例，未设置时的默认行为以官方资源定义为准。
3. 结果为空或缺少子实例时，不要直接判定没有子实例：先确认资源组、实例 ID、架构、状态等筛选条件是否把目标实例过滤掉，再确认 `GlobalInstance` 取值；`false` 的语义是「不返回子实例」，不是「子实例不存在」。
4. 需要父实例时，不要把 `false` 的结果当作父实例清单；按官方资源定义确认父实例的查询方式。
5. 将查询结果与迁移、配置核对清单逐项比对，确认子实例对象已纳入，避免因结果范围误读漏排对象。

常见误判：

- 把 `false` 当成「返回全部实例」，看到结果不含子实例就判断没有子实例，导致迁移与配置核对清单漏掉子实例对象。
- 把 `true` 当成「父实例与子实例全量」，导致清单只含子实例、缺少父实例对象。
- 结果为空就直接判定「无实例」，实际可能是资源组、架构、实例状态等筛选条件过窄。

## 资源依赖与参数绑定

- 依赖已存在的实例：数据源只读查询，查询对象须已存在且在查询范围内；查询无结果不等于实例不存在，先核对筛选条件与查询范围。
- 与实例同栈部署时，用 `Ref` 把实例资源引用进 `InstanceIds` 等查询条件建立依赖，由 ROS 保证先创建实例再查询；复用已有实例时由参数传入筛选条件。
- 筛选属性只绑定承载该取值的参数：例如 `ResourceGroupId` 引用资源组 ID 参数（`String`），不要引用仅用于控制启用条件的开关参数；开关参数通过资源或输出的 `Condition` 生效，不作为筛选属性的值。
- 输出属性按官方定义使用：官方列出的可用输出为 `InstanceIds` 与 `Instances`；栈输出或下游引用按这两个属性名取值，不要假设存在其他输出属性。
- 输入与输出同名但用途不同：输入属性 `InstanceIds` 用于指定要查询的实例 ID（多个 ID 用英文逗号分隔），输出 `InstanceIds` 是官方列出的返回属性；不要把输入筛选值当作查询结果。
- 参数类型按属性定义填写：`ResourceGroupId` 等字符串筛选属性用 `String` 参数；其他属性的类型与取值以官方资源定义为准。
- 与写入型资源分开：`ALIYUN::REDIS::Whitelist`、`ALIYUN::REDIS::Connection`、`ALIYUN::REDIS::AuditLogConfig` 使用单个 `InstanceId`（单数）指向目标实例，本数据源用 `InstanceIds`（复数）作筛选输入，不要把另一资源的输入名或输出名套到本数据源。相关操作见[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)、[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)、[审计日志配置迁移核对](knowledge://clouds/aliyun/products/redis/audit-log-migration.md)。
- 刷新行为：`RefreshOptions` 控制更新栈时数据源的刷新策略，取值 `Always`、`Never`；完整语义与默认值以官方资源定义为准，排查「更新栈后结果未变」时先核对该属性。

## 易错边界

- 只读与创建混淆：本数据源只查询实例信息，不创建实例，也不修改实例配置；需要创建或修改时使用对应资源。
- `GlobalInstance` 允许更新，改取值会改变返回范围；更新栈后按新范围重新核对下游清单，不要沿用旧结果。
- `false` 不等于「没有子实例」，`true` 不等于「父子全量」；两者都不能单独推出实例的实际父子关系。
- 默认值、未列出的返回字段与父实例查询方式以官方资源定义为准，不要自行补全；完整属性、返回字段与示例见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-redis-instances)。
