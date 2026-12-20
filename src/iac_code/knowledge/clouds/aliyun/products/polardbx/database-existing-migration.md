# PolarDB-X 1.0 既有库配置迁移决策顺序与旧库保护

本页面向栈外已有 PolarDB-X 1.0（DRDS）数据库、调用方想把其配置迁入 ROS 模板并保护旧库的场景：先确认所有权与目标，只读引用走基线核对，栈纳管未核实流程前停手；发现配置差异再查不可更新约束与拆分前提。2.0 既有库的配置迁移与旧库保护另见[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。调用方明确由本栈新建库且未要求核对或接管栈外旧库时，本页不适用，回产品入口创建分支。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。下面四步速查给出资源选择、停手与旧库保护结论；决策表与行内专题用于逐分支核对、逐项释义、字段映射或环境核实。

## 四步速查：先定分支与停手结论

1. **所有权与目标**：核对旧库管理方、所属实例与库名证据、原访问路径、变更/删除权限，以及本栈目标是只读引用还是栈纳管；任一项未明即停手，不改模板，也不预读字段、变更或拆分页。
2. **只读引用分支**：声明 [`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，必填输入只有 `DrdsDatabaseName`；查询不创建、不修改、不接管库，也无实例 ID 输入。无下游取值需求时不追加查询。
3. **栈纳管分支**：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 是创建资源，官方正文未给出既有库导入或接管流程；未核实前停手，保留旧库、原管理方与原访问路径，不用同名建库声明或改模板当接管。
4. **发现配置差异后**：该资源全部 10 个顶层属性不允许原地更新，`InstDbName` 子属性同样不可更新；再按差异核对对应拆分前提，未核实可行路径前停手，不把更新栈或数据源刷新当迁移。

依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)属性表与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)：前者用于在已有实例上创建数据库、`Fn::GetAtt` 无返回属性，后者只读查询、不改变库生命周期；官方摘录未给出既有库导入或接管流程。本页不新增接管能力；“摘录未提供”不等于“官方确认不可行”，需按官方资料与目标环境核实。

## 何时采用

- 既有数据库由控制台、其他栈或自动化流程管理，想把配置迁入本栈模板，同时要求不破坏旧库与原访问路径。
- 需要先判定目标是只读引用还是栈纳管，再决定声明数据源、建库资源还是停手核实。
- 发现配置与模板期望有差异，需按不可更新约束与拆分前提逐项排查后再决定路径。
- 不适用：新库创建与字段组合见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；实例级账号迁入与旧账号保护见[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)；产品或实例形态升级见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 决策顺序与直达查阅路径

| 顺序 | 先回答 | 命中后直达 | 未满足时 |
| --- | --- | --- | --- |
| 1. 所有权与目标 | 旧库由谁管理、库名、所属 `DrdsInstanceId` 证据、原访问路径、变更/删除权限是什么；本栈目标是只读引用还是栈纳管 | 目标为只读引用只进第 2 行；目标为栈纳管只进第 3 行 | 任一项未明确即停手；不读字段页、不改模板、不让两套栈同时管理同一库 |
| 2. 只读引用 | 本栈是否不改变库生命周期 | 声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`；该资源无实例 ID 输入，基线记录 `StorageType`＝数据库拆分模式、`SplitMode`＝数据库类型。仅需逐项释义、语义冲突或刷新复核时才读[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)或[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) | 无下游取值需求不追加查询；不重复读取同一专题或同一库 |
| 3. 栈纳管或接管 | 是否存在已核实的导入、接管或等效流程 | `ALIYUN::DRDS::DrdsDB` 是创建资源，同名声明不是导入或接管，修改模板也不等于迁移配置；需查官方原文或目标环境支持时才读[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md) | 未核实流程前保留旧库、原管理方与原访问路径，不删除、不重建、不切换 |
| 4. 发现配置差异 | 基线与拟迁入配置差在哪些官方属性 | 全部 10 个顶层属性不允许原地更新，`InstDbName` 子属性同样不可更新，`RefreshOptions` 也不是迁移开关；需逐项映射变更诉求或提交前排查时才读[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) | 未核实替代路径前停手；不把改属性、更新栈或刷新数据源当迁移 |
| 5. 拆分前提 | 差异是否涉及水平/垂直拆分或垂直账号权限 | 水平 `RdsInstance` 最多 5 个存储实例；垂直 `InstDbName` 最多 5 个存储实例、每实例 `ShardDbName` 最多 5 个库且 `AccountName` 须覆盖全部相关库。需字段组合细节才读[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，既有垂直拆分库需逐实例逐库核对权限与清单时才读[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) | 前提满足只说明可继续核对，不证明接管成立；缺项或超限停手 |
| 6. 输出与验证边界 | 需要读取或验证什么属性 | DRDS 建库资源无 `Fn::GetAtt`；库属性来自数据源并经 `Fn::GetAtt` 读取，不回显输入参数。输出误绑定见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)，创建后查询依赖见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) | 查询成功只说明库存在且属性可读，不证明接管、数据一致、权限覆盖或运行时健康 |

进入本页后只沿命中分支继续：未确认所有权与目标前不预读字段、变更或垂直拆分专题，也不做产品目录检索；未发现差异不预读不可更新约束；本地未覆盖、冲突或需核对目标环境时才读[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## 停手条件与旧库保护

- 停手条件：所有权、所属实例或目标（只读引用还是栈纳管）未明确；要影响既有库生命周期但没有已核实的导入、接管或等效流程；基线语义冲突未消解，或配置差异没有已核实替代路径；垂直拆分清单或权限缺失、数量超限。
- 停手时记录未核实点与已核对证据；不用同名建库、改模板、删除旧库、切换访问路径或重复查询代替核实。
- 未完成已核实的迁入与切换前，不删除、不重建、不禁用既有库，不中断应用原访问路径；保留原管理方与回退路径。
- 不用同名 `ALIYUN::DRDS::DrdsDB` 声明既有库，不修改既有库属性来“对齐模板”，`RefreshOptions` 也不是迁移开关。
- 切换稳定、下游引用完成且各方确认后，才按旧库所有者流程评估下线；密码等敏感值不入模板、输出或文档，只记录凭据来源与轮换方式。

## 容易踩什么坑

- 把同名建库、改模板或数据源刷新当作既有库接管或迁移。
- 先查字段或拆分，却未确认所有权与目标。
- 把数据源查询成功、账号名存在、部分授权或产品层升级当作接管与权限覆盖证据。
- 基线语义冲突未消解就推进变更；把 `Schema`、`InstRole` 当库名或实例 ID，或互换 `StorageType` 与 `SplitMode`。
- 为“再确认”重复读取专题、重复查询同一库或追加数据源。
- 未核实迁移路径前删除、重建旧库或中断原访问路径。

资料：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
