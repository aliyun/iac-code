# Bucket 合规保留策略

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

审计、合规或法务留存要在指定 Bucket 上设置固定保留期，且要求保留期内对象不可删除、不可修改时，使用 Bucket 级别合规保留策略（WORM）。它作用于整个 Bucket，不是单个目录或对象；若只需对象级独立保留，使用对象级别保留策略（ObjectWorm），两者互斥，同一 Bucket 不支持同时开启。目标桶的创建与查询选择见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)，存储档位、版本控制与生命周期见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。[Bucket 级别保留策略](https://help.aliyun.com/zh/oss/user-guide/oss-retention-policies)

## ROS 资源与创建前定案

- `ALIYUN::OSS::BucketWorm` 用于新建一条合规保留策略，不创建、不接管 Bucket 本体。目标 Bucket 必须已存在或由同栈先行创建；同栈新建时可引用 `ALIYUN::OSS::Bucket` 的 `Name` 输出，复用已有桶时可先核实名称或用 `DATASOURCE::OSS::Bucket` 查询。[BucketWorm schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketworm)
- `Bucket`（string，必填，不允许更新）：目标存储桶名称。属性名是 `Bucket`，不是 `BucketName`；跨资源复用模板时逐项核对，不要把 `ALIYUN::OSS::Bucket` 的输入名套用过来。
- `RetentionPeriodInDays`（integer，必填，不允许更新）：对象保留天数，最小 1、最大 25567。创建前与业务确认；部署后不能原地调整。
- 两项输入在创建时都必须给出。需要变更保留天数或目标桶时，不能把既有资源当作可更新对象处理；应重新评估资源创建或替换方案，并核对产品侧锁定后的限制与延长路径。

## 依赖与边界

- 版本控制：设置保留策略前，目标 Bucket 的版本控制状态必须是“开启”或“未开启”，`Suspended`（暂停）不支持。保留策略可与版本控制同时开启，需要同时保留历史版本时可先开启版本控制；保留策略锁定后，版本控制不能从开启切换为暂停。[版本控制](https://help.aliyun.com/zh/oss/user-guide/overview-78/)
- OSS-HDFS：同一 Bucket 不支持同时开启 OSS-HDFS 与保留策略。若业务同时需要 HDFS 与 WORM，应拆分 Bucket 或重新评估方案。
- 生命周期：保留期内仍可通过生命周期规则转换存储类型以优化成本，但不能删除受保护对象。
- 版本协同：保留策略与版本控制同时开启时，删除操作只产生删除标记，对象的所有版本仍受保护；删除标记本身不受保留策略保护。
- 删除边界：Bucket 内存在处于保护周期内的对象时，无法删除该合规保留策略，也无法删除该 Bucket；Bucket 为空时其所有者可删除 Bucket，从而间接删除保留策略。
- 欠费边界：欠费时即使对象处于保留期内，仍会按欠费停服规则删除数据；不要把 WORM 当作欠费场景的唯一数据安全兜底。[欠费说明](https://help.aliyun.com/zh/oss/overdue-payments)

[Bucket 级别保留策略](https://help.aliyun.com/zh/oss/user-guide/oss-retention-policies)

## 生效条件与后续操作

- 新建后策略处于 `InProgress`（待锁定）状态，有效期 24 小时；期间 Bucket 数据已受保护。超过 24 小时未提交锁定的策略自动失效。
- 未提交锁定时，Bucket 拥有者或授权用户可以删除该策略；发现目标桶或保留天数配置错误，应趁未锁定且桶内没有处于保护周期内的对象时删除后按正确值重建，而不是原地修改。
- 待锁定 24 小时内，OSS 控制台可编辑保留周期；但这属于产品侧操作，不等于 ROS 资源的 `RetentionPeriodInDays` 支持原地更新。模板已部署后确需调整，先按产品侧流程处理，再评估是否重建资源。
- 提交锁定后，除按产品流程延长保留期外，策略不可修改或删除；保留期内对象不可删除、不可修改，保留期只能延长，不能缩短。
- 创建、锁定、延长与删除未锁定策略分别需要 `oss:InitiateBucketWorm`、`oss:CompleteBucketWorm`、`oss:ExtendBucketWorm` 与 `oss:AbortBucketWorm` 权限，授权不足会导致产品侧调用失败。
- `ALIYUN::OSS::BucketWorm` schema 仅定义创建输入与返回属性，未提供锁定、延长、删除等后续状态属性；这些操作属于 OSS 产品侧管理，不要当作 ROS 资源的原地属性更新。

[Bucket 级别保留策略](https://help.aliyun.com/zh/oss/user-guide/oss-retention-policies) · [InitiateBucketWorm API](https://help.aliyun.com/zh/oss/developer-reference/initiate-bucket-worm) · [CompleteBucketWorm API](https://help.aliyun.com/zh/oss/developer-reference/complete-bucket-worm) · [ExtendBucketWorm API](https://help.aliyun.com/zh/oss/developer-reference/extend-bucket-worm) · [AbortBucketWorm API](https://help.aliyun.com/zh/oss/developer-reference/abort-bucket-worm)

## 输出与栈内引用

`Fn::GetAtt` 可获取 `WormId`（保留策略 ID）、`ExpirationDate`（保留策略过期时间）、`CreateTime`（资源创建时间）与 `RetentionPeriodInDays`（保留天数）。下游需要策略标识或到期时间时引用具体返回属性，不要用 `Ref` 引用资源自身替代。创建与查询资源返回属性不同：`ALIYUN::OSS::BucketWorm` 返回策略标识与时间；`DATASOURCE::OSS::Bucket` 返回既有 Bucket 名称、端点、地域与存储类型等。按对应 schema 核对属性名，不要跨资源套用。

[BucketWorm schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketworm) · [数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)

## 易错边界

- 属性名混淆：目标桶属性是 `Bucket` 而非 `BucketName`，从其他资源模板复制属性名会导致模板与 schema 不符。
- 部署后误判可调整：ROS 层面 `Bucket` 与 `RetentionPeriodInDays` 均不允许更新；产品层面锁定后保留期仅可延长、不能缩短，策略本身不可删除。
- 天数越界：`RetentionPeriodInDays` 须在 1~25567 内。
- 互斥与前置状态：同一 Bucket 不支持同时开启 BucketWorm 与 ObjectWorm，也不支持同时开启 OSS-HDFS 与保留策略；版本控制处于暂停状态时无法设置保留策略。
- 锁定时点：超过 24 小时未提交锁定的策略自动失效；长期合规需求要明确锁定与延长流程。
- 删除受阻：保护期内对象存在时无法删除保留策略或 Bucket，删栈与数据清理方案要先确认保护期。
