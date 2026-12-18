# Bucket 创建与查询

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

方案需要 OSS Bucket 时先选择资源形态：同栈新建并管理其配置，还是按名称查询复用已有 Bucket。两种资源的必填输入、输出属性和生命周期行为不同，不能混用。存储档位与多可用区取舍见主入口；计量下限与生命周期见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。

## 同栈创建：ALIYUN::OSS::Bucket

- 管理 Bucket 本体与配置。`BucketName`（string，必填）：Bucket 名称，在 OSS 范围内全局唯一，建议由调用方参数提供；写死名称容易与既有 Bucket 冲突。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 命名规则：只能包含小写字母、数字和短划线（-），以小写字母或数字开头和结尾，长度 3~63 字符。[Bucket 命名规则](https://help.aliyun.com/zh/oss/user-guide/bucket-naming-conventions)
- 可用输出属性：`Name`、`DomainName`、`InternalDomainName`、`Arn`，供同栈资源引用桶名、外网/内网域名与资源标识；应用配置中的端点与对象路径映射见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 访问控制、加密、生命周期、日志等配置也在该资源属性中声明；相应决策见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md) 与 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)，完整属性以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) 为准，不从摘录推断完整约束。
- `EnableOssHdfsService`（boolean，可选）：是否启用 OSS-HDFS 服务；一旦启用无法再次关闭，仅在方案确认需要 OSS-HDFS 时开启。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- `DeletionForce`（boolean，可选）：默认 false，删除栈时不强制删除 Bucket 内对象；需要连桶内数据一起清理时才显式开启。删除含数据的 Bucket 前先确认清理策略。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)

## 复用已有：DATASOURCE::OSS::Bucket

- `BucketName`（string，必填）：按名称查询既有 Bucket，命名约定与创建端一致，完整定义以[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket) 为准。数据源只读取信息，不创建、不修改、不接管已有配置，适合把既有存储接入新栈；已有桶的配置变更仍走其原有管理渠道。
- 可用输出属性：`Name`、`CreateTime`、`ExtranetEndpoint`、`IntranetEndpoint`、`Location`、`Owner`、`StorageClass`，用于应用配置或跨资源连接。与创建端的差异：查询端提供外网/内网 Endpoint 与地域 `Location`，创建端提供 `DomainName` / `InternalDomainName` 域名，按下游需要选用。[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)
- `RefreshOptions`（string，可选）：栈更新时数据源的刷新策略，取值 `Always` / `Never`。`Never` 表示不刷新数据源查询结果；`Always` 表示栈更新时重新查询。按是否需要在栈更新时同步既有 Bucket 的变化选择，完整语义与默认值以[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket) 为准。

## OSS Tables 表存储空间（ALIYUN::OSS::TableBucket）

先用 ROS `GetResourceType` 核对目标地域的 `Attributes`。`Fn::GetAtt` 只能引用该资源已声明的属性。普通 Bucket 数据源的 `Owner`、`CreateTime`、`ExtranetEndpoint` 不能直接套用。若支持 `OwnerAccountId`、`TableBucketName` 等，可直接输出对应值。

查询 TableBucket 详情（如创建时间、表存储空间 ID）用 [GetTableBucket](https://help.aliyun.com/zh/oss/developer-reference/gettablebucket)。将已有表存储空间的完整 ARN（可取自栈输出的 `Arn`）赋给 `TABLE_BUCKET_ARN`，不要传桶名或模板里的逻辑 ID。

TableBucket 查询命令为 `ossutil tables-api get-table-bucket --table-bucket-arn "$TABLE_BUCKET_ARN"`。[OSS Tables 命令说明](https://help.aliyun.com/zh/oss/developer-reference/get-table-bucket)

若本机没有 `tables-api` 命令组，先核对 ossutil 版本或改用支持 OSS Tables 的 SDK，不能换用普通 OSS 的 `api` 命令组。

## 易错边界

- 桶名全局唯一，重名会导致创建失败；复用已有桶时用数据源查询，不要在栈内重复声明同名 Bucket。
- `EnableOssHdfsService` 的开启不可逆，误开后无法通过更新栈回退；把它当作创建前决策而不是可调整参数，不要为“预留能力”默认开启。
- `DeletionForce` 开启后删栈会连桶内对象一起清理，属于数据丢失风险点；默认保持 false，仅在明确的数据清理方案中开启。
- 数据源不管理配置：期望通过 `DATASOURCE::OSS::Bucket` 修改既有 Bucket 属性不会生效。查询端输出反映查询时点的状态；已有桶在栈外被修改后，输出是否更新取决于 `RefreshOptions` 的刷新策略。
