# 引用既有 RDS 实例并输出属性

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::DBInstance` 只读查询既有 RDS 实例并把结果暴露给 `Fn::GetAtt`；不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- **复用既有实例**：实例由其他流程或团队维护，本模板只读取其配置、网络、状态或保护配置，用于输出或下游配置；新建、变更或释放实例改用对应资源或操作，本类型不承担生命周期。
- **为同栈下游提供实例信息**：下游需要实例 ID、端口等值时，先查询再绑定返回属性，避免手写不一致。
- **迁移前保护核对**：任务包含源实例处置、释放保护、计费、灾备或状态锁定核对时，先用本类型读取实例级返回值；只确定数据库清单时改用 `DATASOURCE::RDS::Databases`。分流顺序见 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)。

仅查询或输出既有实例属性时本页足够，输入、参数绑定、输出引用与核对要点均已覆盖；本类型返回实例属性，不含实例下的数据库清单，需要库名、字符集或各库账号信息时改用 `DATASOURCE::RDS::Databases`，见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)；只有新建/变配选型才需要读 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 声明位置与只读改写

数据源资源与普通资源一样声明在 `Resources` 下，支持引用、依赖、条件与更新；ROS 原生模板没有 `DataSources` section，不要因类型只读而自造分区。按条件启用时在资源上写 `Condition`（条件在 `Conditions` 定义），为 true 才创建该数据源资源。消费该数据源 `Fn::GetAtt` 的输出或下游资源须与数据源处于同一有效分支；跳过查询的路径不能保留指向未启用数据源的输出，否则该分支会引用未创建的资源。条件名、操作数与资源逻辑 ID 是调用方给出的模板需求，不是 RDS 产品枚举。 [数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure) · [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)

只读查询与创建型 `ALIYUN::RDS::DBInstance` 的输入和返回集合不同：改用本数据源时删除创建型专属属性，不引用仅创建型存在的返回属性。输入仅 `DBInstanceId`、`RefreshOptions`（均可选）；不要为「补齐必填」加入创建型属性或其他产品输入。

## 输入与刷新决策

| 决策 | 建议 | 边界 |
|------|------|------|
| `DBInstanceId` | 要引用一个确定实例时，显式传入目标实例 ID。 | 官方定义为 `String`、可选、允许更新；省略时的行为按官方定义与实际查询核对。 |
| `RefreshOptions` | 只需要首次查询结果时用默认 `Never`；资源栈更新时必须重读实例属性时用 `Always`。 | 官方有效值仅为 `Never`（默认，栈更新时不刷新）和 `Always`（栈更新时始终刷新）。 |

改变 `DBInstanceId` 即更换查询目标；`RefreshOptions` 只影响栈更新时是否刷新，不冻结云上实例。

## 参数声明与属性绑定

资源 `Properties` 的键固定用官方属性名；参数名是 `Parameters` 层由调用方决定的另一套命名，两者不能互相顶替，「传/另传某属性」只指明属性键，不等于指定参数名。调用方显式写出资源逻辑 ID、参数名或 `Ref` 目标时按其所写绑定；未显式指定时按调用方给出的命名规则声明，不默认把属性名当参数名。输入类型按官方属性定义，不套用下游或其他 ROS 类型：`DBInstanceId`、`RefreshOptions` 均为 `String`；参数化 `RefreshOptions` 时用 `AllowedValues` 列出官方 `Always`、`Never`。外部必须提供的值用无 `Default` 的参数表达，已有明确运维决策时可直接写 `Never` 或 `Always`。必填由「无 `Default`」表达；`Parameters` 的 `Required` 字段仅影响控制台前端必填展示，不参与验证，不能用它表达必填，调用方未要求时不添加。参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)，属性、枚举与返回值以官方资源定义为准。

给下游资源绑定实例信息时按各自官方定义核对输入与返回集合；实例 ID 只引用本数据源返回的 `DBInstanceId`，不要用 `Engine`、`Port` 等输出顶替。

## 选择输出字段

常用输出按下游需要选择，以下为常见示例，不是完整枚举：

| 输出 | 用途与注意 |
|------|------------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源；它是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性；取值以实例和官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage`、`DBInstanceStorageType`、`MaxIOPS` | 核对规格、容量（GB）、存储类型与 IOPS 上限；据此区分容量不足与仅 IOPS 不足，变配分支见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。 |
| `Port`、`ConnectionString`、`InstanceNetworkType`、`VpcId`、`VSwitchId` | 核对端口、连接串、网络类型、VPC 与交换机；连通性结合网络配置判断。 |
| `DBInstanceStatus`、`PayType`、`DeletionProtection` | 判断操作条件（见下方「查询成功后的条件判定」）；仅在计划释放/退订源实例时读[配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。 |
| `DBInstanceType`、`IncrementSourceDBInstanceId` | 辅助判断角色；官方说明未返回 `IncrementSourceDBInstanceId` 表示主实例，有值时还需结合实例类型核对。 |
| `Category`、`ServerlessConfig` | 判定既有实例的系列与形态（常规或 Serverless，结合 `PayType`）；能否人工暂停、是否依赖自动启停按[实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)判定，不从规格代码推断形态。 |

完整输出列表见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

## 查询成功后的条件判定

查询成功只说明读到了实例属性，不代表可承接账号、数据库、授权或连接等下游配置。继续编排前先读下表判定字段；取值含义以官方返回值定义为准。 [DescribeDBInstanceAttribute](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describedbinstanceattribute)

| 判定字段 | 官方含义与单位 |
|------|------|
| `DBInstanceStatus` | 实例状态 |
| `LockMode` | 实例锁定模式 |
| `LockReason` | 锁定原因 |
| `DBInstanceDiskUsed` | 实例磁盘使用量，单位 MB |
| `DBInstanceStorage` | 实例存储空间，单位 GB |

排查顺序与条件分支：

1. 先确认查询目标与刷新策略，再读 `DBInstanceStatus`、`LockMode`、`LockReason`，按官方定义确认状态正常且未锁定。
2. **正常分支**：状态正常且未锁定，才把返回属性绑定到账号、数据库、授权或连接配置等下游资源。
3. **锁定或异常分支**：暂停下游配置，按 `LockReason` 排查并解除锁定，重查确认恢复后再继续编排；重查注意 `RefreshOptions` 的影响。
4. **磁盘水位与单位核对**：`DBInstanceDiskUsed`（MB）与 `DBInstanceStorage`（GB）单位不同，先换算再比较，如按 1 GB = 1024 MB 计算 `DBInstanceDiskUsed / (DBInstanceStorage × 1024)`，直接比较数值会误判水位；`DBInstanceMemory`（MB）、`MaxIOMBPS`（MB/s）、`AvailabilityValue`（%）等带单位返回值同样先核对单位。
5. **辅助定位**：锁定或异常时结合 `PayType`、`ExpireTime` 与磁盘水位定位原因。
6. **下游报错先回到状态判定**：先重读状态与锁定字段（按 `RefreshOptions` 取最新值）确认可承接写操作，再核对属性绑定与白名单、网络（`SecurityIPList`、`InstanceNetworkType`、`VpcId`、`Port`），不要先改模板结构。

## 输出引用边界与下游绑定

- 读取查询结果只能用 `{"Fn::GetAtt": ["<资源逻辑ID>", "<返回属性>"]}`：第一项是 `Resources` 下的资源逻辑 ID（如 `ExistingDB`），不是 RDS 实例 ID；第二项必须是该类型官方定义的返回属性（如 `DBInstanceId`、`Engine`、`Port`）。
- `DBInstanceId` 返回云上实例 ID。输出 `Value` 只引用实际返回属性，不用输入参数、资源名或输出名替代。
- 读取返回属性用 `Fn::GetAtt`，不推断 `Ref` 直接引用数据源的返回形态。只读查询与创建资源的返回集合不同：`ALIYUN::RDS::ADInfo` 官方仅返回 `DBInstanceId` 与 `ADDNS`，引用前按各类型官方返回值定义核对，不要借用创建型 `ALIYUN::RDS::DBInstance` 或其他 ROS 类型的属性名。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) ADInfo 的首次配置与变更判定见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。

下游资源需要实例信息时直接绑定返回属性。例如给 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege` 或 `ALIYUN::RDS::ADInfo` 的 `DBInstanceId` 传入：

```json
{"DBInstanceId": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}
```

端口、引擎版本等连接或兼容性信息同样引用对应返回属性；能从查询结果取得的值，不要再声明重复的外部参数。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 最小局部片段

局部片段（非完整模板），参数名为显式指定：

```json
{"TargetDBInstanceId":{"Type":"String"},"TargetRefreshOptions":{"Type":"String"}}
```

```json
{"Resources": {"ExistingDB": {"Type": "DATASOURCE::RDS::DBInstance", "Properties": {"DBInstanceId": {"Ref": "TargetDBInstanceId"}, "RefreshOptions": {"Ref": "TargetRefreshOptions"}}}}}
```

```json
{"QueriedInstanceId": {"Value": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}}
```

## 排查顺序与易错边界

校验或引用失败时按序核对：① `Type` 为完整 `DATASOURCE::RDS::DBInstance` 且声明在 `Resources` 下，没有自造的顶层 `DataSources` 段；② `DBInstanceId`、`RefreshOptions` 的类型（均 `String`，单值不声明 `Json`）、取值与调用方明确绑定，参数名按调用方约定而非属性名，必填由无 `Default` 表达而非 `Required: true`，不添加调用方未要求的参数字段，也不因业务场景词引入其他产品资源或其输入；③ 每个 `Fn::GetAtt` 的第一项是资源逻辑 ID（不是实例 ID、输出名或参数名），第二项是该类型官方返回属性，不借用其他 ROS 类型的属性名。静态核对无误后再查 `RefreshOptions` 对更新后取值的影响或网络、权限；完整属性与枚举查官方资源页或 `GetResourceType`。

其余易错点：把查询成功等同于可继续下游配置，或直接比较磁盘用量与总存储（先按「查询成功后的条件判定」分支与换算）；查询结果不符或栈更新后属性未变（核对 `DBInstanceId` 指向与 `RefreshOptions`）；把 `IncrementSourceDBInstanceId` 有值直接判定为只读或灾备（见「选择输出字段」）；输出全部字段（只选下游需要的属性，避免暴露不必要的实例详情）。
