# RDS MySQL 备份查询与恢复到新实例

## RDS MySQL 释放后备份留存

- 实例内手动备份只增加恢复点，不改变释放后的保留策略。查看目标实例的 `DescribeBackupPolicy.ReleasedKeepPolicy`，字段缺失时先核实，不能按默认值推断。
- `None` 不保留任何实例备份，包括手动备份。`Lastest` 只保留最后一个已完成的备份，`All` 保留全部已完成的备份。后续备份可能替换需要的最后一个恢复点。
- 需要留存时，释放前确认实例支持该策略、策略已生效且覆盖所需的已完成备份。否则先将数据逻辑导出至独立存储并验证可恢复。云盘快照备份不支持直接下载。

## 查询在用和已释放实例的备份

- 在源账号和地域内，先确定源实例 ID 和要恢复的备份集或时间点。按源实例的实际版本核对恢复条件，不套用新购实例的推荐版本。
- 在用实例通过 [DescribeBackups](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/api-rds-2014-08-15-describebackups-mysql) 查询。[实例释放后](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/release-or-unsubscribe-from-an-instance)，仍在回收站时可核对重建条件，已保留的备份可用于恢复到新实例。
- 查询 RDS MySQL 已释放实例备份，向 `DescribeDetachedBackups` 传入源地域 `Region`、源实例 `DBInstanceId` 和备份时间范围 `StartTime`、`EndTime`。[接口参数](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/api-rds-2014-08-15-describedetachedbackups-mysql)
- 只有释放时间时，向前覆盖可能的备份时段，查询时间用 UTC（`yyyy-MM-ddTHH:mmZ`）。结合 `TotalRecordCount`、`PageNumber` 和 `PageSize` 翻页。空结果仅说明当前条件未命中，不能据此断定备份已删除。

## 选择备份集

- 不能假设控制台链接里的 `UserBackupId` 等同于 API 的 `BackupId`。按源实例和时间补查，从同一条 `Items.Backup` 记录取 `DBInstanceId` 和 `BackupId`。
- 先核对源实例、备份时间和可核实的引擎版本，再检查 `BackupStatus` 为 `Success`、`IsAvail` 为 `1`。仅返回一条记录也不能省略归属核对。实例或版本不符时排除该记录，保留原目标，按源实例和时间补查。
- 多条匹配时按用户指定的恢复点选择。仍无法确定时，列出可选备份的时间、类型和备份集 ID 供确认，不能自行换源或改用最近一次备份。

## ROS 克隆参数

[ALIYUN::RDS::DBInstanceClone](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstanceclone) 的 `DBInstanceId` 指源实例。按备份集恢复时填入与源实例匹配的 `BackupId`。按时间点恢复时，先核实支持范围，再将可恢复区间内的时间以 UTC（`yyyy-MM-ddTHH:mm:ssZ`）传给 `RestoreTime`。不要用释放时间替代恢复点。

模板通过 `Ref` 引用参数时，核对实际传参覆盖默认值后的组合。模板校验通过不能证明备份属于指定实例，也不能证明已释放实例支持该克隆路径。
