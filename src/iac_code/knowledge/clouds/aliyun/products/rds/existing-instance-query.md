# 引用既有 RDS 实例并输出属性

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::DBInstance` 用于查询 RDS 实例，并把查询结果暴露给 `Fn::GetAtt`。它适合“实例已经存在，模板只读取其配置、网络或状态”的场景；该数据源不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- **复用既有实例**：实例由其他流程或团队创建和维护，本模板只引用实例 ID、引擎版本、规格、存储、网络、状态或保护配置，用于输出或后续资源配置。
- **为同栈下游配置提供实例信息**：账号、数据库、授权或连接配置需要目标实例 ID、端口等值时，可先查询既有实例，再把返回属性绑定到下游资源，避免手写与实例不一致的值。
- **不承担实例生命周期**：需要新建、变更或释放实例时，不要用查询数据源代替对应资源或操作；本类型只读。

如果只需要评估可创建规格，请先看 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 输入与刷新决策

| 决策 | 建议 | 边界 |
|------|------|------|
| `DBInstanceId` | 要引用一个确定实例时，显式传入目标实例 ID。 | 官方定义为 `String`、可选、允许更新；省略时的实例选择行为不在本页推断，需按官方资源定义和实际查询结果核对。 |
| `RefreshOptions` | 只需要首次查询结果时用默认 `Never`；资源栈更新时必须重读实例属性时用 `Always`。 | 官方有效值仅为 `Never`（默认，更新资源栈时不刷新数据源）和 `Always`（更新资源栈时始终刷新数据源）。 |

`DBInstanceId` 与 `RefreshOptions` 均允许更新：改变 `DBInstanceId` 会改变查询目标；改变 `RefreshOptions` 只改变资源栈更新时是否刷新数据源，不冻结云上实例。完整属性与返回值以官方资源文档为准，不要把本页常用字段当作校验白名单。

## 参数声明与属性绑定

官方输入属性名是固定的 `DBInstanceId` 与 `RefreshOptions`，均为 `String`、可选且允许更新；模板参数名由调用方声明。属性名是资源输入，参数名是外部值入口，不能互相顶替。参数判定按以下顺序执行，并逐资源核对，避免误接另一资源的输入：

1. **显式绑定优先**：调用方明确写出参数名、专用参数名或 `Ref` 绑定时，只声明这一个参数，参数类型照官方属性定义，资源属性直接写 `{"Ref": "<指定参数名>"}`；不要为该属性再生成默认参数，也不要把单值输入包装成对象后拆键。
2. **默认命名仅用于其余输入**：需求只写属性名或取值约束、未写参数名时，才按「资源逻辑 ID + 属性原名」生成唯一参数，例如 `ExistingDB` 的 `DBInstanceId`、`RefreshOptions` 分别对应 `ExistingDBDBInstanceId`、`ExistingDBRefreshOptions`；“传入 `DBInstanceId` 属性”不等于指定参数名 `DBInstanceId`。
3. **类型跟随资源定义**：本数据源的 `DBInstanceId`、`RefreshOptions` 官方均为 `String`；不要按下游资源或另一个 ROS 类型的属性类型套用。未约定对象或列表结构时不要声明 `Json`，只有明确对象结构并给出键名时才用 `Json` 取键。
4. **枚举与外部输入**：参数化 `RefreshOptions` 时用 `AllowedValues` 完整列出官方 `Always`、`Never`；外部必须提供的值用无 `Default` 的参数表达。
5. **可直接决策的值写字面量**：`RefreshOptions` 已有明确运维决策时可直接写 `Never` 或 `Always`；只有调用方需要在部署时选择该策略时才参数化。

参数语法见 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)，属性、枚举与返回值依据见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

给 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege` 或 `ALIYUN::RDS::ADInfo` 绑定实例信息时，逐个按各自官方定义核对输入与返回集合；下游需要实例 ID 时引用本数据源返回的 `DBInstanceId`，不要把 `Engine`、`Port` 等输出当作实例 ID。

## 选择输出字段

常用输出按下游需要选择，不要全量写入模板输出。以下为常见示例，不是完整枚举：

| 输出 | 用途与注意 |
|------|------------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源；它是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性；取值以实例和官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage`、`DBInstanceStorageType` | 核对规格、容量（GB）与存储类型。 |
| `Port`、`ConnectionString`、`InstanceNetworkType`、`VpcId`、`VSwitchId` | 核对连接端口、连接串、网络类型、VPC 与交换机；实际可连通性结合网络配置判断。 |
| `DBInstanceStatus`、`PayType`、`DeletionProtection` | 判断操作条件、计费与释放保护；状态和计费细节不在本页推断。 |
| `DBInstanceType`、`IncrementSourceDBInstanceId` | 辅助判断角色；官方说明未返回 `IncrementSourceDBInstanceId` 表示主实例，有值时还需结合实例类型核对。 |

完整输出列表见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

## 输出引用边界与下游绑定

- 读取查询结果只能用 `{"Fn::GetAtt": ["<资源逻辑ID>", "<返回属性>"]}`：第一项是 `Resources` 下的资源逻辑 ID（如 `ExistingDB`），不是 RDS 实例 ID；第二项必须是官方为 `DATASOURCE::RDS::DBInstance` 定义的返回属性（如 `DBInstanceId`、`Engine`、`Port`）。
- `DBInstanceId` 返回的是云上 RDS 实例 ID；资源逻辑 ID 只是模板内引用键，输出名是调用方自定义的交付字段，不会自动成为数据源属性。输出 `Value` 应引用实际返回属性，不要用输入参数、资源名或输出名替代返回值。
- 本页不推断 `Ref` 直接引用数据源资源时的返回形态；需要读取官方返回属性时使用 `Fn::GetAtt`。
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
3. 逐个参数核对调用方明确写出的参数名、专用参数名或 `Ref` 绑定；入口约束不是参数名。显式绑定优先，参数类型与官方属性一致并直接引用，仅未显式绑定的其余输入按「资源逻辑 ID + 属性原名」命名。
4. 排除为已显式绑定属性重复生成的默认参数、多余的对象包装与拆取，也排除误用另一资源的输入。
5. 核对每个 `Fn::GetAtt`：资源名匹配模板资源逻辑 ID，属性名匹配该类型的官方返回定义，并区分实例 ID、资源逻辑 ID 和输出名。
6. 只有在上述静态核对无误后，再检查 `RefreshOptions` 是否影响更新后的取值，或排查网络与权限。

## 最小局部片段

以下局部片段不是完整模板；`TargetDBInstanceId` 与 `TargetRefreshOptions` 是显式参数名，已绑定属性不再生成默认参数。未指定参数名时，`ExistingDB` 的 `RefreshOptions` 对应 `ExistingDBRefreshOptions`，不是 `RefreshOptions`：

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

- 查询结果不符合预期时，先确认 `DBInstanceId` 是否指向目标实例，再检查刷新策略。
- 栈更新后属性未变化时，检查 `RefreshOptions` 是否为 `Never`；需要每次更新都重新查询时改为 `Always`。
- 把数据源属性名或入口约束当作模板参数名、为已显式绑定属性重复生成默认参数，或把单值 `String` 属性声明为 `Json` 后拆键：先核对调用方是否明确给出参数名或绑定关系；单值属性直接 `Ref` 到专用参数，未指定时才按「资源逻辑 ID + 属性名」命名。
- 误用另一资源的输入或输出：逐个资源核对属性绑定，并按 `DATASOURCE::RDS::DBInstance` 的返回值定义核对输出，不要借用创建资源或其他 ROS 类型的属性名。
- 把 `Fn::GetAtt` 第一项写成实例 ID、输出名或参数名：第一项应是模板内资源逻辑 ID，第二项应是官方返回属性；实例 ID 取 `DBInstanceId` 返回值，不要把资源逻辑 ID 当实例 ID 传给下游。
- 把数据源当作实例资源使用：该类型不会创建、修改或释放 RDS 实例。
- 把 `DBInstanceId` 可选误解为“可以不指定目标”：要引用确定实例时应显式传 ID；省略时的解析结果需另行核对。
- 把 `RefreshOptions: Never` 误解为冻结实例：它只描述资源栈更新时是否刷新数据源，不阻止实例在云上变化。
- 把 `IncrementSourceDBInstanceId` 有值直接判定为只读或灾备：官方说明只保证未返回时为主实例；有值时应结合其他实例信息判断角色。
- 输出全部字段：应只选择下游确实需要的属性，避免暴露不必要的实例详情。
