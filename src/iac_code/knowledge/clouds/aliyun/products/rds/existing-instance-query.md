# 引用既有 RDS 实例并输出属性

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::DBInstance` 只读查询既有 RDS 实例并把结果暴露给 `Fn::GetAtt`；不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- **复用既有实例**：实例由其他流程或团队维护，本模板只读取其配置、网络、状态或保护配置，用于输出或下游配置。
- **为同栈下游提供实例信息**：下游需要实例 ID、端口等值时，先查询再绑定返回属性，避免手写不一致。
- **不承担实例生命周期**：新建、变更或释放实例应使用对应资源或操作，本类型只读。

如果只需要评估可创建规格，请先看 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 声明位置与只读改写

数据源资源与普通资源一样声明在 `Resources` 下，支持引用、依赖、条件与更新；ROS 原生模板没有 `DataSources` section，不要因类型只读而自造分区。按条件启用时在资源上写 `Condition`（条件在 `Conditions` 定义），为 true 才创建该数据源资源。 [数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure) · [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)

只读查询与创建型 `ALIYUN::RDS::DBInstance` 的输入和返回集合不同：改用 `DATASOURCE::RDS::DBInstance` 时删除创建型专属属性，不引用仅创建型存在的返回属性；两类型的输入与返回分别按官方定义核对。

## 输入与刷新决策

| 决策 | 建议 | 边界 |
|------|------|------|
| `DBInstanceId` | 要引用一个确定实例时，显式传入目标实例 ID。 | 官方定义为 `String`、可选、允许更新；省略时的行为按官方定义与实际查询核对。 |
| `RefreshOptions` | 只需要首次查询结果时用默认 `Never`；资源栈更新时必须重读实例属性时用 `Always`。 | 官方有效值仅为 `Never`（默认，栈更新时不刷新）和 `Always`（栈更新时始终刷新）。 |

改变 `DBInstanceId` 即更换查询目标；`RefreshOptions` 只影响栈更新时是否刷新，不冻结云上实例。

## 参数声明与属性绑定

官方输入属性名固定（见上表），参数名由调用方声明，两者不能互相顶替。调用方明确写出参数名或 `Ref` 绑定时，资源属性直接引用该参数；其余输入按官方属性名与类型声明，不套用下游或其他 ROS 类型的属性类型。`DBInstanceId`、`RefreshOptions` 官方均为 `String`；参数化 `RefreshOptions` 时用 `AllowedValues` 列出官方 `Always`、`Never`。外部必须提供的值用无 `Default` 的参数表达；已有明确运维决策时可直接写 `Never` 或 `Always`。必填由「无 `Default`」表达：创建资源栈时未传值且无默认值才会报错；`Parameters` 的 `Required` 字段仅影响控制台前端的必填展示，不参与验证，不能用它表达必填，调用方未要求时不添加。

参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)；属性、枚举与返回值以官方资源定义为准。

给下游资源绑定实例信息时按各自官方定义核对输入与返回集合；实例 ID 只引用本数据源返回的 `DBInstanceId`，不要用 `Engine`、`Port` 等输出顶替。

## 选择输出字段

常用输出按下游需要选择，以下为常见示例，不是完整枚举：

| 输出 | 用途与注意 |
|------|------------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源；它是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性；取值以实例和官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage`、`DBInstanceStorageType` | 核对规格、容量（GB）与存储类型。 |
| `Port`、`ConnectionString`、`InstanceNetworkType`、`VpcId`、`VSwitchId` | 核对端口、连接串、网络类型、VPC 与交换机；连通性结合网络配置判断。 |
| `DBInstanceStatus`、`PayType`、`DeletionProtection` | 判断操作条件（见下方「查询成功后的条件判定」）；迁移处置决策见[配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。 |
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

1. 先确认查询目标与刷新策略，再读 `DBInstanceStatus`、`LockMode` 与 `LockReason`，按官方定义确认实例状态正常且未被锁定。
2. **正常分支**：状态正常且未锁定时，才把返回属性绑定到账号、数据库、授权或连接配置等下游资源。
3. **锁定或异常分支**：状态异常或实例被锁定时，暂停下游配置，按 `LockReason` 给出的原因排查并解除锁定，重查确认恢复后再继续编排；重查时注意 `RefreshOptions` 的影响。
4. **磁盘水位比较**：`DBInstanceDiskUsed`（MB）与 `DBInstanceStorage`（GB）单位不同，须先换算到同一单位再比较，如按 1 GB = 1024 MB 计算 `DBInstanceDiskUsed / (DBInstanceStorage × 1024)`；直接比较两个数值会误判水位。
5. **辅助定位与单位核对**：锁定或异常时结合 `PayType`、`ExpireTime` 与磁盘水位定位原因；`DBInstanceMemory`（MB）、`MaxIOMBPS`（MB/s）、`AvailabilityValue`（%）等带单位返回值同样先核对单位再比较。
6. **下游报错先回到状态判定**：下游配置失败时，先重读状态与锁定字段（按 `RefreshOptions` 取最新值）确认可承接写操作，再核对属性绑定与白名单、网络（`SecurityIPList`、`InstanceNetworkType`、`VpcId`、`Port`），不要先改模板结构。

## 输出引用边界与下游绑定

- 读取查询结果只能用 `{"Fn::GetAtt": ["<资源逻辑ID>", "<返回属性>"]}`：第一项是 `Resources` 下的资源逻辑 ID（如 `ExistingDB`），不是 RDS 实例 ID；第二项必须是该类型官方定义的返回属性（如 `DBInstanceId`、`Engine`、`Port`）。
- `DBInstanceId` 返回云上实例 ID，不是资源逻辑 ID 或输出名。输出 `Value` 只引用实际返回属性，不用输入参数、资源名或输出名替代。
- 读取返回属性用 `Fn::GetAtt`，不推断 `Ref` 直接引用数据源的返回形态。只读查询与创建资源的返回集合不同：`ALIYUN::RDS::ADInfo` 官方仅返回 `DBInstanceId` 与 `ADDNS`，引用前按各类型官方返回值定义核对，不要借用创建型 `ALIYUN::RDS::DBInstance` 或其他 ROS 类型的属性名。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo)

下游资源需要实例信息时直接绑定返回属性。例如给 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege` 或 `ALIYUN::RDS::ADInfo` 的 `DBInstanceId` 传入：

```json
{"DBInstanceId": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}
```

端口、引擎版本等连接或兼容性信息同样引用对应返回属性；能从查询结果取得的值，不要再声明重复的外部参数。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 引用失败时的核对要点

模板校验或引用失败时，先核对 `Type` 为完整的 `DATASOURCE::RDS::DBInstance` 且声明在 `Resources` 下；再对照官方输入属性核对 `DBInstanceId` 与 `RefreshOptions` 的类型、取值和更新语义，确认调用方明确绑定优先、参数类型与官方属性一致；逐个核对 `Fn::GetAtt` 的资源名匹配模板资源逻辑 ID、属性名匹配该类型官方返回定义，并区分实例 ID、资源逻辑 ID 和输出名。静态核对无误后，再检查 `RefreshOptions` 是否影响更新后的取值，或排查网络与权限。完整属性、枚举或返回值定义查本页引用的官方资源页或 ROS 资源类型元数据（`GetResourceType`）；临时失败按产品入口的查证顺序处理，不用其他 ROS 类型的属性替代。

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

## 排查与易错边界

- 把查询成功等同于可继续下游配置，或直接比较磁盘用量与总存储：先按「查询成功后的条件判定」做分支判定与单位换算。
- 查询结果不符或栈更新后属性未变：先确认 `DBInstanceId` 指向目标实例，再按「输入与刷新决策」核对 `RefreshOptions`。
- 参数名误用、单值 `String` 误声明 `Json`、误用另一资源的输入输出：按「参数声明与属性绑定」核对。
- 用 `Required: true` 表达必填或添加调用方未要求的参数字段：`Required` 仅前端展示、不影响验证，必填由无 `Default` 表达，见「参数声明与属性绑定」。
- 把数据源移出 `Resources` 放进自造的顶层 `DataSources` 段：ROS 无此段，见「声明位置与只读改写」。
- 把 `Fn::GetAtt` 第一项写成实例 ID、输出名或参数名：按「输出引用边界与下游绑定」核对两项含义。
- 把 `IncrementSourceDBInstanceId` 有值直接判定为只读或灾备：角色判定规则见「选择输出字段」。
- 输出全部字段：只选下游需要的属性，避免暴露不必要的实例详情。
