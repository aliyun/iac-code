# 数据保护与生命周期

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

需要防止误删误覆盖、满足加密或容灾要求，希望自动转储冷数据、清理过期对象与历史版本，或要为 Bucket 开启访问日志转存时使用本专题。存储类型选型见主入口。

## 版本控制

- 通过 `VersioningConfiguration` 声明版本控制状态；开启后对象的覆盖与删除会以历史版本保存，可恢复到任意历史版本，适合关键业务数据。具体字段结构以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准。
- 各版本均计费；配合生命周期规则清理过期历史版本和删除标记，控制存储成本。
- 暂停版本控制会停止新版本累积，已有历史版本仍可按版本管理。
- 版本控制是跨区域复制的前提：源与目标 Bucket 的版本控制状态必须一致且不处于暂停状态，复制进行中不允许改变该状态。

[版本控制](https://help.aliyun.com/zh/oss/user-guide/overview-78/) · [数据保护概述](https://help.aliyun.com/zh/oss/user-guide/data-protection-overview)

## 服务端加密

- 通过 `ServerSideEncryptionConfiguration` 为 Bucket 配置默认服务端加密规则；常见方式包括 SSE-OSS（如 AES256）与依赖 KMS 的 SSE-KMS，具体字段和取值以[数据加密](https://help.aliyun.com/zh/oss/user-guide/data-encryption/)与[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准。
- 选择 KMS 方式前确认 KMS 服务与密钥已就绪，避免部署后才暴露依赖。

## 跨区域复制

- 对容灾要求高的数据，在另一地域维护副本；目标对象保留源对象的键、版本、元数据与内容。
- 除版本控制状态约束外，还需注意：冷归档、深度冷归档对象不支持复制；Appendable 类型对象不支持复制到冷归档、深度冷归档目标 Bucket。
- 跨区域复制按成功复制的对象计请求费用，开启 RTC 另计费用；启用前按对象数量、数据量与恢复目标评估成本。

[跨区域复制](https://help.aliyun.com/zh/oss/user-guide/cross-region-replication-overview/)

## 生命周期与转储

- `LifecycleConfiguration.Rules` 支持两类动作：`Transitions`（指定天数后转储到 IA、Archive、ColdArchive 等更低成本类型）与 `Expiration.Days`（到期自动删除）。
- 最低存储时长：IA 30 天、Archive 60 天、ColdArchive 180 天；不足时长删除或再次转储会产生不足规定时长容量费用，转储后访问低频与归档类型还会产生数据取回费用。
- 删除规则务必精确限定对象前缀，先在测试 Bucket 验证再用于生产；关键数据同时开启版本控制兜底。
- 归档读取需解冻（约 1 分钟或开启直读），冷归档解冻常需 1~12 小时，恢复窗口按业务恢复目标评估。

[生命周期概述](https://help.aliyun.com/zh/oss/user-guide/overview-54/) · [存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/)

## 访问日志转存

- 业务 Bucket 已上线且模板按名称引用、只需补开访问日志时，选用独立资源 `ALIYUN::OSS::BucketLogging`：`Bucket` 填源 Bucket 名称，`TargetBucket` 指向独立日志桶集中存放访问日志；不接管 Bucket 本体与创建配置，也不需要重建业务桶。目标日志桶既可按名称复用既有桶，也可由同栈 `ALIYUN::OSS::Bucket` 创建并用 `Fn::GetAtt` 取 `Name` 绑定。
- 若 Bucket 本体由同栈 `ALIYUN::OSS::Bucket` 创建并统一托管，可继续使用其 `LoggingConfiguration`（见下文“日志与资源管理”）；选择依据是是否接管 Bucket 本体，以及是否需要独立管理日志转存字段。
- 源桶边界：`Bucket` 必填且不允许更新。资源创建后不能通过修改该属性把日志配置改挂到另一个源桶；要为另一个源桶开启日志，应为该桶单独创建 `ALIYUN::OSS::BucketLogging`。
- 可原地调整的字段：`TargetBucket` 必填且允许更新；`LoggingRole` 与 `TargetPrefix` 可选且允许更新，`TargetPrefix` 可为空。调整日志接收桶、前缀或授权角色不需要重建源桶，也不要因这些调整误触发资源替换。
- 目标桶前提：`TargetBucket` 应为具备日志写入授权的存储桶。模板只绑定目标桶名称，不表示账号侧授权已就绪；部署前按官方资源文档与账号配置核对。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)
- 输出用法：`Fn::GetAtt` 可返回 `TargetBucket`（存储访问日志的桶）、`TargetPrefix`（保存日志对象的前缀，可为空）与 `LoggingRole`（用于存储桶日志记录的授权角色）。需要把这些结果暴露给栈输出或下游引用时，读取对应返回属性。
- 常见误判：把源 `Bucket` 不可更新误解为必须重建业务桶才能补开日志；或反过来以为更换源桶可以原地更新，而调整 `TargetBucket`、`TargetPrefix`、`LoggingRole` 反而需要重建。
- 其他部署前提与云端生效结果不在本页依据中给出；需要核实时以资源 schema 和账号侧配置为准。

[ALIYUN::OSS::BucketLogging schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)

## 日志与资源管理

- `LoggingConfiguration` 将访问日志转存到指定日志 Bucket；日志 Bucket 与业务 Bucket 分离，避免权限混用和误删。
- 按名称复用的已上线 Bucket 补开日志，或需要独立调整转存字段时，使用独立资源 `ALIYUN::OSS::BucketLogging`，选型、更新边界与输出用法见上节“访问日志转存”。
- `ResourceGroupId` 与 `Tags` 用于接入既有的资源组与标签体系，值与账号现有管理维度对齐。

[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
