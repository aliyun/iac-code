# 阿里云 OSS 对象存储指南

## 产品用途

阿里云对象存储 OSS（Object Storage Service）是海量、安全、低成本、高可靠的云存储服务，官方标称提供 12 个 9 的数据持久性和 99.995% 的数据可用性。Bucket 是顶层存储容器，对象按完整键名存放，适合网站与应用静态资源、媒体分发、备份归档、数据共享与大数据分析等场景。[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)

## 核心选型

### 存储类型与冗余

| 存储类型 | 访问特征 | 最低存储时间 / 最小计量 | 典型用途 |
|---|---|---|---|
| Standard | 频繁访问，实时访问 | 无 | 热数据、网站图片与音视频 |
| IA | 平均每月 1~2 次，实时访问但收取取回费用 | 30 天 / 64 KB | 备份、日志等温数据 |
| Archive | 极少访问，需解冻约 1 分钟或开启直读 | 60 天 / 64 KB | 长期归档 |
| ColdArchive | 极少访问，需解冻后读取 | 180 天 / 64 KB | 合规存档、超长期冷数据 |

- 热数据选 Standard，备份与日志选 IA，归档数据按读取频率与合规要求选 Archive 或 ColdArchive；归档类读取前确认解冻方式与时长。
- OSS 产品侧另有 Deep Cold Archive 等类型；ROS `ALIYUN::OSS::Bucket` 的 `StorageClass` 默认 Standard，完整取值以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准，类型对比见[存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/)。
- `RedundancyType` 默认 LRS（本地冗余，冗余范围在同一可用区）；ZRS（同城冗余）将数据冗余到同地域多个可用区，适合对可用性要求更高的数据。冷归档、深度冷归档仅支持本地冗余。[存储类型介绍](https://help.aliyun.com/zh/oss/user-guide/overview-53/) · [数据保护概述](https://help.aliyun.com/zh/oss/user-guide/data-protection-overview)
- 转储、到期删除与版本控制的组合见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。

### 访问基线

- 新建 Bucket 默认 private 访问，且创建时默认开启“阻止公共访问”，此时 Bucket ACL 只能保持 private；设置 public-read 或 public-read-write 前必须先关闭阻断。生产数据保持 private，用 RAM 身份、角色或签名 URL 授权。[Bucket ACL](https://help.aliyun.com/zh/oss/user-guide/oss-bucket-acl)
- 只有确需匿名读取的公开资源才使用公共读；公开静态网站托管同时需要公共读与关闭阻断，见 [静态网站托管与内容分发](knowledge://clouds/aliyun/products/oss/static-website-cdn.md)。
- ACL 分级、阻断资源与防盗链的配置决策见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)；应用身份、授权语法与直传/挂载接入见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## ROS 资源选择

### 同栈创建还是复用已有 Bucket

- 同栈创建：使用 `ALIYUN::OSS::Bucket` 管理 Bucket 本体与配置。`BucketName` 必填且在 OSS 范围内全局唯一，建议由调用方参数提供；名称与内外网访问地址的下游绑定见 [存储空间访问地址与刷新策略的下游绑定条件](knowledge://clouds/aliyun/products/oss/bucket-endpoint-refresh-binding.md)。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 复用已有 Bucket：使用 `DATASOURCE::OSS::Bucket` 按名称查询既有 Bucket，只读获取应用配置或跨资源连接所需信息，不接管已有配置；地址字段、来源输出与 `RefreshOptions` 取值见 [存储空间访问地址与刷新策略的下游绑定条件](knowledge://clouds/aliyun/products/oss/bucket-endpoint-refresh-binding.md)。[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)
- 栈内预建上传路径时，先确定目标 Bucket（同栈 `ALIYUN::OSS::Bucket` 或已核实的既有桶），再使用 `ALIYUN::OSS::Directory` 新建目录。`BucketName` 与 `DirectoryName` 必填且不允许更新，`DeletionForce` 默认 false 且允许更新。命名自查、输入绑定与删栈前对象处置见 [目录常见故障与配置排查](knowledge://clouds/aliyun/products/oss/directory-troubleshooting.md)。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory)
- 为已上线、按名称引用的 Bucket 补开访问日志：无需重建业务桶或接管 Bucket 配置，使用独立资源 `ALIYUN::OSS::BucketLogging` 把访问日志集中存入独立日志桶；源 `Bucket` 必填且不允许原地更新，目标桶、日志前缀与授权角色的更新边界见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)
- 公共访问阻断可作为独立资源 `ALIYUN::OSS::BucketPublicAccessBlock` 管理；与 Bucket 同栈管理时，也可直接使用 `ALIYUN::OSS::Bucket` 的 `BlockPublicAccess` 属性，选型见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。[BucketPublicAccessBlock](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketpublicaccessblock) · [Bucket](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)

## 关键约束与易错边界

- Bucket 名称在 OSS 范围内全局唯一，只能包含小写字母、数字和短划线（-），以小写字母或数字开头和结尾，长度 3~63 字符。[Bucket 命名规则](https://help.aliyun.com/zh/oss/user-guide/bucket-naming-conventions)
- `EnableOssHdfsService` 一旦启用无法再次关闭，仅在确认需要 OSS-HDFS 时开启。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 删除栈时 `DeletionForce` 默认 false，不强制删除 Bucket 内对象；需要连桶内数据一起清理时才显式开启，删除含数据的 Bucket 前先确认清理策略。[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 低频、归档、冷归档有最低存储时长与最小计量单位，不足时长删除或再次转储会产生补偿费用。[生命周期概述](https://help.aliyun.com/zh/oss/user-guide/overview-54/)

## 专题导航

- [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)：应用读写身份、Endpoint 与对象路径映射、直传与挂载初始化。
- [存储空间访问地址与刷新策略的下游绑定条件](knowledge://clouds/aliyun/products/oss/bucket-endpoint-refresh-binding.md)：按访问主体选择内外网地址，匹配新建与查询来源的输出字段，确定 `RefreshOptions` 取值并在变更预览中核对下游引用。
- [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)：ACL 分级、阻止公共访问、RAM 授权与防盗链。
- [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)：版本控制、服务端加密、跨区域复制、生命周期，以及独立 `ALIYUN::OSS::BucketLogging` 的访问日志转存选型、更新边界与输出引用。
- [目录常见故障与配置排查](knowledge://clouds/aliyun/products/oss/directory-troubleshooting.md)：目录命名自查、Bucket 与目录绑定、输出引用和强制删除决策。
- [静态网站托管与内容分发](knowledge://clouds/aliyun/products/oss/static-website-cdn.md)：默认首页与 404、自定义域名、CDN 组合。
- [CDN 多源站、条件回源与私有 OSS 鉴权](knowledge://clouds/aliyun/products/cdn/origins.md)：源站分流、回源鉴权与访问鉴权组合。
