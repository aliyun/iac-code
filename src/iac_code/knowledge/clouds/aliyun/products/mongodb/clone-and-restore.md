# 克隆与恢复实例

适用于用 `ALIYUN::MONGODB::Instance` 从已有实例的备份集或时间点复制新实例；条件必填组合以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)为准。

## 何时采用

- 需要一套与生产数据一致的演练、验证或回滚环境，而不是空实例。
- 需要跨地域复制实例数据。

## 依赖什么

- 源实例与可用备份点须先存在；备份点 ID 可通过 `DescribeBackups` 查询。
- 新实例的规格、存储与网络仍按 [新建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md) 与 [网络接入与访问控制](knowledge://clouds/aliyun/products/mongodb/network-and-access.md) 判断。

## 条件必填字段组

- `SrcDBInstanceId`：源实例 ID，克隆实例时必填；摘要提示还须同时指定其他恢复相关参数（原文截断），配套组合以官方资源定义为准。
- `RestoreType`：恢复方式，AllowedValues [0, 1, 2, 3]；0 表示按指定备份集恢复，1、2、3 的完整语义摘要截断，使用前核对官方文档。
- `BackupId`：备份点 ID；摘要提示须与其他参数同时指定（原文截断），组合条件以官方资源定义为准。
- `RestoreTime`：恢复时间点，格式 `yyyy-MM-ddTHH:mm:ssZ`，仅在对应恢复方式下可指定（适用条件摘要截断）。
- `SrcRegion`：源实例地域，`RestoreType` 为 2 或 3 时必填。
- `DatabaseNames`：克隆时指定要克隆的数据库；不指定时的行为摘要截断，见官方文档。
- 克隆场景对 `EngineVersion` 另有版本条件（摘要截断），选版本前核对官方资源定义。

## 易错边界

- 跨地域恢复漏写 `SrcRegion` 会导致条件必填缺失；先确认 `RestoreType` 再决定地域字段。
- 不要凭 `RestoreType` 的数字推断语义，也不要假设 `BackupId` 与 `RestoreTime` 可以同时随意指定；两者的适用条件都以官方定义为准。
- 时间点格式必须逐字符合 `yyyy-MM-ddTHH:mm:ssZ`。
