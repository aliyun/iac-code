# OSS 目录规划与删除策略

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

- 应用按日期、业务或环境前缀分层存放上传文件，需要在指定 Bucket 内预建一级或多级目录时，使用 `ALIYUN::OSS::Directory`。该资源用于为指定 Bucket 新建目录；`/` 用于分割路径，可在一次声明中创建多级子目录。[Directory schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory)
- OSS 对象由 Bucket 内唯一的键名（Key）标识，没有传统文件系统的目录层级。Directory 用于按前缀组织对象路径；应用上传、访问 URL 与对象键仍要按完整 Key 核对，见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。若应用已经用对象键前缀组织数据且不需要 ROS 管理目录资源，可不预建目录，直接把前缀写入对象键。[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)

## 创建前定案：依赖与不可更新项

- `BucketName`（string，必填，不允许更新）：目标 Bucket 名称。目录依附于指定 Bucket，目标 Bucket 必须已存在；同栈新建时可用 `ALIYUN::OSS::Bucket` 的 `Name` 输出提供，复用已有 Bucket 时先核实名称，或通过 `DATASOURCE::OSS::Bucket` 查询后引用其 `Name`。创建与查询的选择见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。
- `DirectoryName`（string，必填，不允许更新）：目录名称，可含 `/` 分隔的子目录路径。归属 Bucket 与目录路径应在参数阶段一次定案；确需换目标桶或改路径时，另建 Directory 资源或调整应用的对象键前缀，不要把这两个字段当作可原地更新的参数。
- 官方列出的 Directory 属性中仅 `DeletionForce` 允许更新；完整属性定义以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory) 为准，本文只保留会改变选型、命名校验、依赖或删除结果的条目。

## 目录命名判断

创建前逐项检查，未通过任意一项即判为不合法：

- 字符：使用符合要求的 UTF-8 字符，不得包含表情符。
- 长度：总长度控制在 1~254 个字符，空名称同样不合法。
- 开头：不得以 `/` 或反斜杠 `\` 开头。
- 分隔：`/` 只用于分割路径，不得出现连续的 `/`。
- 子目录名：不得出现名为 `..` 的子目录。

常见不合法形态可逐一判定：`/logs` 以 `/` 开头；`\logs` 以反斜杠开头；`logs//2026` 出现连续 `/`；`logs/../2026` 含名为 `..` 的子目录；包含表情符或超过 254 个字符也不合法。`uploads/2026/12`、`business-a/uploads` 是常见合法形态，仅是示例而非完整枚举。官方摘录未给出完整字符白名单，除已核实限制外不要自行构造校验白名单；完整命名规范以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory) 为准。

传给应用作为对象前缀时，核对目录名与应用的 URL、对象键拼接规则，避免重复或遗漏分隔符；路径映射见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## 删除策略

- `DeletionForce`（boolean，可选，允许更新）：默认 `false`，不强制删除目录中的相对对象；设为 `true` 时强制删除目录中的相对对象。没有明确数据清理要求时保持默认值；仅当确认目录内相对对象应随清理方案一起删除，且备份、保留期与业务方接受度已核对时才设为 `true`。
- `ALIYUN::OSS::Bucket` 也有同名 `DeletionForce`，默认同样为 `false`，但作用范围不同：Bucket 端作用于桶内对象，Directory 端作用于该目录中的相对对象；按目标资源分别设置，见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)。

## 输出引用

- `Fn::GetAtt` 可返回 `BucketName` 与 `DirectoryName`，用于栈输出或跨资源引用，避免重复手写目录名；`DirectoryName` 可作为应用配置中的目录前缀来源。
- 官方列出的可用输出属性为这两项，不包含目录内对象信息。不要把 `ALIYUN::OSS::Bucket` 的 `Name`、`DomainName` 等输出套用到 Directory 上，也不要用 Directory 输出推断 Endpoint 或访问权限；地址与访问控制仍从 Bucket 侧资源或专题获取，见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md) 与 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。

## 易错边界

- 先判名称再定删除策略：以 `/` 或 `\` 开头、连续 `/`、名为 `..` 的子目录、表情符、空名称或超长名称，都应在提交前逐一拦截，不要等创建失败后才回查。
- `BucketName` 与 `DirectoryName` 不允许更新，路径规划错误不能靠更新既有资源原地修正。
- `DeletionForce=true` 是破坏性选择，会强制删除目录中的相对对象；默认保持 `false`，仅在明确的数据清理方案中开启。
- Directory 只负责目录创建；Bucket 的访问控制、加密、生命周期等配置仍按 Bucket 资源或相应专题选择，见 [Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md) 与 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。
