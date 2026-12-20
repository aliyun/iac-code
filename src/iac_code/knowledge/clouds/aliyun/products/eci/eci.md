# 弹性容器实例 ECI

弹性容器实例（Elastic Container Instance，ECI）是 Serverless 容器运行服务：无需管理底层服务器或规划容量，提供打包好的 Docker 镜像即可运行容器，仅为容器实际运行消耗的资源付费（[什么是弹性容器实例](https://help.aliyun.com/zh/eci/product-overview/what-is-elastic-container-instance)）。镜像缓存（ImageCache）把指定镜像提前制作成快照，加速拉取镜像、减少 ECI 实例启动耗时（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

本页覆盖 ROS 中镜像缓存相关的三个资源类型，只保留选型、关键约束与导航；其他 ECI 资源类型先查官方资源目录核实。ROS 模板顶层版本字段为必选的 `ROSTemplateFormatVersion`，当前版本号 `2015-09-01`，生成或复核模板时保留该字段名与取值，不要改名或省略；通用模板语法见 [ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)。本页字段结论已按官方定义核对，文内官方链接仅作来源记录：生成或复核模板时读本页即可直接落地，不必为已列结论联网重查或跨产品找示例；需要创建前提、复用判定、刷新切换或制作排障的详细决策时再读对应专题；出现未列字段、冲突或扩展能力时再查官方定义或实时 schema。

## 资源选择与查询顺序

- **栈内新建或确需变更**：选 `ALIYUN::ECI::ImageCache`，不要用任一数据源替代创建。本页已核对常用创建属性，只用这些属性时可直接落地。创建属性不可原地更新，变更前先走“配置迁移固定顺序”。
- **已知缓存 ID**：选 `DATASOURCE::ECI::ImageCache` 只读查详情，一次取 `Images`、`Progress`、`ExpireDateTime`、`EliminationStrategy` 等完整判据；不要已知 ID 还先批量再单查，也不要用批量列表代替完整判据。单查返回的 `EliminationStrategy` 为空表示官方默认一直保留：空值不是不可复用或必须新建，也不单独证明可复用，仍须镜像清单、制作进度与到期时间合格；判定见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
- **ID 不确定**：选 `DATASOURCE::ECI::ImageCaches` 按名称、资源组、快照等筛出候选 ID，再逐个单查；批量结果只用于定位，不用于最终可用性判断。
- **仅需本栈新建缓存的 ID**：直接取创建资源输出 `ImageCacheId`，不必加数据源。
- **配置迁移固定顺序**：先比目标配置，未变且可用才只读复用；再按已知/未知 ID 单查或“批量筛选后单查”核验镜像、进度、到期与淘汰；确需变更才新建并满足网络、仓库与容量前提；旧缓存全部承接完成并切换引用后退役。完整顺序与直达查阅路径见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)的“配置迁移的决策顺序”。
- **同栈二选一**：按“是否传入已有缓存 ID”复用或创建，ID 非空只读复用、为空才创建；互补条件与统一输出见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

### ALIYUN::ECI::ImageCache（创建镜像缓存）

把 `Image` 列表中的容器镜像预热为快照，适用于没有可复用缓存、需要固定镜像版本预热并把预热纳入本栈生命周期，或要自行控制容量与保留期。必填为 `Image`（单份最多 20 个镜像）、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`，交换机与安全组须已存在；拉取公网镜像需 NAT 网关或 `EipInstanceId`，私有仓库需 `ImageRegistryCredential`，阿里云 ACR 镜像可不填。已确认输出仅 `ImageCacheId`；官方属性表所列创建属性均不允许原地更新，改配置须另建并切换。字段接入、容量、保留期、制作期保护、拆分与退役见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

### DATASOURCE::ECI::ImageCache（按 ID 查询单个缓存）

按必填 `ImageCacheId` 只读查询单个已存在缓存，不创建缓存，也不能无 ID 自动枚举；适用于已知 ID 引用栈外缓存，或同栈创建后读取详情。返回字段共 14 个，含 `Images`、`Progress`、`ExpireDateTime`、`EliminationStrategy`、`SnapshotId`；`RefreshOptions` 可选，取值 `Never`（默认，更新时不重查）或 `Always`（更新时重查）；查询成功不等于制作完成或可复用。本节必填、可选与返回字段已按官方定义核对，生成或复核模板字段时可直接采用。字段取舍、空值判定与只读保护见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，栈更新刷新与切换见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)，状态分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

### DATASOURCE::ECI::ImageCaches（批量查询与筛选）

批量查询镜像缓存，只读、不创建缓存；适用于 ID 不确定、按缓存 ID/名称/资源组/快照 ID 筛选或盘点。`SnapshotId`、`ResourceGroupId`、`ImageCacheId`、`ImageCacheName`、`Limit` 与 `RefreshOptions` 全部可选且允许更新，`Limit` 限制结果条数；返回 `ImageCacheIds` 与 `ImageCaches` 均为列表，字段清单与单数数据源不通用，要完整判据字段时先筛出 ID 再逐个单查。栈外缓存池持续新增或退役、更新流程或下游需要最新候选列表，或筛选条件/`Limit` 变更后需按新边界重筛时，默认 `RefreshOptions: Never` 不重查，旧列表可能漏掉新建缓存或保留已退役 ID，应显式 `Always` 重筛；筛选不变且接受旧结果可保留默认，刷新后仍先定位再逐个单查。批量候选列表刷新、筛选条件与 `Limit` 变更决策见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)，用法与单复数差异见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

## 关键操作判断

- **复用优先于新建**：镜像缓存对应快照，保留期间产生快照费用；复用前确认未过期、未被淘汰，不再使用及时清理，保留期可经 `RetentionDays` 控制（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- **创建与变更前提**：公网出口、私有仓库凭证、容量、制作期中转资源保护，以及“另建、确认、切换、退役”顺序见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
- **查询成功≠缓存可用**：制作完成、到期、淘汰与拉取异常的判据和分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **真实资源 ID**（交换机、安全组、已有缓存 ID 等）由调用方或用户提供，不得虚构。
