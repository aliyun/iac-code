# PolarDB-X 2.0 既有数据库配置迁移与旧库保护

本页面向已存在于 PolarDB-X 2.0 实例上的数据库（`DBInstanceId`＋`DatabaseName` 已确定）、想把现状写入 ROS 模板或调整配置的场景：先核实对象归属与目标路径，再决定只读清单查询、建库、按允许更新项提交栈更新还是停手保护旧库；不承诺导入、覆盖或数据迁移结果。全新建库、只读清单的一般用法、1.0（DRDS）迁入与产品/实例形态升级不适用，回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。资源定位与可更新性依据 [`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)属性表；现状读取依据 [`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)。

## 何时采用

- 目标库已存在于既有 2.0 实例上，想把现状写入模板（仅引用、基线记录或“纳管”诉求），或想调整数据库描述、库级授权等配置。
- 需要先回答“这个库是否由本栈管理、同名声明算不算接管、每项配置能否原地改、改不了时怎么决策”，再决定模板写法与是否提交栈更新。
- 不适用：全新建库的字段、`Mode` 与授权选择见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)；清单查询的输入、刷新与输出选择见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)；1.0 既有库迁入见[1.0 既有库配置迁移决策顺序与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md)；实例形态与升级见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 官方定位与能力边界

- 官方资源定义说明 `ALIYUN::PolarDBX::Database` 用于创建数据库；摘录未给出既有库导入或接管流程。“未提供”不等于“官方确认不可行”，需按官方原文与目标环境核实，但未核实前不把同名声明当接管。
- 属性表“允许更新”列：`DatabaseName`、`DBInstanceId`、`CharacterSetName`、`Mode` 为“否”；`DatabaseDescription`、`Accounts`（含子属性 `AccountPrivilege`、`AccountName`）为“是”。改“否”项不构成本资源的原地更新路径。
- `DATASOURCE::PolarDBX::Databases` 只读查询既有库现状，不创建、不修改、不接管库、账号或实例生命周期；`RefreshOptions` 只影响该数据源在栈更新时是否刷新，不是导入、接管或迁移开关。

## 归属核实项

同名不等于归属，查询成功也不等于本栈管理。逐项核实并记录证据，任一项未明即停手，不改模板、不提交栈更新：

1. **对象标识**：`DBInstanceId`＋`DatabaseName` 共同锁定目标库；不用 `DrdsInstanceId`、`DbName`、`DrdsDatabaseName` 顶替，两代字段不互套。
2. **管理方证据**：库由本栈哪个资源逻辑 ID 与类型创建（栈模板、栈资源清单或栈事件中的创建记录），还是由控制台、其他栈或自动化流程管理；归属向管理该对象的栈或控制台核实，不以“模板写了同名资源”“清单查得到”推断。
3. **本栈声明状态**：模板中的 `ALIYUN::PolarDBX::Database` 是否就是创建该库的那个资源；另一模板或另一栈的同名声明不代表本栈管理该对象。
4. **原访问路径与权限**：应用当前连接、既有账号授权、谁有权变更或删除该库，作为切换与保护判断的输入。

现状读取走清单查询，名称/详情输出与刷新语义见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)；官方已列详情字段不含 `Mode`，模式现状不能凭该清单读取，需按官方完整定义或目标环境核实，不推断。查询结果只证明库存在且属性可读，不证明归属、数据一致或授权覆盖。

## 路径判定

| 核实结果或目标 | 采用路径 | 边界 |
| --- | --- | --- |
| 只读现状、输出或下游引用 | `DATASOURCE::PolarDBX::Databases` 清单查询 | 只读，不改对象生命周期；刷新与输出选择见清单查询专题 |
| 库尚不存在且确需新建 | `ALIYUN::PolarDBX::Database` 建库路径 | 该资源用于创建数据库，不是既有库导入工具；字段与授权见建库专题 |
| 已核实本栈管理，只改 `DatabaseDescription` 或 `Accounts` | 修改允许更新项后提交栈更新 | 仅限已核实由本栈资源管理的对象；逐项可行性见下节 |
| 不可更新项与现状有差异 | 先做替代决策，未定路径前停手 | 不把改模板属性当原地更新 |
| 归属未核实 | 停手 | 不把同名建库声明当接管，不提交会影响既有库的更新 |

## 逐项变更可行性

仅对已核实由本栈管理的对象判定；归属未核实时先完成上一步，不把“允许更新”当作对他人管理对象生效的路径：

| 变更诉求 | 属性 | 可否原地更新 | 处理 |
| --- | --- | --- | --- |
| 修改库名 | `DatabaseName` | 否 | 同名声明不等于改名或接管；走替代决策 |
| 更换所属实例 | `DBInstanceId` | 否 | 目标变为另一实例上的库，不是同一对象的原地更新；走替代决策 |
| 修改字符集 | `CharacterSetName` | 否 | 走替代决策 |
| 在 `auto`/`drds` 间切换 | `Mode` | 否 | 走替代决策；建库时模式选择见建库专题 |
| 修改数据库描述 | `DatabaseDescription` | 是 | 修改属性后随栈更新提交 |
| 增删改库级授权 | `Accounts`（`AccountName`/`AccountPrivilege`） | 是 | 每项仍只含这两个子属性；列表替换或合并语义官方摘录未说明，提交前用栈事件或目标环境核对 |

本栈已管理且仅调整允许更新项时，保留既有资源逻辑 ID、条件与下游引用；不可更新项不通过删除、重建、换类型或改逻辑 ID 绕过。不在表内的诉求先查官方属性表或目标环境 `GetResourceType`，不用“属性存在”推断可更新性；1.0 `ALIYUN::DRDS::DrdsDB`“全部不可更新”的结论不互套到本资源，反向同样不互套。

## 不可更新项的替代决策

命中“否”的诉求不靠改模板属性原地生效，按下列方向决策并记录结论：

1. **维持既有库，只动允许更新项**：差异仅在描述或库级授权时，保留库名、实例、字符集与模式，仅提交 `DatabaseDescription`、`Accounts` 更新。
2. **新建满足目标配置的库**：差异在库名、实例、字符集或模式时，旧库保持不动，按建库路径新建目标库；数据搬迁、连接切换与停机窗口不在 ROS 资源定义内，按官方数据库管理或迁移资料与目标环境另行核实（可从 [PolarDB-X 官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) 进入）。
3. **未定路径即停手**：替代路径、数据一致性与回退方案未核实前，不删除、不重建、不切换旧库，也不改不可更新属性来“对齐模板”。

ROS 资源定义不包含既有库导入、覆盖或数据迁移流程；本页与清单查询都不承诺这些结果，也不把产品层能力当库配置迁移结论。

## 旧库保护停手条件

- 归属核实任一项未明：对象标识、管理方证据、本栈声明状态、原访问路径或权限。
- 会把同名 `ALIYUN::PolarDBX::Database` 声明当接管使用，或要影响既有库生命周期但没有已核实的导入、接管或等效流程。
- 不可更新项存在差异且替代路径未定，或确需新建但目标库名与既有库同名而归属未分清。
- 授权列表或描述要改，但对象尚未核实为本栈管理。
- 停手时记录未核实点与已核对证据；保留旧库、原管理方、原访问路径与回退路径，不删除、不重建、不禁用、不切换。
- 切换稳定、下游引用完成且各方确认后，才按旧库所有者流程评估下线；口令等敏感值不入模板、输出或文档。

## 容易踩什么坑

- 把同名建库声明、改模板或清单查询当既有库接管、导入或数据迁移。
- 未核实归属就把 `DatabaseDescription`、`Accounts` 更新当成对任何既有库都生效的路径。
- 把清单查询成功当归属、数据一致、授权覆盖或运行时健康证据。
- 把 `DatabaseName`、`DBInstanceId`、`CharacterSetName`、`Mode` 的差异交给“改模板再更新栈”。
- 把 `RefreshOptions`、产品/实例层升级或新建库当数据库对象配置迁移路径。
- 用 1.0 字段或结论套 2.0：`DrdsInstanceId`、`DbName`、`Encode` 不是本资源输入，“全部不可更新”也不是本资源结论。
- 把“新建库成功”写成“旧库数据已迁移或覆盖成功”。
- 为“再确认”重复查询同一清单、追加数据源或预读全部专题；本地未覆盖或与目标环境冲突时才进[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

资料：[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database) · [`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
