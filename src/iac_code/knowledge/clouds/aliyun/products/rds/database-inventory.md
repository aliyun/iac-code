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
- 上述输入均允许更新：栈更新中改 `DBInstanceId` 是更换查询目标，改 `DBName`、`DBStatus` 是调整筛选，都不是在云上创建、改名或删除数据库；但重新取数仍受 `RefreshOptions` 控制，默认 `Never` 时不会随栈更新自动刷新。完整属性与最新约束以 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases) 为准。

## 参数声明

- 外部提供的实例 ID 用无 `Default` 的参数表达必填；`Parameters` 的 `Required` 字段仅在前端体现必填效果、不影响参数验证，不能用它表达必填，调用方未要求时不添加。 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- 参数类型按本数据源官方属性定义：`DBInstanceId`、`DBName`、`DBStatus`、`RefreshOptions` 均为单值 `String`；参数化 `RefreshOptions` 时用 `AllowedValues` 列出官方 `Always`、`Never`。参数名按调用方给定的命名约定声明，不是 RDS 产品枚举；`Properties` 的键仍固定用官方属性名，两套命名不互相顶替。

## 返回与输出绑定

- `DBNames` 是数据库名称列表（`List`），适合输出迁移清单或核对目标侧是否遗漏库名；它不含字符集、状态、描述和账号信息。
- `Databases` 是数据库详情列表（`List`），适合逐库核对 `DBName`（数据库名称）、`DBInstanceId`（数据库所属实例 ID）、`Engine`（数据库实例类型）、`DBStatus`（数据库状态）、`CharacterSetName`（字符集）、`DBDescription`（数据库描述）与 `Accounts`（拥有数据库相关权限的账号信息，官方类型为 `Map`）。`Accounts` 具体键结构在摘录中未给出，引用前按官方返回定义核对，不推断。
- 读取结果用 `{"Fn::GetAtt": ["<数据源资源逻辑ID>", "<返回属性>"]}`。第二项只能是本类型官方返回的 `DBNames` 或 `Databases`，不要把 `DBName`、`CharacterSetName` 等列表条目字段名冒充顶层返回属性；从 `Databases` 列表中选取条目与字段的函数写法按 ROS 内置函数语法与官方示例核对，不虚构。
- 按条件启用时，本数据源与消费其返回值的输出或下游资源须处于同一有效分支；跳过查询的分支不能保留指向未启用数据源的引用。

最短局部片段（非完整模板，参数名与资源逻辑 ID 仅作示例）：

```json
{"SourceDatabases": {"Type": "DATASOURCE::RDS::Databases", "Properties": {"DBInstanceId": {"Ref": "SourceInstanceId"}}}}
```

```json
{"SourceDatabaseNames": {"Value": {"Fn::GetAtt": ["SourceDatabases", "DBNames"]}},
 "SourceDatabaseDetails": {"Value": {"Fn::GetAtt": ["SourceDatabases", "Databases"]}}}
```

## 迁移落地与既有对象保护

1. **先只读盘点**：绑定源实例 `DBInstanceId`，按上文输入、筛选与返回规则读取 `DBNames`、`Databases`，记录迁移范围与逐库配置；需要复核时更新栈并确认 `RefreshOptions`。
2. **再拆分目标配置**：目标侧建库用 `ALIYUN::RDS::Database`，建账号用 `ALIYUN::RDS::Account`，普通账号逐库授权用 `ALIYUN::RDS::AccountPrivilege`，授权细节见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。这些资源改变目标实例，不能反过来当查询资源读取源库清单。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)
3. **保护既有库**：盘点确认已存在于同一实例的库，不要再用同名 `ALIYUN::RDS::Database`「导入」或「补齐资源」；库名在实例内唯一，重复走创建路径会冲突。要在新实例重建配置时，另建目标库并逐项核对引擎、字符集、账号与授权。
4. **配置清单不等于数据迁移**：数据搬迁、切换与验证按官方 RDS 迁移方案另行执行；查询成功只说明读到可复核清单，不证明迁移完成，也不证明源实例可以释放。 [云数据库 RDS](https://help.aliyun.com/zh/rds/) 迁移完成后的源实例处置见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。
5. **从模板移除本数据源**：只移除查询资源，不删除源实例、数据库或授权；不要为导入既有对象而把创建型资源指向源实例。

## 排查顺序与易错边界

1. **输入绑定问题**：先确认 `Type` 完整为 `DATASOURCE::RDS::Databases` 且在 `Resources` 下；再逐项核对 `DBInstanceId` 的调用方明确绑定、其余参数的命名与下游引用；最后检查是否误用 `ALIYUN::RDS::Database`、`ALIYUN::RDS::Account` 或 `ALIYUN::RDS::AccountPrivilege` 的输入。`Properties` 的键用本数据源官方属性名，不因场景词引入其他资源属性。
2. **类型或输出错误**：核对创建型资源与只读数据源各自的返回集合。本类型只返回 `DBNames` 与 `Databases`；实例级属性读 `DATASOURCE::RDS::DBInstance`，条目字段读法不冒充顶层 `Fn::GetAtt` 属性。
3. **清单不符或为空**：先核对 `DBInstanceId` 指向与 `DBName`、`DBStatus` 筛选，再确认是否因默认 `RefreshOptions: Never` 沿用旧清单，最后核对权限与网络；不要用创建或授权资源替代查询。
4. **漏详情**：只输出 `DBNames` 却要核对账号、字符集、状态或描述时，改绑 `Databases`；库名列表不含这些字段。
5. **混淆实例与库**：`Databases` 条目的 `DBInstanceId`、`Engine` 描述数据库所属实例与数据库实例类型，不等于实例数据源的完整实例属性；实例级判定仍读实例数据源。
