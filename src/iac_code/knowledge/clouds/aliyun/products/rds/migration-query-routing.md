# 配置迁移前的查询分流与查阅顺序

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

适用场景：把既有 RDS 实例的配置迁入新模板或新环境前，既要确定“迁哪些数据库”，也可能要迁移 AD 域配置或核对源实例保护并在迁移后处置它。本页只处理查询选择与查阅顺序；数据搬迁、业务切换、释放或退订按官方流程和对应专题执行。主入口已给出分流判断与关键输入；最短声明与输出片段见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)；本页展开前置条件、字段分工、查阅顺序与误用边界，供需要核对、排障或模板复核时读取。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases) · [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 前置条件

- **源实例明确**：取得调用方明确绑定的实例 ID（参数、既有引用或实例查询返回值）；实例 ID 未定时先向调用方核对，不用库名、资源逻辑 ID 或输出名顶替。
- **任务边界先行**：先确认本次是否包含源实例处置、释放保护、计费、灾备或状态锁定核对。该判定决定查询选择，应在查询前完成，不是查完再补。
- **迁移性质明确**：本页处理配置迁移的查询分流；查询成功不证明数据迁移、切换或处置完成，也不据此推断云端结果。 [云数据库 RDS](https://help.aliyun.com/zh/rds/)

## 按决策先后排列的查阅路径

1. **先判定任务是否包含源实例处置或保护核对**。包含其中任一项即进入实例级查询：使用 `DATASOURCE::RDS::DBInstance`，显式绑定源实例 `DBInstanceId`，读取 `DeletionProtection`（释放保护）、`PayType`（计费）、`GuardDBInstanceId`（灾备挂载），并按 `DBInstanceStatus`、`LockMode` 判定状态与锁定。处置顺序见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)；状态锁定判定与返回绑定见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。这些实例级结论不能用 `DATASOURCE::RDS::Databases` 的库级清单推断或替代。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)
2. **仅确定库级迁移范围时，用 `DATASOURCE::RDS::Databases`**。必填 `DBInstanceId` 绑定源实例；按需用 `DBName`、`DBStatus` 筛选；输出按需要绑定 `DBNames`（库名列表）或 `Databases`（逐库返回库名、状态、字符集、描述与账号权限信息）。`Accounts` 只作源库权限线索的只读核对，不能当作授权变更，也不能证明目标侧权限已落地。输入、筛选、返回细节与既有库保护见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)
3. **两类都需要时分工读取**：分别声明实例级与库级两个只读数据源，绑定同一个明确源实例 ID；先完成实例级保护与状态判定，再用库级清单确定迁移范围。不要在同一问题上反复切换查询类型，也不要为同一目标重复声明同类数据源。
4. **最后决定刷新**：资源栈更新后需要重新取数时，把对应数据源的 `RefreshOptions` 设为 `Always`；默认 `Never` 表示栈更新不刷新。实例级与库级刷新需求分别判断；改查询目标或筛选条件后需要重查的，同样显式 `Always`。刷新只重取数据，不冻结或变更云上对象。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases) · [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)
5. **再排配置落地与处置动作**：先按库级清单确定迁移范围，再在目标实例落地配置，建库落地的同名碰撞处置与既有库保护见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)，授权落地的源/目标分离与既有授权保护见 [迁移授权配置并保护既有授权](knowledge://clouds/aliyun/products/rds/privilege-migration.md)，AD 域配置的目标现状、归属与既有配置保护见 [迁移 AD 域配置并保护既有域配置](knowledge://clouds/aliyun/products/rds/ad-domain-migration.md)；处置源实例前按实例级专题完成灾备、释放保护与计费核对。查询成功只说明读到可复核信息，不证明迁移完成或源实例可释放。

同一数据源资源可在多个输出用 `Fn::GetAtt` 读取不同返回属性：实例级同时要迁移配置与处置字段时读同一个 `DATASOURCE::RDS::DBInstance`；库级同时要清单与详情时读同一个 `DATASOURCE::RDS::Databases`；不要为保护、计费、状态分别声明多个同类数据源。 [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)

## 查询分工

| 问题 | 直接采用的 ROS 类型 | 需要读取的返回字段 | 不能用另一类替代的原因 |
|------|----------------|------------------|------------------------|
| 源实例释放保护、计费、灾备关联、状态或锁定 | `DATASOURCE::RDS::DBInstance` | `DeletionProtection`、`PayType`、`GuardDBInstanceId`、`DBInstanceStatus`、`LockMode` | 实例级查询不返回实例下的数据库清单；库级条目字段也不能推断实例级保护。 |
| 源实例下有哪些数据库、每库状态、字符集、描述或账号权限 | `DATASOURCE::RDS::Databases` | `DBNames`、`Databases` 及其条目字段 | 库级清单不管理实例生命周期，也不返回实例级释放保护、计费或灾备字段。 |
| 目标侧建库、建账号或授权 | `ALIYUN::RDS::Database`、`ALIYUN::RDS::Account`、`ALIYUN::RDS::AccountPrivilege` | 按各创建型资源官方返回值 | 查询数据源只读，不能代替目标侧资源创建或授权。 |

上述字段是本页决策涉及的常见示例，不是完整枚举；完整属性、取值与返回集合以对应官方资源定义为准。 [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database) · [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [AccountPrivilege](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-accountprivilege)

## 分流复核清单

按序核对，避免混用或重复查询：

- 已先判定任务边界：是否包含源实例处置、释放保护、计费、灾备或状态锁定核对。
- 实例级事项只声明一个 `DATASOURCE::RDS::DBInstance`，并读取其官方返回属性，不为保护、计费、状态分别建查询。
- 库级范围只声明一个 `DATASOURCE::RDS::Databases`，`Accounts` 仅作只读核对。
- 两类同用时绑定同一源实例 ID，先实例级核对、后库级清单。
- `RefreshOptions` 按各自是否需随栈更新重读分别设置，默认 `Never` 不自动刷新。
- 未用创建型资源「导入」既有库，也未用库级条目字段推断实例级结论。

## 避免重复查询与误用

- 实例级与库级问题各用对应查询；需要最新值时按 `RefreshOptions` 更新栈后重读，不要另建同类数据源反复查询。
- 不要把 `Databases` 条目里的 `DBInstanceId` 或 `Engine` 当作实例级查询的完整实例属性；实例级判定仍读 `DATASOURCE::RDS::DBInstance`。
- 不要用 `ALIYUN::RDS::Database` “导入”既有库；它是在实例上创建数据库。迁移到新实例时另建目标库并核对引擎、字符集、账号与授权，同名补建会冲突，同名库分流见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)。
- 任务不含处置与保护核对时，不要为了“完整核对”额外跳转实例级专题；包含这些事项时也不要先做库级盘点再回头补实例级核对。
- 把 `Accounts` 只读信息当作已完成授权、用库级清单推断实例级保护、或沿用 `RefreshOptions: Never` 的旧结果做处置决策，都是错误路径。
