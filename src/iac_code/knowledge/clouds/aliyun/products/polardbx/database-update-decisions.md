# PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查

本页面向已在既有 PolarDB-X 1.0（DRDS）实例上用 `ALIYUN::DRDS::DrdsDB` 建库、之后想靠修改模板并更新栈来调整数据库配置的用户，先判定各变更诉求能否通过原地更新该资源属性完成，再决定是否提交栈更新。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。可更新性结论依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)属性表的“允许更新”列；字段含义、枚举与数量上限见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，新建、复用、创建后查询与参数绑定见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)，水平/垂直新库选型见 [PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。

## 何时采用

- 已确定用 `ALIYUN::DRDS::DrdsDB` 在既有实例上建库，模板已交付或将交付。
- 出现调整既有库配置的诉求，例如改拆分方式、增减挂载 RDS 实例、更换存储类型、修改库名、编码、账号或密码，并想知道能否靠改模板属性后更新栈生效。
- 本页不处理只新建库或只读查询且无变更诉求的场景；创建时条件字段与依赖见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 不适用于产品/实例层变更（升级、规格、高可用形态等），那是实例层操作，见 [PolarDB-X 产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)；也不适用于 `DATASOURCE::DRDS::DrdsDB` 的只读查询刷新策略。

## 官方判定

官方资源属性表的“允许更新”列对全部 10 个属性均标注为“否”：`DbInstType`、`Type`、`DrdsInstanceId`、`RdsInstance`、`DbInstanceIsCreating`、`InstDbName`、`DbName`、`Encode`、`AccountName`、`Password`；`InstDbName` 的子属性 `ShardDbName`、`DbInstanceId` 同为“否”。修改模板中这些属性再提交栈更新，不构成本资源的原地属性更新路径。其中 `DbInstanceIsCreating` 是建库时的设计输入，建库时如何按底层 RDS 创建状态取 `true`/`false` 见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)。

本页只判定建库资源，其中“账号或密码不可原地更新”指 `DrdsDB` 自身的 `AccountName`/`Password` 字段。实例级账号由 `ALIYUN::DRDS::Account` 管理，是另一套属性：官方把其 `Password`、`Description` 标为允许更新，账号名、实例与授权库列表不可原地更新。不要把本页结论套到账号资源，逐项判定与权限子项/列表标注不一致的边界见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。本页“均否”结论也不适用于 `ALIYUN::PolarDBX::Database`（2.0）：该资源存在允许更新的属性；2.0 既有库的归属核实、逐项可更新性与替代路径见[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)，字段与授权语义见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)，不互套。

## 按变更诉求逐项判定

| 变更诉求 | 涉及属性 | 可否原地更新 | 官方依据 |
| --- | --- | --- | --- |
| 改拆分方式（水平 ↔ 垂直） | `Type` | 否 | 属性表 `Type` 允许更新为“否” |
| 增减水平拆分挂载的 RDS 实例 | `RdsInstance` | 否 | 属性表 `RdsInstance` 允许更新为“否” |
| 增减垂直拆分的实例或库列表 | `InstDbName` | 否 | 属性表 `InstDbName` 及其子属性允许更新为“否” |
| 更换存储实例类型 | `DbInstType` | 否 | 属性表 `DbInstType` 允许更新为“否” |
| 修改数据库名 | `DbName` | 否 | 属性表 `DbName` 允许更新为“否” |
| 修改编码 | `Encode` | 否 | 属性表 `Encode` 允许更新为“否” |
| 修改账号或密码 | `AccountName`、`Password` | 否 | 属性表两项允许更新均为“否” |
| 更换目标实例 | `DrdsInstanceId` | 否 | 属性表 `DrdsInstanceId` 允许更新为“否” |
| 调整建库时序输入 | `DbInstanceIsCreating` | 否 | 属性表 `DbInstanceIsCreating` 允许更新为“否” |

表中“否”均来自官方属性表“允许更新”列的逐项核对。不在表内的诉求先查官方资源定义或目标环境 `GetResourceType` 的属性表，不用“属性存在”或“schema 可选”推断可更新性。

## 提交栈更新前的排查步骤

1. **诉求映射到属性**：把变更诉求逐项映射到上表属性；字段含义不明时读[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，不按参数名或产品术语猜。一个诉求可能对应多个属性（如垂直拆分调整同时涉及 `InstDbName` 与 `AccountName`），逐项记录。
2. **逐项核对允许更新列**：按上表或官方资源定义逐项查看命中属性的“允许更新”列；本页已核对该资源全部属性为否。目标环境 schema 与官方摘录冲突时，以实时 `GetResourceType` 结果与官方文档为准并保留差异。
3. **命中“否”先定替代路径**：不要把“改属性后提交更新”当作实施路径。先决定替代方向（如另行建库或迁移），并核对新路径前提：实例已存在、拆分字段组合与数量上限、垂直拆分账号授权等，见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；既有垂直拆分库迁入模板前另做逐实例逐库核对，见[既有垂直拆分库迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)。替代方案的具体可行性、步骤、影响与停机要求不在 ROS 资源正文中，需按官方数据库管理/迁移资料或目标环境核实（可从 [PolarDB-X 官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) 进入），本页不推断。
4. **不要绕行，未命中资源属性才走常规更新**：替代路径未定时，不改 `Type` 取值、不增删 `RdsInstance`/`InstDbName`、不更换资源类型或逻辑 ID，也不追加 `DATASOURCE::DRDS::DrdsDB` 来“刷新”建库配置。变更只涉及参数元数据、条件或依赖且不改该资源任何属性时，才继续常规模板更新检查，并逐项回读属性绑定与引用。
5. **不臆测失败表现**：已核实资料只给出“允许更新为否”，未给出提交后的具体报错、替换或重建行为；实际表现以栈更新结果、目标环境与官方文档为准，排查时先看栈事件与资源状态，不预写未核实的行为。

## 与只读查询刷新的区别

`DATASOURCE::DRDS::DrdsDB` 是按库名的只读查询资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)）；`RefreshOptions`（`Always`、`Never`）只控制该数据源资源在栈更新时的刷新策略，不是修改数据库配置或重放建库属性的开关，也不能绕过创建资源的不允许更新结论。数据源两个输入属性允许更新均为“是”，但允许更新不等于每次栈更新都重新查询；默认 `Never` 在栈更新时不刷新，生效条件与更新后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。建库资源的变更可行性仍按本页判定。

- **迁移或替代路径前先建只读基线**：用 `DATASOURCE::DRDS::DrdsDB` 按官方释义记录库名、拆分模式、数据库类型、实例角色、Schema ID 与创建时间，作为迁移前后的对照。查询结果只说明现状，不能证明可原地更新，也不能证明无损迁移；核对项与语义冲突处理见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。

## 依赖与容易踩什么坑

- **把“改模板”当“改库”**：全部 10 个属性允许更新均为“否”，改 `Type`、`RdsInstance`、`InstDbName`、`DbInstType`、`DbName`、`Encode`、`AccountName`、`Password` 等都不是原地更新路径。
- **把“可选”当“可改”**：schema 标为可选不等于允许更新；本资源全部属性的允许更新列均为“否”。
- **先提交后排查**：应在提交栈更新前逐项核对“允许更新”；命中“否”先完成替代路径决策，再决定模板怎么改，避免把决策成本转嫁给栈更新失败。
- **误用数据源刷新**：`RefreshOptions=Always` 只影响数据源查询刷新，不改变数据库配置。
- **把新库选型当变更方案**：水平/垂直字段组合只服务新库创建；已建库后改拆分方式或挂载实例需另选路径。
- **层级混淆**：产品/实例层的升级、规格与形态调整不经过 `DrdsDB` 属性完成，见 [PolarDB-X 产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- **误绑输入放大变更**：排查时逐项核对每个属性的取值来源，是否误用另一资源或业务开关的输入；业务/生命周期开关只用于 `Condition` 或输出条件，类型按资源定义（List、Boolean、String）。
- **替代路径另行建库后读取属性**：仍按先创建、再同库名查询并建立依赖处理，见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
- **以摘录推断目标环境**：目标环境 schema 与官方摘录冲突时，用 `GetResourceType` 与官方资源定义核对，不在本地推断。
