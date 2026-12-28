# PolarDB-X 1.0 既有库配置迁移决策顺序与旧库保护

迁移 PolarDB-X 1.0（DRDS）既有库配置时，先确认所有权与迁移目标。2.0 见[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。

## 决策顺序

依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)属性表与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)：前者用于在已有实例上创建数据库、`Fn::GetAtt` 无返回属性，后者只读查询、不改变库生命周期；官方摘录未给出既有库导入或接管流程。本页不新增接管能力；“摘录未提供”不等于“官方确认不可行”，需按官方资料与目标环境核实。

其他场景见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)、[既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md)和[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 归属、迁移和验证

| 顺序 | 先回答 | 命中后直达 | 未满足时 |
| --- | --- | --- | --- |
| 1. 所有权与目标 | 旧库由谁管理、库名、所属 `DrdsInstanceId` 证据、原访问路径、变更/删除权限是什么；本栈目标是只读引用还是栈纳管 | 目标为只读引用只进第 2 行；目标为栈纳管只进第 3 行 | 任一项未明确即停手；不读字段页、不改模板、不让两套栈同时管理同一库 |
| 2. 只读引用 | 本栈是否不改变库生命周期 | 声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`；该资源无实例 ID 输入，基线记录 `StorageType`＝数据库拆分模式、`SplitMode`＝数据库类型。仅需逐项释义、语义冲突或刷新复核时才读[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)或[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md) | 无下游取值需求不追加查询；不重复读取同一专题或同一库 |
| 3. 栈纳管或接管 | 是否存在已核实的导入、接管或等效流程 | `ALIYUN::DRDS::DrdsDB` 是创建资源，同名声明不是导入或接管，修改模板也不等于迁移配置；需查官方原文或目标环境支持时才读[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md) | 未核实流程前保留旧库、原管理方与原访问路径，不删除、不重建、不切换 |
| 4. 发现配置差异 | 基线与拟迁入配置差在哪些官方属性 | 全部 10 个顶层属性不允许原地更新，`InstDbName` 子属性同样不可更新，`RefreshOptions` 也不是迁移开关；需逐项映射变更诉求或提交前排查时才读[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) | 未核实替代路径前停手；不把改属性、更新栈或刷新数据源当迁移 |
| 5. 拆分前提 | 差异是否涉及水平/垂直拆分或垂直账号权限 | 水平 `RdsInstance` 最多 5 个存储实例；垂直 `InstDbName` 最多 5 个存储实例、每实例 `ShardDbName` 最多 5 个库且 `AccountName` 须覆盖全部相关库。需字段组合细节才读[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，既有垂直拆分库需逐实例逐库核对权限与清单时才读[垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) | 前提满足只说明可继续核对，不证明接管成立；缺项或超限停手 |
| 6. 输出与验证边界 | 需要读取或验证什么属性 | DRDS 建库资源无 `Fn::GetAtt`；库属性来自数据源并经 `Fn::GetAtt` 读取，不回显输入参数。输出误绑定见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)，创建后查询依赖见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) | 查询成功只说明库存在且属性可读，不证明接管、数据一致、权限覆盖或运行时健康 |

仅在字段缺失或目标环境与文档冲突时查[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。

## 停手条件与旧库保护

- 停手条件：所有权、所属实例或目标（只读引用还是栈纳管）未明确；要影响既有库生命周期但没有已核实的导入、接管或等效流程；基线语义冲突未消解，或配置差异没有已核实替代路径；垂直拆分清单或权限缺失、数量超限。
- 停手时记录未核实点与已核对证据；不用同名建库、改模板、删除旧库、切换访问路径或重复查询代替核实。
- 未完成已核实的迁入与切换前，不删除、不重建、不禁用既有库，不中断应用原访问路径；保留原管理方与回退路径。
- 不用同名 `ALIYUN::DRDS::DrdsDB` 声明既有库，不修改既有库属性来“对齐模板”，`RefreshOptions` 也不是迁移开关。
- 切换稳定、下游引用完成且各方确认后，才按旧库所有者流程评估下线；密码等敏感值不入模板、输出或文档，只记录凭据来源与轮换方式。

## 基线核对

- 基线语义冲突未消解就推进变更；把 `Schema`、`InstRole` 当库名或实例 ID，或互换 `StorageType` 与 `SplitMode`。

资料：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) · [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) · [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
