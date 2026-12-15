# 既有存储空间配置迁移与数据保护

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

已有生产 Bucket 需要改由 ROS 管理时，先确认当前归属、已有配置和目标地域。符合条件时，将同一物理 Bucket 作为 `ALIYUN::OSS::Bucket` 导入目标栈，保留桶名和数据。`DATASOURCE::OSS::Bucket` 用于只读查询。确需更换物理 Bucket 时，再走建桶、搬迁和切换。[支持资源导入的类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import) · [数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)

创建方案需明确地域、访问权限、存储类型等基线；数据可通过 OSS API、SDK 或 OSS 迁移工具移入移出。是否新建 Bucket 取决于管理边界，而不是为了套用一份完整模板就重建生产桶。[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)

## 配置项到管理入口的决策

按本次要管理的配置逐项选择入口，同一配置只保留一个声明渠道。独立资源只管理目标 Bucket 上的对应配置，不创建或接管 Bucket 本体，也不要求改写既有 `ALIYUN::OSS::Bucket` 资源声明。

| 配置或目标 | 管理入口 | 依赖与保护边界 |
|---|---|---|
| 只读盘点、获取 Endpoint 或跨资源连接 | `DATASOURCE::OSS::Bucket` 按 `BucketName` 查询 | 不创建、不修改、不接管配置；既有配置仍走原管理渠道，不能用查询结果证明配置已由模板管理。 |
| 迁移访问日志转存 | `ALIYUN::OSS::BucketLogging` 独立声明源 Bucket 到目标日志 Bucket 的转存关系 | 源桶、目标日志桶及所需授权先就绪；只管理日志关系，不要再以 Bucket 的 `LoggingConfiguration` 重复管理同一配置。详见 [日志转存迁移与既有 Bucket 保护](knowledge://clouds/aliyun/products/oss/bucket-logging-migration.md)。 |
| 独立管理公共访问阻断 | `ALIYUN::OSS::BucketPublicAccessBlock` 绑定目标 `Bucket` | 变更前核对公共 ACL、Bucket Policy 与业务公开需求，不为追求模板一致而放开生产数据；同栈新桶也可由 Bucket 的 `BlockPublicAccess` 管理，但同一配置只选一个入口。详见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md)。 |
| 新建合规保留策略 | `ALIYUN::OSS::BucketWorm` 绑定已有或同栈目标 Bucket | 新建 WORM 策略，不接管既有策略或 Bucket 本体；先核对版本控制、OSS-HDFS 互斥及策略锁定状态，不把新建策略当成既有策略的导入。详见 [Bucket 合规保留策略](knowledge://clouds/aliyun/products/oss/bucket-worm-compliance-retention.md)。 |
| 调整访问权限、加密、生命周期、版本控制等 Bucket 本体属性 | 沿用原管理渠道，或先导入目标 ROS 栈，再单独评估配置变更 | 新增数据源和独立资源只处理各自职责。导入前保持 `AccessControl`、`ServerSideEncryptionConfiguration`、`LifecycleConfiguration`、`VersioningConfiguration` 等声明与现状一致。配置决策见 [Bucket 访问控制](knowledge://clouds/aliyun/products/oss/bucket-access-control.md) 与 [数据保护与生命周期](knowledge://clouds/aliyun/products/oss/data-protection-lifecycle.md)。 |
| 统一纳管存量 Bucket | 用 `ALIYUN::OSS::Bucket` 声明资源并执行导入更改集 | 保留同一物理 Bucket。核对已被其他栈管理的情况、导入标识符和 `DeletionPolicy: Retain`，导入后执行偏差检测。 |
| 跨地域等原因确需更换物理 Bucket | 创建新的 `ALIYUN::OSS::Bucket`，按需叠加独立资源 | 使用新的全局唯一名称，明确地域、访问权限、存储类型等目标基线。完成数据搬迁、核对和应用切换前，源生产桶保持可用。 |

资源输入名、必填条件、可更新性、替换行为及输出属性须逐项以官方 schema 为准，不从其他 OSS 资源套用，也不因某一属性允许更新就推断整个 Bucket 可原地迁移。创建与只读查询支持的返回属性不同，下游 `Fn::GetAtt` 只使用所选资源支持的属性。属性细节与官方示例见 [Bucket](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)、[BucketLogging](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketlogging)、[BucketPublicAccessBlock](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketpublicaccessblock)、[BucketWorm](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucketworm) 和 [DATASOURCE::OSS::Bucket](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket) 的资源定义。

## 同名新建不等于纳管

- `BucketName` 在 OSS 范围内全局唯一。把既有生产桶名称填入另一个栈的 `ALIYUN::OSS::Bucket` 并执行创建，是在请求创建同名 Bucket，可能因重名冲突而失败；换用其他名称成功后得到的是另一个新 Bucket，不会自动带入源桶数据或未声明的配置。[Bucket 创建与查询](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)
- `DATASOURCE::OSS::Bucket` 查询成功只能说明读取到了既有桶信息，不能证明模板已控制其访问权限、加密或生命周期等配置，也不能用该资源修改这些配置。[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)
- 不要为了改变管理渠道而删除旧栈、清空旧桶后同名重建。模板创建成功不等于数据已经迁移，删除旧栈也不是切换完成条件。

## 原地导入与偏差检测

1. 在目标地域盘点现有 Bucket 的标识与配置，确认它的管理归属。若旧栈已管理该 Bucket，先确认受支持的转移步骤和资源保留策略，避免两个栈同时控制同一对象。
2. 模板保留目标栈已有资源，对待导入的 `ALIYUN::OSS::Bucket` 填写与线上一致的属性，并在资源层设 `DeletionPolicy: Retain`。根据 ROS 返回的资源标识符指定实际 Bucket。
3. 预览导入更改集，只在待导入对象和操作范围符合预期时执行。导入完成后做偏差检测，核对物理桶、访问权限、加密和生命周期；拟修改的配置另走后续更改集。

[ROS 资源导入](https://help.aliyun.com/zh/ros/user-guide/overview-6) · [支持资源导入的类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)

## 确需新桶时的迁移切换核对清单

需要更换 Bucket 的地域、物理标识等不可原地满足的条件时，按顺序规划新 Bucket、数据搬迁与业务切换。

1. **盘点配置与引用**：从产品侧实际配置和原管理渠道记录源桶地域、存储类型、冗余、访问权限与公共访问阻断、加密及 KMS 依赖、版本控制、生命周期、日志转存、合规保留，以及所有使用旧桶名或 Endpoint 的下游。按上表为每项指定唯一管理渠道，确定目标桶名称与目标基线。
2. **建立目标桶**：在目标地域创建具有新 `BucketName` 的 `ALIYUN::OSS::Bucket`，核对实际地域、`StorageClass`、`AccessControl` 等设置；按需建立独立日志、阻断或合规策略，不与 Bucket 本体属性重复管理。此阶段不删除或清空源桶。
3. **搬迁数据并控制增量**：使用 OSS API、SDK 或适合场景的 OSS 迁移工具，按业务需要确认工具对对象版本、元数据等的支持范围。持续写入的源桶需安排停写窗口或增量同步，明确最后一致时点，不能仅以首轮复制完成作为切换依据，也不能假定工具会自动迁移所有 Bucket 配置。[数据移入移出说明](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)
4. **核对配置一致性**：切换前同时检查模板声明和云侧实际配置，至少覆盖地域、存储类型、冗余、访问权限、加密、版本控制、生命周期、日志与合规保留。`DATASOURCE::OSS::Bucket` 可返回 `Location`、`StorageClass`、Endpoint 等信息，但其返回清单不包含访问权限、加密和生命周期配置；这些项目须从产品侧实际配置或原管理渠道核对，不能用一次数据源查询替代完整验收。[创建与查询的输出边界](knowledge://clouds/aliyun/products/oss/bucket-create-and-query.md)
5. **核对数据与应用访问**：按迁移工具结果和业务要求核对对象数量、容量、Key、内容及必要元数据；业务依赖历史版本时单独核实版本数据的迁移范围，并确认最后增量已处理。用实际应用身份验证读写权限、Endpoint 与对象路径，再切换下游 Bucket、对象前缀和授权配置并观察业务结果。
6. **保留回退窗口**：切换验证和业务确认完成前保留源桶及其数据，不提前删除旧栈或清空源桶。确认不再需要回退后，再单独审批源桶清理；新桶运行正常并不自动证明旧桶可以删除。

## 删栈与清理的数据保护

- `ALIYUN::OSS::Bucket` 的 `DeletionForce` 默认 `false`，删栈时不强制清理桶内对象。迁移新桶保持该默认值；旧栈删除前也要核实现有值，不要为解决非空 Bucket 删除失败或急于释放名称而改成 `true`。[Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 默认不强制清理不等于完成备份、迁移或业务切换。任何源桶清理都应在数据核对、下游切换、回退窗口与保留要求确认后单独执行。
- 合规保留期内的对象可能阻止策略或 Bucket 删除；删栈前必须检查 WORM 状态与保留期，不能用 `DeletionForce` 替代合规判断，也不能把复制对象视为自动迁移合规状态。[Bucket 合规保留策略](knowledge://clouds/aliyun/products/oss/bucket-worm-compliance-retention.md)
