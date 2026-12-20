# 配置迁移后的源实例处置

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。查询输入、刷新策略、状态与锁定判定见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。

适用场景：把既有 RDS 实例的配置迁移到新环境或新资源栈（目标实例由 `ALIYUN::RDS::DBInstance` 或其他流程创建），迁移完成后计划处置源实例。只复制引擎、规格、存储等配置并不代表源实例可以释放；处置决策必须先核对 `DATASOURCE::RDS::DBInstance` 的三类返回值：`DeletionProtection`（是否已开启释放保护）、`PayType`（付费方式）、`GuardDBInstanceId`（挂载的灾备实例 ID）。 [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

## 何时采用

- 迁移既有实例配置，并计划在迁移后释放或退订源实例：先按本页核对保护与关联，再排处置顺序。
- 迁移前盘点源实例的保护、计费与灾备关联：同样先查这三类返回值并记录。
- 迁移前还要数据库级清单（库名、字符集、状态、描述与账号信息）：用 `DATASOURCE::RDS::Databases` 只读盘点，见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)；实例级保护、计费与灾备仍按本文核对。两类都需要时，先按 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md) 判定任务边界并安排查阅顺序。
- 只引用既有实例、不处置它：无需处置决策；查询输入、刷新策略与状态锁定判定见[引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。

## 迁移前先读保护与关联信息

用 `DATASOURCE::RDS::DBInstance` 显式传入源实例 `DBInstanceId` 做只读查询。除 `Engine`、`EngineVersion`、`DBInstanceClass`、`DBInstanceStorage` 等迁移配置外，必须读取以下官方返回值作为处置决策依据：

| 返回值 | 官方含义 |
|--------|----------|
| `DeletionProtection` | 是否已开启释放保护功能 |
| `PayType` | 实例付费方式 |
| `GuardDBInstanceId` | 该实例如果挂载着灾备实例，即为灾备实例的 ID |

[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

最小读取片段（局部 Outputs 片段，非完整模板，`SourceDB` 为数据源资源逻辑 ID）：

```json
{"SourceProtection": {"Value": {"Fn::GetAtt": ["SourceDB", "DeletionProtection"]}},
 "SourcePayType": {"Value": {"Fn::GetAtt": ["SourceDB", "PayType"]}},
 "SourceGuardId": {"Value": {"Fn::GetAtt": ["SourceDB", "GuardDBInstanceId"]}}}
```

配套核对：

- 保护开关或灾备挂载在迁移期间可能被变更；`RefreshOptions` 默认 `Never` 时栈更新不刷新，需要最新值（如解除保护后复查）时设为 `Always` 或重新查询。
- 按[既有实例查询专题](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)确认 `DBInstanceStatus`、`LockMode` 正常后再推进迁移与处置，异常或锁定时先排查；角色判定用 `DBInstanceType`、`IncrementSourceDBInstanceId`（未返回表示主实例，有值时结合实例类型核对），规则见同一专题，本页不重复，避免把灾备或只读实例当作独立主实例处置。
- 包年包月实例可加读 `ExpireTime` 核对到期时间，评估是立即退订还是保留至到期。
- 源实例的保护、计费、灾备与状态一律以本数据源返回值判定；创建型 `ALIYUN::RDS::DBInstance` 的返回集合另按其官方定义核对，不能假定包含这些运行态字段。 [ALIYUN::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)
- 新建目标实例不是全量照抄：目标地域的可售规格、存储类型与网络需按 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md) 重新确认。

## 先查询，再定处置顺序

前提：数据迁移完成、业务已切换到新实例并验证（查询成功不能证明迁移完成），确需处置源实例。判定顺序固定为**先灾备关联，再释放保护，最后付费方式**；每一步的变更动作完成并复查后，才进入下一步。

1. **先核对灾备关联**：`GuardDBInstanceId` 有值说明源实例挂载着灾备实例；官方说明灾备实例的增量数据来源是主实例，先释放源实例会使灾备实例失去数据来源、中断灾备同步。必须先按官方容灾文档决定灾备实例去留（仍需容灾的把灾备关系重建到新实例；不再需要的按官方流程完成切换、提升或移除灾备关系与同步链路），重查确认 `GuardDBInstanceId` 不再返回后再进入后续分支；直接排源实例释放是错误决策。 [实例数据容灾解决方案](https://help.aliyun.com/zh/rds/support/instance-disaster-recovery)
2. **再核对释放保护**：`DeletionProtection` 已开启时，通过控制台或 API 的手动释放会被拦截。先经控制台「修改实例释放保护」或 `ModifyDBInstanceDeletionProtection` API 关闭释放保护，重查确认已关闭后才排释放步骤；保护开启不是跳过处置的理由，也不能不解除就直接释放。按 MySQL 文档，释放保护面向按量付费与 Serverless 实例，只防手动误删，不能阻止欠费超过 15 天、安全合规风险等触发的自动释放，不要把「保护已开启」当作实例不会被释放的保证。 [开启或关闭实例释放保护](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/enable-or-disable-the-release-protection-feature-for-an-apsaradb-rds-for-mysql-instance) · [ModifyDBInstanceDeletionProtection](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-modifydbinstancedeletionprotection)
3. **按付费方式定处置路径**：按量付费、Serverless 实例走「释放」流程；包年包月实例不能直接释放，走「退订」流程（官方相关 API 说明包年包月实例暂不支持通过 API 退订），退费规则按官方计费文档核对，不要假设包年包月可像按量付费一样「释放即止损」。暂停状态的按量付费实例无法直接释放，须先启动实例再释放，或通过 `DeleteDBInstance` API 释放。 [释放或退订 RDS MySQL 实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/release-or-unsubscribe-from-an-instance)
4. **最后排处置步骤**：以上分支全部处理完毕，才把释放或退订列为独立的变更操作；任一项未完成时保留源实例并记录待办，不排释放。

分支结论速查：

| 返回值 | 分支结论 |
|------|------|
| `GuardDBInstanceId` 有值 | 先处置灾备实例与同步关系，再进入保护与计费分支；不可直接释放源实例。 |
| `GuardDBInstanceId` 无值 | 该字段未指示灾备挂载，继续核对保护与计费；角色判定见[引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)，先确认处置对象正确。 |
| `DeletionProtection` 已开启 | 手动释放会被拦截；先关闭保护并重查确认，再排释放。 |
| `DeletionProtection` 未开启 | 无需解除保护，直接进入付费方式分支。 |
| `PayType` 为按量付费或 Serverless | 走「释放」流程。 |
| `PayType` 为包年包月 | 不能直接释放，走「退订」流程。 |

`PayType` 常见返回值示例为 `Postpaid`（按量付费）、`Prepaid`（包年包月）、`SERVERLESS`（Serverless），完整取值以官方定义为准，不要把中文描述当作 API 枚举。 [DescribeDBInstanceAttribute](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describedbinstanceattribute)

连带影响与数据保留（引自 RDS MySQL 官方释放说明）：

- 释放主实例后，包年包月的只读实例自动退款并释放，按量付费的只读实例直接释放；处置前用返回值 `ReadOnlyDBInstanceIds` 核对挂载的只读实例。释放主实例下最后一个只读实例前，须先关闭读写分离功能。
- 释放或退订后数据是否保留取决于回收站条件与释放后备份保留策略：到期释放或手动退订的包年包月实例、手动释放的按量付费与 Serverless 实例会进入回收站，可解锁重建；处置前确认数据保留安排。
- 上述释放、退订与保护范围细则引自 RDS MySQL 文档；其他引擎执行前按对应引擎的释放与释放保护文档核对。

## 操作边界

- `DATASOURCE::RDS::DBInstance` 只读，不代替任何变更或释放操作：关闭保护、处置灾备、释放或退订都要通过控制台、API 或对应变更资源完成；从资源栈移除该数据源资源不会释放云上实例。
- 建议处置顺序：查询核对 → 处置灾备关联 → 关闭释放保护（若开启）→ 确认释放或退订路径 → 执行处置 → 复查确认结果。

## 易错边界

- 只复制 `Engine`、`DBInstanceClass`、`DBInstanceStorage` 等配置就安排源实例释放，漏读保护、计费与灾备关联。
- 把「迁移完成」或「查询成功」当作「源实例可释放」：保护、灾备关联、付费方式都会独立阻止或改变处置流程。
- 以为把数据源资源从模板移除就会释放实例，或试图用数据源关闭保护、释放实例。
- 对包年包月实例直接排释放，或忽略 `GuardDBInstanceId` 指示的灾备挂载，源实例释放后灾备链路悬空。
- 关闭保护或处置灾备后未重查确认就排释放；用 `RefreshOptions: Never` 的旧查询结果做处置决策。
- 以为 `DeletionProtection` 能阻止一切释放：欠费、合规风险触发的自动释放不受保护。
- 用 `DATASOURCE::RDS::Databases` 的库名、状态、字符集、描述或账号权限信息推断实例级释放保护、计费、灾备或状态锁定结论。
