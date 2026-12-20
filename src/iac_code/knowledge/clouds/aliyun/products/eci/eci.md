# 弹性容器实例 ECI

弹性容器实例（Elastic Container Instance，ECI）是 Serverless 容器运行服务：无需管理底层服务器或容量规划，提供打包好的 Docker 镜像即可运行容器，并仅为容器实际消耗的资源付费（[什么是弹性容器实例](https://help.aliyun.com/zh/eci/product-overview/what-is-elastic-container-instance)）。镜像缓存（ImageCache）把指定镜像预先制作成快照，加速镜像拉取、缩短 ECI 启动耗时（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

本页是 ECI 镜像缓存相关 ROS 类型的产品入口，只保留选型、关键约束与导航；字段接入、操作决策与排障放在同目录专题。已列结论均已核对官方资料；仅按本页所列类型、属性与返回值接线时，不必打开链接专题或联网重查。未列字段、冲突或扩展能力先查官方资源定义或实时 schema，不要从另一资源或其他产品页面推断。

## 资源选择

| 场景 | 选择 | 关键依赖或条件 |
| --- | --- | --- |
| 栈内新建或确需变更 | `ALIYUN::ECI::ImageCache` | 依赖镜像清单、缓存名、已有安全组与交换机；公网出口、私有仓库、容量与保留期见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。已确认输出仅 `ImageCacheId`；官方所列创建属性不可原地更新，改配置须另建并切换。完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。 |
| 已知缓存 ID | `DATASOURCE::ECI::ImageCache` | 必填 `ImageCacheId`；查询成功不等于制作完成或可复用。字段取舍、空值判定与引用方式见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。 |
| ID 不确定 | `DATASOURCE::ECI::ImageCaches` | 查询属性全部可选：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId` 用于筛选，`Limit` 限制条数，`RefreshOptions` 控制栈更新重查；返回 `ImageCacheIds` 与 `ImageCaches` 列表。列表只用于定位，最终可用性逐个单查；**返回条数达到 `Limit` 不等于已穷尽**，判断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。**仅有 `ContainerGroupId` 时不能把它当查询入口**：该字段仅出现在 `ImageCaches` 返回列表项中，不是官方查询属性；先取得受支持线索或真实缓存 ID，再按已知 ID 单查或批量筛候选后单查，见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)。完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。 |
| 仅需本栈新建缓存的 ID | `Fn::GetAtt` | 直接取创建资源的 `ImageCacheId`，不必引入数据源。 |

## 关键约束与操作判断

- **复用与切换**：先比对目标配置，未变且可用才只读复用；确需变更时另建、确认完成、切换下游引用，最后处置旧缓存。同栈二选一时按传入缓存 ID 是否为空构造互补条件，非空只读复用、为空才创建，并用同一 `Fn::If` 统一输出缓存 ID。见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
- **数据源不接管生命周期**：两个 `DATASOURCE` 类型均只读；`RefreshOptions` 仅控制栈更新时是否重查，刷新不创建、修改或删除缓存。见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
- **复用优先于新建**：镜像缓存对应快照，保留期间产生快照费用；复用前确认镜像清单、制作进度、到期与淘汰状态，不再使用及时清理，保留期用 `RetentionDays` 控制（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- **查询成功、制作完成、可复用分开判断**：进度、到期、淘汰与拉取异常的分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **真实资源 ID**：交换机、安全组、已有缓存 ID 等由调用方或用户提供，不得虚构。
