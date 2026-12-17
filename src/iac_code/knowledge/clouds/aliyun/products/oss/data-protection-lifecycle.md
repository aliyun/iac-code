# 数据保护与生命周期

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

需要防止误删误覆盖、满足加密或容灾要求、自动转储冷数据、清理过期对象与历史版本，或评估存储档位的最低存储时长、计量下限与解冻时长时使用本专题。冷热档位与多可用区取舍见主入口；Bucket 创建与查询见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。

## 存储类型计量与解冻

- ROS `ALIYUN::OSS::Bucket` 的 `StorageClass` 默认 `Standard`，取值 `Standard` / `IA` / `Archive` / `ColdArchive`；OSS 产品侧另有 Deep Cold Archive 等类型，完整取值以 [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准。[存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/)

| 存储类型 | 访问特征 | 最低存储时长 / 最小计量 | 读取方式 |
|---|---|---|---|
| Standard | 频繁访问 | 无最低时长 | 实时读取 |
| IA | 平均每月 1~2 次 | 30 天 / 64 KB | 实时读取，收取数据取回费用 |
| Archive | 极少访问 | 60 天 / 64 KB | 解冻约 1 分钟，或开启直读 |
| ColdArchive | 极少访问 | 180 天 / 64 KB | 解冻后读取，常需 1~12 小时 |

- 不足最低存储时长就删除或再次转储，会按不足规定时长的差额收取补偿性的容量费用（补偿计费）；转储后访问低频与归档类型还会产生数据取回费用。生命周期转储间隔与保留期按此设计，恢复窗口按业务恢复目标评估，归档档位不是“随时可读”，需要即时恢复的数据不宜放入 ColdArchive。[生命周期概述](https://help.aliyun.com/zh/oss/user-guide/overview-54/) · [存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/)
- `RedundancyType` 默认 `LRS`（本地冗余，冗余范围在同一可用区）；`ZRS`（同城冗余）将数据冗余到同地域多个可用区，适合对可用性要求更高的数据。冷归档、深度冷归档仅支持本地冗余，不能与 ZRS 组合。[存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/) · [数据保护概述](https://help.aliyun.com/zh/oss/user-guide/data-protection-overview)

## 版本控制

- 通过 `VersioningConfiguration` 声明版本控制状态；开启后对象的覆盖与删除会以历史版本保存，可恢复到任意历史版本，适合关键业务数据。具体字段结构以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准。
- 各版本均计费；配合生命周期规则清理过期历史版本和删除标记，控制存储成本。
- 暂停版本控制会停止新版本累积，已有历史版本仍可按版本管理。
- 配置跨区域复制时，源与目标 Bucket 的版本控制状态必须一致且不处于暂停状态，复制进行中不允许改变该状态。

[版本控制](https://help.aliyun.com/zh/oss/user-guide/overview-78/) · [数据保护概述](https://help.aliyun.com/zh/oss/user-guide/data-protection-overview)

## 服务端加密

- 通过 `ServerSideEncryptionConfiguration.SSEAlgorithm` 为 Bucket 配置默认服务端加密规则；SSE-OSS 使用 `AES256`，SSE-KMS 依赖 KMS，具体字段和取值以[数据加密](https://help.aliyun.com/zh/oss/user-guide/data-encryption/)与[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准。
- 选择 KMS 方式前确认 KMS 服务与密钥已就绪，避免部署后才暴露依赖。

## 跨区域复制

- 对容灾要求高的数据，在另一地域维护副本；目标对象保留源对象的键、版本、元数据与内容。
- 除版本控制状态约束外，还需注意：冷归档、深度冷归档对象不支持复制；Appendable 类型对象不支持复制到冷归档、深度冷归档目标 Bucket。
- 跨区域复制按成功复制的对象计请求费用，开启 RTC 另计费用；启用前按对象数量、数据量与恢复目标评估成本。

[跨区域复制](https://help.aliyun.com/zh/oss/user-guide/cross-region-replication-overview/)

## 生命周期与转储

- 在 ROS 中用列表 `LifecycleConfiguration.Rule` 配置规则。每条规则以 `Prefix` 限定作用对象，`Transition` 列表用 `Days`、`StorageClass` 声明转储时点和目标档位，`Expiration.Days` 用于到期删除。提交前按 [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 校验嵌套字段。
- 转储与删除须计入最低存储时长与补偿计费（见上文计量说明）：规则天数应不低于目标档位的最低存储时长，或明确接受补偿费用；频繁改写的对象不宜过早转入低频/归档档位。
- 删除规则务必精确限定对象前缀，先在测试 Bucket 验证再用于生产；关键数据同时开启版本控制兜底。

[生命周期概述](https://help.aliyun.com/zh/oss/user-guide/overview-54/)

## 日志与资源管理

- `LoggingConfiguration` 将访问日志转存到指定日志 Bucket；日志 Bucket 与业务 Bucket 分离，避免权限混用和误删。
- `ResourceGroupId` 与 `Tags` 用于接入既有的资源组与标签体系，值与账号现有管理维度对齐。

[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
