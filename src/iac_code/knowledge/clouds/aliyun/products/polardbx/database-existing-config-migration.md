# PolarDB-X 2.0 既有数据库配置迁移与旧库保护

入口命中本页后先读「按决策先后短路」；任一步停手即返回结论，不转读清单、核对或其他专题。

本页只进入调用方明确既有 PolarDB-X 2.0 数据库的场景，且 `DBInstanceId`＋`DatabaseName` 已确定。诉求是由本栈新建库或创建时配置时，先回[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。本页按决策先后决定读清单、更新栈还是停手保护旧库，不承诺导入、覆盖或数据迁移结果；无新增缺口时不为复证发起官方资料检索或 `GetResourceType`。清单一般用法见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)，1.0 迁入见[1.0 既有库迁入](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)，形态升级见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)，回[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。可更新性与资源定位依据[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)，现状读取依据[`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)。

## 按决策先后短路

前一步未通过不进入后一步。命中停手条件即记录证据和未明点，不为凑流程补查询、遍读其他专题或重复读取同一清单：

1. **先判拟改项是否属不可原地更新项**。官方属性表标“允许更新＝否”的 `DatabaseName`、`DBInstanceId`、`CharacterSetName`、`Mode` 中任一项要改，或模板与现状有差异而想用模板“对齐”，立即停手：不提交栈更新，不删除、重建或更换逻辑 ID，也不为证明归属查询数据库清单。旧库、原管理方与原访问路径保持原样；替代路径未定同样停手。
2. **仅对可更新项核本栈归属**。诉求只剩 `DatabaseDescription` 或 `Accounts` 时，才按“归属核实项”以栈模板、栈资源清单或栈事件核对创建记录；任一项未明即停手，不改模板、不提交栈更新，清单命中不算归属证据。
3. **已核实才按允许更新项更新**。确认本栈资源管理该库后，仅修改 `DatabaseDescription`、`Accounts` 并提交栈更新；保留既有资源逻辑 ID、条件与下游引用。授权列表替换或合并语义官方摘录未说明，提交前用栈事件或目标环境核对。
4. **只读清单仅按需读现状**。需要改前确认描述、账户等现状，或为输出/下游引用读清单时才用 `DATASOURCE::PolarDBX::Databases`。查询成功只证明库存在且属性可读，不证明归属、数据一致、授权覆盖或运行时健康，也不是提交更新前的必经步骤。

作答按上列顺序给出各步停手条件与对应专题入口；不为凑完整性补字段枚举、模板示例或转读其他专题。

## 官方边界与属性判定

- `ALIYUN::PolarDBX::Database` 用于创建数据库。官方资源定义未给出既有库导入或接管流程；“未提供”不等于官方确认不可行，但未核实前不把同名声明当接管。
- 属性表“允许更新”列：`DatabaseName`、`DBInstanceId`、`CharacterSetName`、`Mode` 为“否”；`DatabaseDescription`、`Accounts` 及其 `AccountName`、`AccountPrivilege` 两个子属性为“是”。改“否”项不构成本资源的原地更新路径。
- `DATASOURCE::PolarDBX::Databases` 只读查询既有库现状，不创建、不修改、不接管库、账号或实例生命周期；`RefreshOptions` 只影响该数据源在栈更新时是否刷新，不是导入、接管或迁移开关。本地已核验的详情字段未列 `Mode`，模式现状不能凭该清单读取，需按官方完整定义或目标环境核实，不推断。

## 归属核实项

仅决策顺序第 2 步进入。同名不等于归属，查询成功也不等于本栈管理；逐项核实并记录证据，任一项未明即停手：

1. **对象标识**：`DBInstanceId`＋`DatabaseName` 共同锁定目标库；不用 `DrdsInstanceId`、`DbName`、`DrdsDatabaseName` 顶替，两代字段不互套。
2. **管理方证据**：库由本栈哪个资源逻辑 ID 与类型创建，还是由控制台、其他栈或自动化流程管理；归属向管理该对象的栈或控制台核实，不以“模板写了同名资源”“清单查得到”推断。
3. **本栈声明状态**：模板中的 `ALIYUN::PolarDBX::Database` 是否就是创建该库的资源；另一模板或另一栈的同名声明不代表本栈管理。
4. **原访问路径与权限**：应用当前连接、既有账号授权、谁有权变更或删除该库，作为切换与保护判断的输入。

## 处理与保护边界

- 差异仅在描述或库级授权时：保留库名、实例、字符集与模式，只动允许更新项，且仅在归属核实通过后提交。
- 差异在库名、实例、字符集或模式时：旧库保持不动；更换实例或库名后目标已是另一对象，确需目标配置时按建库路径新建目标库。数据搬迁、连接切换与停机窗口不在 ROS 资源定义内，按官方数据库管理或迁移资料与目标环境另行核实。
- 本栈已管理且仅调整允许更新项时，保留既有资源逻辑 ID、条件与下游引用；不可更新项不通过删除、重建、换类型或改逻辑 ID 绕过。
- 库尚不存在且确需新建时，走 `ALIYUN::PolarDBX::Database` 建库路径；该资源不是既有库导入工具，字段与授权见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- 停手条件：命中不可更新项；归属任一项未明；要把同名建库声明当接管，或确需新建但目标库名与既有库同名而归属未分清；授权或描述要改但对象未核实为本栈管理；替代路径、数据一致性或回退方案未定。停手时保留旧库、原管理方、原访问路径与回退路径，不删除、不重建、不禁用、不切换；切换稳定且各方确认后，才按旧库所有者流程评估下线。
- 不在已核验清单内的诉求先查官方属性表或目标环境 `GetResourceType`，不用“属性存在”推断可更新性；1.0 `ALIYUN::DRDS::DrdsDB`“全部不可更新”的结论不互套到本资源，反向同样不互套。口令等敏感值不入模板、输出或文档。

## 容易踩什么坑

- 把同名建库声明、改模板或清单查询当既有库接管、导入或数据迁移。
- 未核实归属就把 `DatabaseDescription`、`Accounts` 更新当成对任何既有库都生效。
- 把清单查询成功当归属、数据一致、授权覆盖或运行时健康证据。
- 命中不可更新项后仍先查清单、核归属或为“再确认”重复查询同一清单、追加数据源或预读全部专题。
- 把 `RefreshOptions`、产品/实例层升级或新建库当数据库对象配置迁移路径。
- 用 1.0 字段或结论套 2.0：`DrdsInstanceId`、`DbName`、`Encode` 不是本资源输入，“全部不可更新”也不是本资源结论。
- 把“新建库成功”写成“旧库数据已迁移或覆盖成功”。
- 本地未覆盖或与目标环境冲突时才进[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

资料：[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database) · [`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。返回[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
