# 视频点播 VOD

阿里云视频点播（ApsaraVideo VOD）是集音视频上传、自动化转码处理、媒体资源管理、分发加速于一体的全链路音视频点播服务，用于搭建安全、弹性、高可定制的点播平台与应用（[什么是视频点播](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)）。存储是点播媒资的落点：媒体上传、转码产物和分发都依托已接入点播的存储；云剪辑工程（在线编辑项目）由栈创建并维护标题、名称与时间线。在 ROS 模板中，VOD 侧常编排存储管理与云剪辑工程；转码、分发域名、媒资接口等其他能力以[点播产品文档](https://help.aliyun.com/zh/vod/)为准。

## 核心选型

- **先判断产品边界，再选 VOD 存储资源**：业务只需要对象存储能力时直接使用 OSS，媒资已在 OSS 不等于需要接入点播；需要实时推流和观看时选择视频直播；只有需要以上传、转码、媒资管理、分发播放为链路的点播内容库时，才选择点播存储（[什么是视频点播](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)）。场景对照与「产品选型条件、接入前提」的区别见[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。
- **由栈创建或调整云剪辑工程**（标题、名称或时间线需进模板，下游需引用工程标识）→ 资源 `ALIYUN::VOD::EditingProject`：`Title` 必填，`EditingProjectName`、`Timeline` 可选，三者均允许更新，已上线工程按原地更新规划、不套用存储接入替换流程；`EditingProjectId` 等返回属性供 `Fn::GetAtt` 引用。详见[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)。
- **只读批量查询已有云剪辑工程**（工程由控制台或其他栈创建，本栈只读工程标识与状态供 `Outputs` 与下游使用）→ 数据源 `DATASOURCE::VOD::EditingProjects`：无必填输入，`Title` 可选过滤，`RefreshOptions` 默认 `Never`，返回工程 ID 列表与详情列表；标题不是稳定标识，同栈新建工程直接引用其返回属性。见[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)。
- **只读取一个已接入存储**（分组 ID、存储使用率、ACL、是否默认上传等，供 `Outputs` 或下游资源引用）→ 数据源 `DATASOURCE::VOD::Storage`，按存储标识查询单个已存在存储，只读，不创建也不修改。输入、依赖、刷新策略与返回属性见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- **一次核对多个已接入存储**（迁移期核对新旧接入是否并存、默认上传归属，或按资源组筛选）→ 数据源 `DATASOURCE::VOD::Storages`，无必填输入，可选 `ResourceGroupId` 过滤；列表项不含 `StorageAcl`，需要 ACL 时改用单存储数据源。适用条件与返回语义见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- **把已有 OSS 自有 Bucket 纳入点播管理**（已确定使用点播，媒资在自有 Bucket 或需要 OSS 高级功能，且希望由点播统一处理与分发）→ 资源 `ALIYUN::VOD::Storage`，必填 `StorageLocation` 与 `StorageType`，有同地域、标准存储、MPS 绑定等前提。点播托管的系统 Bucket 在控制台启用，不经本资源接入，两种存储的成本与运维取舍见[选型专题](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。接入前提、`StorageType` 取值与来源判断见[接入自有 OSS Bucket 作为点播存储](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)；变更已接入地址/类型的迁移与既有资源保护见[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- **同一模板先接入再查询** → 数据源的 `StorageLocation` 用 `Fn::GetAtt` 取新建存储资源的 `StorageLocation` 返回属性，既传值又形成隐式依赖；查询值不含资源引用时才需要显式 `DependsOn`。仅接入而不查询时，`ALIYUN::VOD::Storage` 自身返回属性已含 `GroupId` 等，多数输出场景无需再加数据源。片段与规则见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 会改变设计的约束

- 数据源的前提是目标存储已在云端存在且属于当前账号与地域；前提不满足的失败发生在部署阶段，离线 validate 通过不代表云端查询成功，也不代表权限、部署或运行时健康已验证。排查顺序见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- 接入资源与数据源的属性集不可混用，同名 `StorageLocation` 语义有差异（接入侧是存储地址，数据源侧是待查询存储 ID）；具体判断见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- 更新行为不同：数据源属性允许更新但栈更新默认不重查（`RefreshOptions` 默认 `Never`，需最新查询值才显式 `Always`）；接入侧 `StorageLocation`、`StorageType` 不可更新，变更走默认关闭、须显式开启的替换更新，按删旧建新规划。详见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)与[配置迁移与既有资源保护](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- 接入侧 `StorageType` 必填且不可更新：自有 OSS Bucket 接入场景经资源定义与 `DescribeVodStorageData` 核实填 `OSS`，官方未列 `AllowedValues`，不当白名单。取值判断与生效条件见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。
- 本页约束仅适用于上述 VOD 资源；修改既有模板时不得据此删改其他资源。

## 按任务取用专题

- 创建、更新云剪辑工程或迁移工程配置：只需[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)，不必读存储接入与迁移专题。
- 只读批量查询已有云剪辑工程、区分标题与工程 ID、空结果/失败/刷新时点：[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)。
- 补全或核对单个只读查询，或一次列举多个存储、按资源组筛选：只需[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)，不必读接入与迁移专题。
- 新增接入自有 Bucket、判断 `StorageType`：[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。
- 变更已接入存储的地址/类型、迁移既有接入：[迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- 尚未确定是否该用点播：[选型专题](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。
- 各资源的用途、依赖与边界见本入口与上述专题。

## 查证顺序与资料获取

- 字段、必填性、允许更新与返回属性先用本页或专题已核实结论；有缺口或冲突才查官方资源页或 `GetResourceType` schema。只读查询、接入与云剪辑工程资源的属性集分别核对，不用另一资源输入或输出补位。
- 文中 URL 只记录出处，结论可离线直接使用；官方资料未给出的取值标为待核对，不猜枚举。

## 共享规范与导航

- 资源引用、`DependsOn`、条件部署、常用函数与 Outputs 约定等跨产品规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；`AssociationProperty` 等参数元数据见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品导航见[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。
- 官方操作资料：[点播存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)。
