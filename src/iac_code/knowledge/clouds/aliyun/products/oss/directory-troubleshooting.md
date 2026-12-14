# OSS 目录常见故障与配置排查

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用与依赖

在 ROS 栈中为应用上传预建多级目录路径，或遇到目录创建报错、目录归属要调整、删栈前目录内已有对象时采用本专题。`ALIYUN::OSS::Directory` 用于为指定 Bucket 新建目录，不创建 Bucket 本体，也不是只读数据源；按名称查询既有 Bucket 的 Endpoint、地域等只读信息仍使用 `DATASOURCE::OSS::Bucket`。

先确定目标 Bucket：复用既有桶时绑定已核实的桶名；同栈创建桶时，用 `Fn::GetAtt` 读取 `ALIYUN::OSS::Bucket` 的 `Name`，并保持目录在 Bucket 就绪后创建。Bucket 选型、访问控制与生命周期仍按主入口及相关专题决策。

[ALIYUN::OSS::Directory schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory) · [DATASOURCE::OSS::Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)

## 输入绑定与更新边界

- `BucketName` 与 `DirectoryName` 必填且不允许更新，均为 String。`BucketName` 只绑定目标桶名或同栈 Bucket 的 `Name` 返回属性，并按 Bucket 命名规则核对；`DirectoryName` 只绑定本资源要创建的目录名，并按目录命名规范核对。不要把业务开关或另一资源输入当作其中一个绑定；`DeletionForce` 只表达删栈时对象处置，不能补齐必填绑定。
- 创建后不要试图通过原地修改这两个字段更换目录路径或所属桶。需要新路径或新桶时规划新的目录资源并核对变更预览，同时决定原目录内对象去留并同步下游引用。
- `DeletionForce` 可选且允许更新，作用范围是目录中的相对对象；Bucket 资源同名开关的作用范围与语义见 [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)。

## 目录名创建报错自查

创建目录报错时，先按官方目录命名规范逐项核对 `DirectoryName`，再检查 Bucket 是否存在、绑定是否正确：

- 总长度为 1~254 个 UTF-8 字符；空值或超长都先修正输入。
- 使用符合要求的 UTF-8 字符，不允许使用表情符。
- `/` 用于分割路径，可快速创建子目录；但目录名不得以 `/` 或 `\` 开头，也不得出现连续的 `/`。
- 路径中不得出现名为 `..` 的子目录。常见无效形态包括 `/uploads`、`uploads//2026`、`uploads/../release` 或包含表情符的名称。
- 斜杠只表达目录层级；Bucket 名、访问域名或 Endpoint 不拼入 `DirectoryName`，桶归属始终由 `BucketName` 单独表达。

修正后回读实际值、引用来源与报错信息，再执行创建或变更预览。完整语法、属性与可运行示例见[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory)；不要把摘录中的局部模式当作完整校验白名单。

## 删栈前对象处置

- `DeletionForce` 默认 `false`，不强制删除目录中的相对对象。不要把删栈默认理解为“自动清空目录内数据”。
- 确认目录内相对对象允许随栈删除时才设为 `true`；该取值会强制删除这些对象。关键数据、共享数据或仍被其他流程使用的对象不应开启，开启前核对目录前缀、对象清单、备份或迁移安排。
- 本页依据的官方资源摘录未说明 `false` 时非空目录删除的最终状态。既不要推断默认会清空对象，也不要推断必然删除失败；以具体错误、[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory) 和实际删除结果为准。
- 先修正命名与绑定等创建或配置问题，再决定对象处置。需要保留的对象先转移或导出，确认允许删除后再评估清理方式、剩余对象与存储成本；保留数据的转储、到期删除与生命周期见 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。

## 返回值与下游引用

`Fn::GetAtt` 返回 `BucketName` 与 `DirectoryName`。下游需要目录名时读取 `DirectoryName`，需要所属桶名时读取 `BucketName`，不要把资源自身引用当作目录名称返回值；需要既有 Bucket 的 Endpoint、地域等只读信息时使用 `DATASOURCE::OSS::Bucket`，不要混用两类返回属性。

应用上传仍使用完整对象键，目录资源只是预建路径。核对应用的对象前缀与目录路径是否一致，访问域名、对象前缀和 URL 前缀的映射见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)。

## 易错边界

- OSS 对象按完整键名存放，没有传统文件系统目录层级。预建目录用于组织上传路径，不改变应用拼接对象键的规则。
- 创建失败先完成命名自查，再按资源职责核对输入绑定与输出引用；未修正输入前不要反复重试。
- 路径调整涉及不可更新的必填字段和目录内对象去留，先做变更预览与数据处置决策，再执行栈更新。

[ALIYUN::OSS::Directory schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-directory)
