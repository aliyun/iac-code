# 视频点播 VOD

阿里云视频点播（ApsaraVideo VOD）是集音视频上传、自动化转码处理、媒体资源管理、分发加速于一体的全链路音视频点播服务，用于搭建安全、弹性、高可定制的点播平台与应用（[什么是视频点播](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)）。存储是媒资落点，上传、转码与分发依托已接入的存储；云剪辑工程可由栈创建维护，也可只读查询已有工程。转码、分发域名、媒资接口等其他能力见[点播产品文档](https://help.aliyun.com/zh/vod/)。

## 核心选型

- **先判断产品边界，再选 VOD 存储资源**：只需对象存储能力用 OSS，媒资已在 OSS 不等于要接入点播；实时推流和观看用视频直播；需要上传、转码、媒资管理、分发播放链路的点播内容库才选点播存储。场景对照与「产品选型条件、接入前提」的区别见[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。
- **在线剪辑是可选的内容生产能力**：已确定使用点播后，先确认本次是否需要在线剪辑内容生产；官方概述列于广电传媒（广播电视、新闻机构等）。产品支持该能力、已接入存储或需转码分发，均不要求创建工程。未定是否建工程→[云剪辑工程产品选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-editing-project-selection.md)；已明确本栈创建或维护→用下一条。
- **工程由本栈创建或维护**（标题、名称或时间线进模板，下游引用工程标识）→ `ALIYUN::VOD::EditingProject`：创建云剪辑工程，`Title` 必填，`EditingProjectName`、`Timeline` 可选，三者均允许更新，已上线工程按原地更新规划、不套用存储接入替换流程；`EditingProjectId` 等返回属性供 `Fn::GetAtt` 引用。详见[云剪辑工程配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)与[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-editingproject)。
- **只读批量查询已有云剪辑工程**（工程由控制台或其他栈管理，本栈只读标识与状态供下游）→ `DATASOURCE::VOD::EditingProjects`：无必填输入，`Title` 可选过滤、非稳定标识，返回工程 ID 与详情列表；同栈新建工程直接引用其返回属性。切换查询目标、旧 ID/顺序核对与保留边界见[查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)。
- **只读取一个已接入存储**（分组 ID、使用率、ACL、是否默认上传等，供 `Outputs` 或下游引用）→ 数据源 `DATASOURCE::VOD::Storage`，按存储标识查询，只读，不创建也不修改。输入、依赖、刷新策略与返回属性见[存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- **一次核对多个已接入存储**（迁移期核对新旧接入并存与默认上传归属，或按资源组筛选）→ 数据源 `DATASOURCE::VOD::Storages`，无必填输入，可选 `ResourceGroupId` 过滤；列表项不含 `StorageAcl`，需要 ACL 时改用单存储数据源。适用条件与返回语义见[存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- **把已有 OSS 自有 Bucket 纳入点播管理**（已确定使用点播，媒资在自有 Bucket 或需要 OSS 高级功能）→ 资源 `ALIYUN::VOD::Storage`：必填 `StorageLocation` 与 `StorageType`，有同地域、标准存储、未绑定 MPS 等前提；点播托管的系统 Bucket 在控制台启用，不经本资源接入。取舍见[选型专题](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)，接入前提与 `StorageType` 取值见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)，变更地址/类型的迁移与既有资源保护见[迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- **同一模板先接入再查询** → 数据源的 `StorageLocation` 用 `Fn::GetAtt` 取新建存储资源的同名返回属性，既传值又形成隐式依赖；仅接入不查询时用接入资源自身返回属性即可。显式 `DependsOn` 的条件与片段见[存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 会改变设计的约束

- 数据源前提是目标存储已在云端存在且属当前账号与地域；前提不满足的失败发生在部署阶段，离线 validate 通过不代表云端查询、权限、部署或运行时健康已验证。排查顺序见[存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- 各资源属性集不可混用：同名 `StorageLocation` 接入侧是存储地址、数据源侧是待查询存储 ID；创建与只读查询的返回属性也按各自定义核对，不用另一资源补位。
- 更新行为不同：数据源属性允许更新但栈更新默认不重查（`RefreshOptions` 默认 `Never`，需最新查询值才显式 `Always`）；接入侧 `StorageLocation`、`StorageType` 不可更新，变更走默认关闭、须显式开启的替换更新，按删旧建新规划。
- 接入侧 `StorageType` 必填且不可更新：自有 OSS Bucket 接入场景经资源定义与 `DescribeVodStorageData` 核实填 `OSS`，官方未列 `AllowedValues`，不当白名单。取值判断与生效条件见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。
- 本页约束只适用于上述 VOD 资源，修改既有模板时不据此删改其他资源。

## 按操作取用专题

- **云剪辑工程**：是否需要工程未定 → [选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-editing-project-selection.md)；已明确由本栈创建、更新或迁移工程配置 → [配置迁移](knowledge://clouds/aliyun/products/vod/vod-editing-project-migration.md)，不必再读选型与存储专题；只读已有工程、切换查询目标、旧 ID/顺序核对、标题绑定与标题/工程 ID 区分、空结果与刷新时点 → [查询已有云剪辑工程](knowledge://clouds/aliyun/products/vod/vod-editing-projects-query.md)。
- **点播存储**：尚未确定是否该用点播 → [存储选型](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)；新增接入自有 Bucket、判断 `StorageType` → [接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)，不必读查询与迁移专题；补全或核对单个只读查询、列举多个存储或按资源组筛选 → [存储查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)，不必读接入与迁移专题；变更已接入存储的地址/类型、迁移既有接入 → [迁移专题](knowledge://clouds/aliyun/products/vod/vod-storage-migration.md)。
- 只取当前操作所需专题；多操作分别取用，不通读目录。

## 查证顺序与资料获取

- 本页与专题的字段、必填性、允许更新与返回属性已按官方资源页核实，可离线直接用：不必为再确认做全库 `grep` 或在线检索，文中 URL 只记录出处。
- 确有缺口、冲突或专题未覆盖的字段才查官方资源页或 `GetResourceType` schema；在线检索失败（如名称解析）一次即止，改用已核实结论继续交付，不反复重试，也不因此改写资源类型或字段。官方未给出的取值标为待核验，不猜枚举。

## 共享规范与导航

- 跨产品规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件、函数、Outputs）与[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AllowedValues`、`NoEcho`、`AssociationProperty` 等元数据）；调用方未要求这些写法时先不读，专题内最小参数写法已够用。产品导航见[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。
- 官方操作资料：[点播存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)。
