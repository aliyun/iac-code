# PolarDB-X 数据库清单只读查询决策

在已有 PolarDB-X 2.0 实例上，使用 `DATASOURCE::PolarDBX::Databases` 查询库名与详情。字段见[`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)。

## 资源选择

- 查询只读，库、账号和实例仍由原管理方维护。
- **已有 2.0 数据库要迁配置或保护旧库**：先按[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)的决策顺序判停；本页只覆盖其中按需读现状的清单分支，查询结果不证明归属或接管，不为证明归属反复查询。
- **本栈创建或创建时配置 2.0 数据库**：改用 `ALIYUN::PolarDBX::Database`，其模式、字符集、库级授权与返回属性见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。不要因需要库名或账户信息把只读盘点写成创建资源。
- **1.0 建库或查库**：分别走 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB`，对象层决策见[数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)，字段边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。两代实例标识、库名与返回字段不互套。
- **账号创建或授权**：不是本数据源职责；创建实例级账号或声明库权限走 `ALIYUN::DRDS::Account`，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。返回详情中的 `Accounts` 只是查询到的账户列表，不是授权动作或权限结论。
- **实例不存在时停手**：本资源不创建实例、网络或存储；先由实例侧资源或既有实例提供可用 `DBInstanceId`，再进入本页。

## 依赖与输入条件

- `DBInstanceId` 为 String、必填，指向已存在的 PolarDB-X 2.0 实例。实例 ID 未知、不可核实或目标实例不存在时先停手核实，不用数据源创建或探测实例；不用 `DrdsInstanceId`、库名或账号字段顶替实例标识。
- `PolarDBXDatabaseName` 为 String、可选，是数据库名称输入：业务已锁定单个库名且调用方要求传入该库名时填写；读取整实例数据库清单且未点名库名时省略。它不创建、不改名数据库；官方摘录未说明空值、通配符、精确/模糊匹配、空结果或分页行为，未核实前不推断返回范围。
- `RefreshOptions` 为 String、可选，官方定义的完整取值只有 `Never`（默认值）与 `Always`；需覆盖官方完整枚举时用这两项，完整定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)为准。官方属性表把三个输入都标为“允许更新”；这只表示可随栈更新修改输入，不表示省略后仍会重查。
- 字段名与 1.0 数据源或 2.0 建库资源不同，不互相顶替；本地未覆盖或与目标环境冲突时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)与实时 `GetResourceType`。
- **模板参数与资源属性分层**：资源属性必填/可选按官方属性表判定；把本数据源输入交给调用方时，调用方要求“无默认值的必填参数”用不写 `Default` 表达，ROS 在未传值时报错。`Required` 只影响控制台前端展示、不影响参数验证，除非调用方明确点名该键或需要控制台展示元数据，否则不写（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 栈更新时的刷新取值

默认 `Never` 表示栈更新时从不刷新该数据源资源；需要最新数据库列表且本次会执行栈更新时才取 `Always`。两次更新之间控制台或其他栈新增、删除或修改数据库，不会自动反映到本栈输出；只改库侧而不更新本栈，不满足刷新触发条件。

- 下游只用库名等稳定标识，或接受首次查询的清单快照：省略 `RefreshOptions` 或取 `Never`，不为“保险”补显式默认值。
- 数据库可能在控制台或其他栈被增删改，且本次栈更新后下游需要最新清单：显式取 `Always`。默认 `Never` 下栈更新不重查，下游可能引用过期清单；栈更新成功本身不证明已重新查询。
- `Always` 只在栈更新时刷新该数据源查询，不是定时刷新、实时同步、库侧写入或下游变更开关，也不保证下游资源必然更新。
- 取值由外部输入传入时保持参数化，本页只判定该传哪个值；参数化不改变 `Never`/`Always` 的语义，也不承诺特定云端结果。
- 刷新策略的一般判定与更新前后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。该页以 `DATASOURCE::DRDS::DrdsDB` 为主对象；本资源官方定义同样给出这两种栈更新语义，且另有名称/详情两个返回列表。

## 名称与详情输出选择

下游经 `Fn::GetAtt` 读取官方返回属性，不 `Ref` 资源自身、不回显输入参数，也不把建库资源返回属性接到本数据源上：

- **名称列表**：`PolarDBXDatabaseNames`（List，PolarDB-X 数据库名称列表）。只要库名时选它，不为了“更完整”改用详情列表；不写成 `DrdsDatabaseName`、`DatabaseName` 或资源逻辑 ID。
- **详情列表**：`PolarDBXDatabases`（List，PolarDB-X 数据库详情列表）。需要每库详情时选它；官方已列字段为 `DatabaseDescription`（数据库描述信息）、`PolarDBXDatabaseName`（数据库名称）、`CharacterSetName`（字符集）、`Accounts`（账户列表）、`DBInstanceId`（数据库实例 ID）。详情输出只用这些官方已列字段，类型与更完整语义以[官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)为准。
- 名称与详情按需求选择：只要库名时不用详情列表顶替；需要字符集、账户等详情时也不能从名称列表推断。两个列表之外的自造短名、资源逻辑 ID 或类型名不是返回属性，不能作为 `Fn::GetAtt` 的属性名。
- `Accounts` 只是查询到的账户列表；官方未把它定义为权限校验或健康检查结果，不能据此断言账号权限、密码、账号可用性、实例运行健康或数据库可连接性。这些环境事实由控制台、栈事件或相应管理资源核对。
- 两个返回值都是 List。下游需要单个库名或单项详情时，先确认调用方如何选择列表元素；官方摘录未给出筛选、排序或索引语义，不凭属性名推断。
- 不套用 1.0 数据源返回（如 `DrdsDatabaseName`、`StorageType`、`SplitMode`），也不把 `ALIYUN::PolarDBX::Database` 的创建资源返回属性接到本数据源上。
