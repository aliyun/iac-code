# 只读盘点既有实例的数据库清单

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`DATASOURCE::RDS::Databases` 与普通资源一样声明在 `Resources` 下，只读查询一个 RDS 实例下的数据库信息，并把库名列表与数据库详情暴露给 `Fn::GetAtt`；它不创建、修改或释放数据库、账号和授权，不执行数据迁移，也不接管既有对象生命周期。本页输入、返回集合与刷新取值已按官方定义核对，生成模板与输出所需信息本页已足；完整枚举、最新变更或本页未列字段再查官方页。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)

## 何时采用

- **迁移前盘点**：把既有实例的数据库配置迁入新模板或新环境前，先读库名、状态、字符集、描述和账号信息，确定迁移范围与需要在目标侧落地的配置。
- **源库变更后复核**：源实例新增、删除数据库或调整账号权限后，要用最新清单复核迁移范围时，设 `RefreshOptions: Always` 并更新资源栈重查；不要沿用默认不刷新的旧清单做决定。
- **实例级与数据库级分工**：实例级属性与迁移前按任务边界分流的查阅顺序见 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md) 与 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；本类型只回答该实例下有哪些数据库及每库的数据库级信息。
- **不采用本类型的分支**：只建库、建账号或授权时直接使用对应创建型资源；只查实例属性时用实例数据源；数据搬迁、切换和源实例处置另按官方迁移与处置流程决策，见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 输入与刷新决策

- `DBInstanceId` 是必填 `String`，指向待盘点的 RDS 实例。绑定调用方明确给出的实例 ID 参数，或引用 `DATASOURCE::RDS::DBInstance` 返回的 `DBInstanceId`；同栈创建实例时可按 `ALIYUN::RDS::DBInstance` 官方返回值绑定。不要把数据源资源逻辑 ID、输出名或库名当实例 ID，也不要因实例数据源的 `DBInstanceId` 可选而省略本类型输入。只读查询与创建型 `ALIYUN::RDS::Database` 的输入集合不同：本类型没有 `CharacterSetName` 等建库属性，不要为「补齐必填」加入创建型或其他资源输入；建库也不要借用本类型的筛选属性。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)
- `DBName`、`DBStatus` 是可选 `String`，分别按库名与状态筛选清单；`DBName` 匹配语义按官方定义核对。`DBStatus` 官方取值为 `Creating`、`Running`、`Deleting`；迁移决策逐项核对状态，创建中或删除中的库需复查，不能把瞬时状态当作最终可迁移配置。全量盘点不要误设筛选导致只盘点部分库；筛掉非 `Running` 库前先确认其确实无需迁移或需复查。筛选未命中不能直接断言实例下没有数据库，先核对实例指向、库名拼写与状态条件。
- `RefreshOptions` 是可选 `String`，官方有效值仅 `Never`（默认，资源栈更新时不刷新数据源）与 `Always`（资源栈更新时始终刷新）。只用首次清单时可保持默认；源库可能变更且更新栈后必须复核时显式设 `Always`。栈更新中改 `DBInstanceId`、`DBName` 或 `DBStatus` 也属于需要重查的输入变化，默认 `Never` 不会因这些输入变化自动刷新。刷新策略不冻结或变更云上数据库。
- 官方定义中，上述输入均允许更新：改 `DBInstanceId` 是更换查询目标，改 `DBName`、`DBStatus` 是调整筛选，不在云上创建、改名或删除数据库；重取仍受 `RefreshOptions` 控制。完整属性与最新约束以 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases) 为准。

## 参数声明

- 外部提供的实例 ID 用无 `Default` 的参数表达必填；`Parameters` 的 `Required` 字段仅在前端体现必填效果、不影响参数验证，不能用它表达必填，调用方未要求时不添加。 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- 参数类型按本数据源官方属性定义：`DBInstanceId`、`DBName`、`DBStatus`、`RefreshOptions` 均为单值 `String`；参数化 `RefreshOptions` 时用 `AllowedValues` 列出官方 `Always`、`Never`。参数名按调用方给定的命名约定声明，不是 RDS 产品枚举；`Properties` 的键仍固定用官方属性名，两套命名不互相顶替。

## 返回与输出绑定

- `DBNames` 是数据库名称列表（`List`），适合输出迁移清单或核对目标侧是否遗漏库名；它不含字符集、状态、描述和账号信息。
- `Databases` 是数据库详情列表（`List`），适合逐库核对 `DBName`（数据库名称）、`DBInstanceId`（数据库所属实例 ID）、`Engine`（数据库实例类型）、`DBStatus`（数据库状态）、`CharacterSetName`（字符集）、`DBDescription`（数据库描述）与 `Accounts`（拥有数据库相关权限的账号信息，官方类型为 `Map`）。`Accounts` 具体键结构在摘录中未给出，引用前按官方返回定义核对，不推断。
- 读取结果用 `{"Fn::GetAtt": ["<数据源资源逻辑ID>", "<返回属性>"]}`。第二项只能是本类型官方返回的 `DBNames` 或 `Databases`，不要把 `DBName`、`CharacterSetName` 等列表条目字段名冒充顶层返回属性；从 `Databases` 列表中选取条目与字段的函数写法按 ROS 内置函数语法与官方示例核对，不虚构。
- 按条件启用时，资源与消费其返回值的输出、下游的同分支绑定，以及查询被跳过、筛选未命中、旧结果未刷新的区分，见下文「条件开关下的清单排查顺序」。

最短局部片段（非完整模板，参数名与资源逻辑 ID 仅作示例）：

```json
{"SourceDatabases": {"Type": "DATASOURCE::RDS::Databases", "Properties": {"DBInstanceId": {"Ref": "SourceInstanceId"}}}}
```

```json
{"SourceDatabaseNames": {"Value": {"Fn::GetAtt": ["SourceDatabases", "DBNames"]}},
 "SourceDatabaseDetails": {"Value": {"Fn::GetAtt": ["SourceDatabases", "Databases"]}}}
```

## 条件开关下的清单排查顺序

适用：模板用条件开关决定是否盘点既有实例，并把 `DBNames` 或 `Databases` 供迁移或建库参考。先按序定位，再决定修条件、筛选、刷新还是输出绑定。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases) · [数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)

1. **条件是否启用**：查询由条件开关控制时在资源上写 `Condition`（条件在 `Conditions` 定义），核对开关取值、表达式与资源实际引用的条件名；同一开关控制查询和输出时优先复用同一条件名，另设条件先核对两者真值是否同支。条件为否时数据源不创建，读取其返回值的表达式会失败。
2. **实例标识是否正确**：`DBInstanceId` 必须绑定调用方明确给出的实例 ID 或实例查询返回值；误把开关、库名、资源逻辑 ID 或输出名当实例 ID，会让查询目标错误或校验失败。
3. **筛选是否过窄**：核对 `DBName` 拼写与 `DBStatus` 取值是否把要盘点的库筛掉，官方状态取值见「输入与刷新决策」；区分筛选未命中与实例无库时，先移除筛选并设 `RefreshOptions: Always` 重查，全量清单有条目即筛选过窄。
4. **刷新是否满足复核**：源库变更或栈更新中改 `DBInstanceId`、`DBName`、`DBStatus` 后清单仍不变，先检查默认 `RefreshOptions: Never`；须复核时显式设 `Always` 并更新资源栈重查，不用改筛选替代刷新。
5. **输出是否同分支且逐项正确**：消费本数据源的输出或下游资源须与数据源同处有效分支，跳过查询的分支不能保留指向未启用数据源的引用；逐项核对每个 `Fn::GetAtt` 的资源逻辑 ID、返回属性与条件，不要用静态旧值或其他资源返回顶替本数据源返回。

| 症状 | 典型表现 | 处置 | 不要误判 |
|------|----------|------|----------|
| 查询被跳过 | 条件为否，数据源未创建；下游仍引用则失败 | 修条件，或把该分支引用一并移除、改到同分支 | 引用失败不等于实例下没有数据库 |
| 筛选未命中 | 条件为真、查询已执行，清单缺少预期条目 | 核对实例指向、库名拼写与状态筛选后再调整 | 未命中不能断言实例无库，也不用创建或授权资源替代查询 |
| 旧结果未刷新 | 源库已变更，清单仍为旧值 | 设 `RefreshOptions: Always` 并更新栈重查 | 改条件或筛选不能替代刷新 |

三类处置不要互相替代；不推断空列表的云端含义。

## 迁移落地与既有对象保护

1. **先只读盘点**：绑定源实例 `DBInstanceId`，按上文输入、筛选与返回规则读取 `DBNames`、`Databases`，记录迁移范围与逐库配置；需要复核时更新栈并确认 `RefreshOptions`。
2. **再拆分目标配置**：目标侧建库用 `ALIYUN::RDS::Database`，建账号用 `ALIYUN::RDS::Account`，普通账号逐库授权用 `ALIYUN::RDS::AccountPrivilege`，授权细节见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。这些资源改变目标实例，不能反过来当查询资源读取源库清单。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
3. **保护既有库**：盘点确认已存在于同一实例的库，不要再用同名 `ALIYUN::RDS::Database`「导入」或「补齐资源」；库名在实例内唯一，重复走创建路径会冲突。跨实例重建配置的分流与核对见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)。
4. **配置清单不等于数据迁移**：数据搬迁、切换与验证按官方 RDS 迁移方案另行执行；查询成功只说明读到可复核清单，不证明迁移完成，也不证明源实例可以释放。 [云数据库 RDS](https://help.aliyun.com/zh/rds/) 迁移完成后的源实例处置见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。
5. **从模板移除本数据源**：只移除查询资源，不删除源实例、数据库或授权；不要为导入既有对象而把创建型资源指向源实例。

## 排查顺序与易错边界

1. **输入绑定问题**：先确认 `Type` 完整为 `DATASOURCE::RDS::Databases` 且在 `Resources` 下；再逐项核对 `DBInstanceId` 的调用方明确绑定、其余参数的命名与下游引用；最后检查是否误用 `ALIYUN::RDS::Database`、`ALIYUN::RDS::Account` 或 `ALIYUN::RDS::AccountPrivilege` 的输入。
2. **类型或输出错误**：核对创建型资源与只读数据源各自的返回集合。本类型只返回 `DBNames` 与 `Databases`；实例级属性读 `DATASOURCE::RDS::DBInstance`，条目字段读法不冒充顶层 `Fn::GetAtt` 属性。
3. **清单不符或为空**：按「条件开关下的清单排查顺序」先区分查询被跳过、筛选未命中与旧结果未刷新，再核对权限与网络；不要用创建或授权资源替代查询。
4. **漏详情**：只输出 `DBNames` 却要核对账号、字符集、状态或描述时，改绑 `Databases`；库名列表不含这些字段。
5. **混淆实例与库**：`Databases` 条目的 `DBInstanceId`、`Engine` 描述数据库所属实例与数据库实例类型，不等于实例数据源的完整实例属性；实例级判定仍读实例数据源。
