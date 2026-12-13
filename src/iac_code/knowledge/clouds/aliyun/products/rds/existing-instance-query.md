# 引用既有 RDS 实例并输出属性

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::DBInstance` 用于查询 RDS 实例，并把查询结果暴露给 `Fn::GetAtt`。它适合“实例已经存在，模板只读取其配置、网络或状态”的场景；该数据源不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- **复用既有实例**：实例由其他流程或团队维护，本模板只引用实例 ID、引擎版本、规格、存储、网络、状态或保护配置，用于输出或下游配置。
- **为同栈下游配置提供实例信息**：账号、数据库、授权或连接配置需要实例 ID、端口等值时，先查询再绑定返回属性，避免手写不一致的值。
- **不承担实例生命周期**：新建、变更或释放实例应使用对应资源或操作，本类型只读。

如果只需要评估可创建规格，请先看 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 输入与刷新决策

| 决策 | 建议 | 边界 |
|------|------|------|
| `DBInstanceId` | 要引用一个确定实例时，显式传入目标实例 ID。 | 官方定义为 `String`、可选、允许更新；省略时的行为不在本页推断，按官方定义与实际查询核对。 |
| `RefreshOptions` | 只需要首次查询结果时用默认 `Never`；资源栈更新时必须重读实例属性时用 `Always`。 | 官方有效值仅为 `Never`（默认，栈更新时不刷新）和 `Always`（栈更新时始终刷新）。 |

改变 `DBInstanceId` 即更换查询目标；`RefreshOptions` 只影响栈更新时是否刷新，不冻结云上实例。本页字段不是校验白名单，属性与返回值以官方文档为准。

## 参数声明与属性绑定

官方输入属性名固定（见上表），参数名由调用方声明；属性名是资源输入，参数名是外部值入口，不能互相顶替。按以下顺序逐资源核对，避免误接另一资源的输入：

1. **显式绑定优先**：调用方明确写出参数名、专用参数名或 `Ref` 绑定时，只声明这一个参数，参数类型照官方属性定义，资源属性直接写 `{"Ref": "<指定参数名>"}`；不要为该属性再生成默认参数，也不要把单值输入包装成对象后拆键。
2. **默认命名仅用于其余输入**：需求只写属性名或取值约束、未写参数名时，才按「资源逻辑 ID + 属性原名」生成唯一参数，例如 `ExistingDB` 的 `DBInstanceId`、`RefreshOptions` 分别对应 `ExistingDBDBInstanceId`、`ExistingDBRefreshOptions`；“传入 `DBInstanceId` 属性”不等于指定参数名 `DBInstanceId`。
3. **类型跟随资源定义**：本数据源的 `DBInstanceId`、`RefreshOptions` 官方均为 `String`；不要按下游资源或另一个 ROS 类型的属性类型套用。未约定对象或列表结构时不要声明 `Json`，只有明确对象结构并给出键名时才用 `Json` 取键。
4. **枚举与外部输入**：参数化 `RefreshOptions` 时用 `AllowedValues` 完整列出官方 `Always`、`Never`；外部必须提供的值用无 `Default` 的参数表达。
5. **可直接决策的值写字面量**：`RefreshOptions` 已有明确运维决策时可直接写 `Never` 或 `Always`；只有调用方需要在部署时选择该策略时才参数化。
6. **元数据只按明确要求写入**：`Description`、`Metadata` 等是可选描述，不改变查询行为；调用方限定只用指定字段时不要自行添加，参数只保留 `Type` 及被要求的 `AllowedValues`、`NoEcho`。

参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)，属性、枚举与返回值依据见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

给下游 RDS 资源绑定实例信息时，逐个按各自官方定义核对输入与返回集合；实例 ID 引用本数据源返回的 `DBInstanceId`，不要把 `Engine`、`Port` 等输出当作实例 ID。

## 选择输出字段

常用输出按下游需要选择，以下为常见示例，不是完整枚举：

| 输出 | 用途与注意 |
|------|------------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源；它是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性；取值以实例和官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage`、`DBInstanceStorageType` | 核对规格、容量（GB）与存储类型。 |
| `Port`、`ConnectionString`、`InstanceNetworkType`、`VpcId`、`VSwitchId` | 核对连接端口、连接串、网络类型、VPC 与交换机；实际可连通性结合网络配置判断。 |
| `DBInstanceStatus`、`PayType`、`DeletionProtection` | 判断操作条件（见下方「查询成功后的条件判定」）、计费与释放保护；计费细节不在本页推断。 |
| `DBInstanceType`、`IncrementSourceDBInstanceId` | 辅助判断角色；官方说明未返回 `IncrementSourceDBInstanceId` 表示主实例，有值时还需结合实例类型核对。 |

完整输出列表见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

## 查询成功后的条件判定

查询成功只说明读到了实例属性，不代表实例能正常承接账号、数据库、授权或连接等下游配置。继续编排前先读下表判定字段；取值含义以官方返回值定义为准，本页不列举完整取值。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance) · [DescribeDBInstanceAttribute](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describedbinstanceattribute)

| 判定字段 | 官方含义与单位 |
|------|------|
| `DBInstanceStatus` | 实例状态 |
| `LockMode` | 实例锁定模式 |
| `LockReason` | 锁定原因 |
| `DBInstanceDiskUsed` | 实例磁盘使用量，单位 MB |
| `DBInstanceStorage` | 实例存储空间，单位 GB |

排查顺序与条件分支：

1. 先按「静态复核顺序」确认查询目标与刷新策略，再读 `DBInstanceStatus`、`LockMode` 与 `LockReason`，按官方定义确认实例状态正常且未被锁定。
2. **正常分支**：状态正常且未锁定时，才把返回属性绑定到账号、数据库、授权或连接配置等下游资源。
3. **锁定或异常分支**：状态异常或实例被锁定时，暂停下游配置，按 `LockReason` 给出的原因排查并解除锁定，重查确认恢复后再继续编排；重查时注意 `RefreshOptions` 的影响。
4. **磁盘水位比较**：`DBInstanceDiskUsed`（MB）与 `DBInstanceStorage`（GB）单位不同，须先换算到同一单位（如按 1 GB = 1024 MB）再计算占用比例，例如 `DBInstanceDiskUsed / (DBInstanceStorage × 1024)`；直接比较两个数值会误判水位。
5. **辅助定位与单位核对**：锁定或异常时结合 `PayType`、`ExpireTime` 与磁盘水位定位原因，取值含义以官方 `DBInstanceStatus`、`LockReason` 定义为准；`DBInstanceMemory`（MB）、`MaxIOMBPS`（MB/s）、`AvailabilityValue`（%）等带单位返回值同样先核对单位再比较。
6. **下游报错先回到状态判定**：账号、数据库、授权或连接配置失败时，先重读状态与锁定字段（按 `RefreshOptions` 确保取到最新值）确认实例可承接写操作，再核对属性绑定与白名单、网络（`SecurityIPList`、`InstanceNetworkType`、`VpcId`、`Port`），不要先改模板结构。

## 输出引用边界与下游绑定

- 读取查询结果只能用 `{"Fn::GetAtt": ["<资源逻辑ID>", "<返回属性>"]}`：第一项是 `Resources` 下的资源逻辑 ID（如 `ExistingDB`），不是 RDS 实例 ID；第二项必须是官方为 `DATASOURCE::RDS::DBInstance` 定义的返回属性（如 `DBInstanceId`、`Engine`、`Port`）。
- `DBInstanceId` 返回云上实例 ID；资源逻辑 ID 只是模板内引用键，输出名是调用方自定义字段。输出 `Value` 只引用实际返回属性，不用输入参数、资源名或输出名替代。
- 读取官方返回属性用 `Fn::GetAtt`；本页不推断 `Ref` 直接引用数据源资源的返回形态。
- 只读查询与创建资源的返回集合不同：`ALIYUN::RDS::ADInfo` 官方仅返回 `DBInstanceId` 与 `ADDNS`，引用前按各类型官方返回值定义核对，不要借用创建型 `ALIYUN::RDS::DBInstance` 或其他 ROS 类型的属性名。 [ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo)

下游资源需要实例信息时，把返回属性直接绑定到对应属性。例如给 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege` 或 `ALIYUN::RDS::ADInfo` 的 `DBInstanceId` 传入：

```json
{"DBInstanceId": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}
```

端口、引擎版本等连接或兼容性信息同样引用对应返回属性；能从查询结果取得的值，不要再声明重复的外部参数。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 静态复核顺序

模板校验或引用失败时，先按以下顺序核对；不要先修改无关结构：

1. 核对 `Type` 是否为完整的 `DATASOURCE::RDS::DBInstance`，并确认这是只读查询场景。
2. 对照官方输入属性核对 `DBInstanceId` 与 `RefreshOptions` 的类型、取值和更新语义。
3. 逐个参数核对调用方明确写出的参数名或 `Ref` 绑定；入口约束不是参数名。显式绑定优先，类型与官方属性一致并直接引用，仅其余输入按「资源逻辑 ID + 属性原名」命名。
4. 排除重复生成的默认参数、多余的对象包装与拆取、误用另一资源的输入，以及调用方未要求的 `Description` 等附加字段。
5. 核对每个 `Fn::GetAtt`：资源名匹配模板资源逻辑 ID，属性名匹配该类型的官方返回定义，并区分实例 ID、资源逻辑 ID 和输出名。
6. 只有在上述静态核对无误后，再检查 `RefreshOptions` 是否影响更新后的取值，或排查网络与权限。
7. 需要完整属性、枚举或返回值定义时直接打开本页引用的官方资源页；抓取或检索失败（如网络不可用）不重复重试，按已给出的官方结论完成核对，不用其他 ROS 类型的属性替代。

## 最小局部片段

局部片段（非完整模板），参数名为显式指定：

```json
{"TargetDBInstanceId":{"Type":"String"},"TargetRefreshOptions":{"Type":"String"}}
```

```json
{"DBInstanceId": {"Ref": "TargetDBInstanceId"}, "RefreshOptions": {"Ref": "TargetRefreshOptions"}}
```

```json
{"QueriedInstanceId": {"Value": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}}
```

## 排查与易错边界

- 把查询成功等同于可继续下游配置，或直接比较磁盘用量与总存储：先按「查询成功后的条件判定」做分支判定与单位换算。
- 查询结果不符或栈更新后属性未变：先确认 `DBInstanceId` 指向目标实例，再核对 `RefreshOptions`（`Never` 不刷新，需每次更新重读时用 `Always`）。
- 参数名误用、重复生成默认参数、把单值 `String` 声明为 `Json` 拆键，或误用另一资源的输入输出：按「参数声明与属性绑定」逐资源核对显式绑定、命名与官方返回值定义。
- 把 `Fn::GetAtt` 第一项写成实例 ID、输出名或参数名：按「输出引用边界与下游绑定」核对两项含义。
- 把 `DBInstanceId` 可选误解为“可以不指定目标”：引用确定实例应显式传 ID；省略时的解析结果需另行核对。
- 把 `IncrementSourceDBInstanceId` 有值直接判定为只读或灾备：官方只保证未返回时为主实例，有值时结合实例类型核对角色。
- 输出全部字段：应只选择下游确实需要的属性，避免暴露不必要的实例详情。
