# 配置迁移后的源实例处置

复制引擎、规格和存储配置后，仍须完成数据迁移、业务切换和验证。计划释放或退订源实例时，先按[迁移前查询顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)核对实例信息。需要库级清单时另用 `DATASOURCE::RDS::Databases` [盘点数据库](knowledge://clouds/aliyun/products/rds/database-inventory.md)。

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

- `RefreshOptions` 默认 `Never`，栈更新不刷新。迁移期间或解除保护后须重查时设 `Always`，或另行查询最新状态。
- 按[既有实例查询](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)确认 `DBInstanceStatus` 正常且 `LockMode` 未锁定。核对 `DBInstanceType` 和 `IncrementSourceDBInstanceId`，避免误处置灾备或只读实例。包年包月实例另查 `ExpireTime`，评估退订或保留至到期。
- 目标实例用 `ALIYUN::RDS::DBInstance` 创建时，按目标地域[重新核对可售组合](knowledge://clouds/aliyun/products/rds/availability.md)及网络。运行状态以数据源查询结果为准。[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## 先查询，再定处置顺序

数据迁移、业务切换和验证完成后，按**灾备关联、释放保护、付费方式**的顺序核对。每步变更后重查确认，未完成时保留源实例。

1. **灾备关联**。若 `GuardDBInstanceId` 有值，释放主实例会中断灾备增量同步。仍需容灾时在新实例重建灾备关系，否则按官方流程切换、提升或移除灾备关系与同步链路。确认源实例已无灾备挂载后再继续。[实例数据容灾解决方案](https://help.aliyun.com/zh/rds/support/instance-disaster-recovery)
2. **释放保护**。若 `DeletionProtection` 已开启，控制台和 API 手动释放均会被拦截。通过控制台或 `ModifyDBInstanceDeletionProtection` 关闭保护后重查。MySQL 按量付费与 Serverless 实例的保护仅防手动误删，欠费超过 15 天或安全合规风险仍可能触发自动释放。[释放保护](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/enable-or-disable-the-release-protection-feature-for-an-apsaradb-rds-for-mysql-instance) · [ModifyDBInstanceDeletionProtection](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-modifydbinstancedeletionprotection)
3. **付费方式**。按量付费和 Serverless 实例走释放流程。暂停的按量付费实例须先启动再释放，或通过 `DeleteDBInstance` 释放。包年包月实例须退订，暂不支持通过 API 退订，先核对退费规则。[释放或退订 RDS MySQL 实例](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/release-or-unsubscribe-from-an-instance)

`PayType` 常见返回值示例为 `Postpaid`（按量付费）、`Prepaid`（包年包月）、`SERVERLESS`（Serverless），完整取值以官方定义为准，不要把中文描述当作 API 枚举。 [DescribeDBInstanceAttribute](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describedbinstanceattribute)

连带影响与数据保留（引自 RDS MySQL 官方释放说明）：

- 释放主实例后，包年包月的只读实例自动退款并释放，按量付费的只读实例直接释放；处置前用返回值 `ReadOnlyDBInstanceIds` 核对挂载的只读实例。释放主实例下最后一个只读实例前，须先关闭读写分离功能。
- 释放或退订后数据是否保留取决于回收站条件与释放后备份保留策略：到期释放或手动退订的包年包月实例、手动释放的按量付费与 Serverless 实例会进入回收站，可解锁重建；处置前确认数据保留安排。
- 上述释放、退订与保护范围细则引自 RDS MySQL 文档；其他引擎执行前按对应引擎的释放与释放保护文档核对。

## 执行与复查

处置前确认备份有效性、保留策略和回退安排。释放或退订是独立变更操作。通过控制台、API 或对应变更资源执行并复查结果。移除只读数据源不会释放云上实例。
