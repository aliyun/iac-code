# 阿里云 OSS 对象存储指南

## 产品用途

阿里云对象存储 OSS（Object Storage Service）是海量、安全、低成本、高可靠的云存储服务，官方标称提供 12 个 9 的数据持久性和 99.995% 的数据可用性。Bucket 是顶层存储容器，对象按完整键名存放，适合网站与应用静态资源、媒体分发、备份归档、数据共享与大数据分析等场景。[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)

## 核心选型

- 存储档位：频繁访问的热数据选 Standard；月均访问 1~2 次的备份、日志等温数据选 IA（实时访问，但按取回量计费）；极少读取的归档与合规数据选 Archive 或 ColdArchive，读取前需解冻或开启直读。最低存储天数、最小计量单位、解冻时长与默认值影响成本和恢复目标，见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。[存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/)
- 冗余取舍：LRS 本地冗余的冗余范围在同一可用区；ZRS 同城冗余把数据冗余到同地域多个可用区，适合可用性要求更高的数据。冷归档类档位存在冗余兼容性限制，默认值与档位组合约束见上述专题。
- 生产 Bucket 保持 `private`，用 RAM 身份、角色或签名 URL 授权。OSS 创建界面默认启用公共访问阻断，ROS 的 `BlockPublicAccess` 属性默认值为 `false`，生产模板应显式启用并核对实际生效范围。确需匿名读取时，先核对账号、Bucket 和接入点的阻断设置，见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。[Bucket ACL](https://help.aliyun.com/zh/oss/user-guide/oss-bucket-acl) · [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- ACL 分级、授权方式与防盗链的配置决策见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)；应用身份、授权语法与直传/挂载接入见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## ROS 资源选择

- 同栈创建：`ALIYUN::OSS::Bucket` 管理 Bucket 本体与配置（存储类型、冗余、版本控制、加密、生命周期等）。`BucketName` 必填且在 OSS 范围内全局唯一，建议由调用方参数提供；命名规则、输出属性以及不可逆开关与删除行为见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 复用已有 Bucket：`DATASOURCE::OSS::Bucket` 按名称查询既有 Bucket，只读取信息、不接管已有配置，输出端点、地域、存储类型等供应用配置或跨资源连接；完整输出清单与 `RefreshOptions` 刷新策略见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)
- 既有生产 Bucket 纳管：符合条件时用 ROS 资源导入接管同一个物理 Bucket。仅管理部分配置时评估日志转存、公共访问阻断、合规保留等独立资源。因跨地域等原因必须更换物理 Bucket 时，再规划数据搬迁。见 [既有存储空间配置迁移与数据保护](knowledge://clouds/aliyun/products/oss/bucket-configuration-migration-and-data-protection.md)。
- 独立日志转存：栈中已由 `ALIYUN::OSS::Bucket` 管理的业务 Bucket 需要按前缀转存访问日志，且需保持 Bucket 既有属性不变时，使用 `ALIYUN::OSS::BucketLogging`；`Bucket` 与 `TargetBucket` 必填，源 Bucket 不允许更新。迁移保护、可更新项与输出引用见 [日志转存迁移与既有 Bucket 保护](knowledge://clouds/aliyun/products/oss/bucket-logging-migration.md)。[BucketLogging schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)
- 公共访问阻断：与 Bucket 同栈管理时，可直接使用 `ALIYUN::OSS::Bucket` 的 `BlockPublicAccess` 属性；需要把目标 Bucket 的公共 Bucket Policy 与公共 ACL 阻断作为独立资源声明或单独引用时，使用 `ALIYUN::OSS::BucketPublicAccessBlock`。必填属性、输出与阻断和公共 ACL 的关系见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。[BucketPublicAccessBlock schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketpublicaccessblock)
- 目录预建：应用需要在指定 Bucket 内按日期、业务或环境前缀预建一级或多级目录时，使用 `ALIYUN::OSS::Directory`；`BucketName` 与 `DirectoryName` 必填且不允许更新，先判定目录名合法，再确定默认 `false` 的 `DeletionForce` 删除策略。命名、依赖与输出引用见 [OSS 目录规划与删除策略](knowledge://clouds/aliyun/products/oss/directory-planning-and-deletion.md)。[Directory schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory)
- 合规保留策略：审计或合规数据需要在 Bucket 上新建 WORM 保留策略并固定对象保留天数时，使用 `ALIYUN::OSS::BucketWorm`；`Bucket` 与 `RetentionPeriodInDays` 均必填且不允许更新，天数范围 1~25567，目标桶与保留天数须创建前定妥，部署后不能原地调整。属性命名、依赖边界、待锁定与锁定后的调整、输出引用见 [Bucket 合规保留策略](knowledge://clouds/aliyun/products/oss/bucket-worm-compliance-retention.md)。[BucketWorm schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketworm)

## 易错边界

- 创建前定案：桶名全局唯一与命名规则、是否启用 OSS-HDFS（不可逆）、删栈时是否清理桶内对象，见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。
- 成本边界：最低存储时长、最小计量与提前删除/转储的补偿计费，连同生命周期规则一起评估，见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。
- 公开边界：阻断开关与公共 ACL 的冲突、防盗链不能替代身份授权，见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。

## 相关知识

- [OSS 资源包估价](knowledge://clouds/aliyun/products/oss/resource-plans.md)：存储包和外网下行包的地域、额度周期与购买期限。
- [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)：应用读写身份、Endpoint 与对象路径映射、直传与挂载初始化。
- 验证 ossfs / ossfs2 是否挂载成功、写入是否到达目标 Bucket，见[挂载检查与远端验证](knowledge://clouds/aliyun/products/oss/ossfs-verification.md)。
- [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)：创建与查询的选择、命名规则、两端输出属性与不可逆开关。
- [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)：ACL 分级、阻止公共访问、RAM 授权与防盗链。
- [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)：存储档位计量与解冻、版本控制、服务端加密、跨区域复制、生命周期与日志。
- [静态网站托管与内容分发](knowledge://clouds/aliyun/products/oss/static-website-cdn.md)：默认首页与 404、自定义域名、CDN 组合。
- [CDN 多源站、条件回源与私有 OSS 鉴权](knowledge://clouds/aliyun/products/cdn/origins.md)：区分源站分流、回源鉴权与访问鉴权，按 ROS 资源组合实现完整链路。
