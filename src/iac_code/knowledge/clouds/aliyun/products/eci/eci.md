# 弹性容器实例 ECI

弹性容器实例（Elastic Container Instance，ECI）是 Serverless 容器运行服务：无需管理底层服务器或容量规划，提供打包好的 Docker 镜像即可运行容器，仅为实际消耗的资源付费（[什么是弹性容器实例](https://help.aliyun.com/zh/eci/product-overview/what-is-elastic-container-instance)）。镜像缓存（ImageCache）把指定镜像预先制作成快照，加速镜像拉取、缩短 ECI 启动耗时（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

**查阅顺序**：已知 ID、仅输出 ID 列表的批量只读接线——绑定 `ImageCacheId`、按属性类型补参数类型、按需挂条件、取 `ImageCacheIds`——按本页资源选择表即可完成，不必展开专题；需要复用核验、名称匹配、两列表关联、0/1/多候选收敛与下游切换、批量配置排查（取值来源、筛不到目标）、创建前提、重查/截断或缓存状态排障时再读对应专题。本页列出必填项、`RefreshOptions` 完整枚举、单查与批量的顶层 `Fn::GetAtt` 目标及批量查询属性；未列字段或来源冲突以官方资源定义或 ROS `GetResourceType` 实时 schema 为准，不跨资源猜字段。

## 资源选择

| 场景 | 选择 | 关键依赖或条件 |
| --- | --- | --- |
| 栈内新建或确需变更 | `ALIYUN::ECI::ImageCache` | 必填 `Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`，依赖已有安全组与交换机；公网出口、私有仓库、容量与保留期见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。输出仅 `ImageCacheId`；官方摘要仅 `ResourceGroupId` 标注允许更新，镜像、名称、网络、容量与保留期等创建配置标注不可更新，此类变更须另建并切换。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。 |
| 已知缓存 ID、调用方未指定类型，读单份详情 | `DATASOURCE::ECI::ImageCache` | 必填 `ImageCacheId`，不能无 ID 枚举；顶层 `Fn::GetAtt` 合法目标共 14 个：`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`SnapshotId`、`FlashSnapshotId`、`Progress`、`Images`、`Events`、`ExpireDateTime`、`EliminationStrategy`、`CreateTime`、`ContainerGroupId`、`ResourceGroupId`、`ImageCacheTags`；快照、进度、到期等详情只能对数据源取，创建资源不返回。字段含义与复用判据见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。 |
| ID 不确定，或调用方指定批量类型 | `DATASOURCE::ECI::ImageCaches` | 只读批量定位；六项查询属性全部可选、**无必填项**：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`、`RefreshOptions` 为 String，`Limit` 为 Integer；`Properties` 只绑定调用方给出的线索。顶层 `Fn::GetAtt` 仅 `ImageCacheIds`（ID 列表）与 `ImageCaches`（详情列表），仅需 ID 列表取 `ImageCacheIds`；两列表顺序一一对应未获官方证实，同时消费时不得按下标拼接，进度、到期须按详情项内 `ImageCacheId` 关联；错配排障见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。仅以名称为线索时先分清精确还是包含：官方未证实匹配语义，完整名称可作筛选线索，部分名称不得假定包含筛选、须先补齐受支持线索。名称取舍、两列表关联与批量配置排查见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)；批量命中只是候选，不得默认首项、进度最高或最近到期者可复用，条件关闭或未查询时不得引用返回，0/1/多候选收敛与下游切换见[镜像缓存批量候选收敛与下游切换](knowledge://clouds/aliyun/products/eci/image-cache-candidate-selection.md)。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。 |
| 仅需本栈新建缓存的 ID | `Fn::GetAtt` | 直接取创建资源的 `ImageCacheId`，不必引入数据源。 |

## 关键约束与操作判断

- **复用优先于新建**：缓存对应快照并产生快照费用；先比对配置与状态，可用才只读复用，不再使用及时清理，保留期用 `RetentionDays`（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。不可更新配置变更须另建、确认完成、切换引用、再处置旧缓存；`ResourceGroupId` 的可更新例外不扩大到镜像内容或制作配置。
- **数据源不接管生命周期**：两个 `DATASOURCE` 类型均只读；`RefreshOptions` 只控栈更新重查，官方完整枚举为 `Always`、`Never` 两值（默认 `Never`，无第三值；不涉及重查可不写），不创建、修改、删除或续期缓存。`Limit` 达上限不等于穷尽，重查与切换见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
- **条件化只读查询**：数据源与消费其返回值的资源、输出挂接同一条件，调用方已给定时复用该条件、不自造互补或反义条件；条件关闭或本次未查询时，下游不得引用批量返回值（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- **查询成功、制作完成、可复用分开判断**：批量只用于找候选，可用性以逐个单查为准；单查 `EliminationStrategy` 为空按官方口径判为一直保留，但不证明制作完成或可复用，也不反推创建 `RetentionDays` 缺省值；条件判读与其余核验见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)；进度、到期、淘汰与拉取异常的分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **外部输入与真实 ID**：交换机、安全组、已有缓存 ID、镜像值由调用方或用户提供，不得虚构；经无 `Default` 的 String 参数用 `Ref` 绑定，不写 `Default` 即表达必填（未传值 ROS 报错）。调用方明确指定的绑定直接 `Ref` 该参数，不另设同义参数，也不改用其他资源的输入；业务开关、模式或档位类参数的取值是业务枚举，不是 EIP 实例 ID、镜像缓存 ID 等真实 ID，不得接进 ID 类属性或筛选值。承载属性的参数类型按该属性的官方类型选：String 属性用 `String`、Integer 用 `Number`、列表或对象用 `Json`，各资源的属性类型见对应专题与官方定义。`Required`、`Label` 仅前端展示、不参与校验，勿为标记必填补写 `Required: true`（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
