# 镜像缓存查询刷新与切换

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 栈更新迁移既有缓存引用时的刷新策略

适用场景：模板经 `DATASOURCE::ECI::ImageCache` 引用**栈外已有**镜像缓存，后续更新栈切换传入的 `ImageCacheId`，或引用缓存由外部流程管理。官方属性表标注 `ImageCacheId` 与 `RefreshOptions` 均允许更新，栈更新可调整查询目标与刷新策略（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。切换查询目标不需要重建缓存；要改镜像列表等不允许更新的属性，先按“配置迁移的决策顺序”另建并确认后再切换，合并迁移先计数拆分，见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

- **可保留默认 `Never`**：更新资源栈时从不刷新数据源资源。查询目标不变、后续更新不依赖该缓存最新状态，或接受沿用既有查询结果时，可不显式设置；但不要把“栈更新”本身等同于重新查询。
- **应显式选择 `Always`**：更新资源栈时始终刷新数据源资源，每次更新重查。把 `ImageCacheId` 从旧缓存切到新缓存、复用前要以新目标当前 `Progress`、`ExpireDateTime` 确认可用，或输出被更新流程和下游消费时，应显式重查，以免下游沿用旧的 `Progress`、`SnapshotId`、`ExpireDateTime`，误判可用性或引用错快照。
- **刷新对象是查询结果，不是缓存资源**：该数据源只读，设置 `RefreshOptions` 或切换查询 `ImageCacheId` 只改变本栈查询目标与返回字段，不创建、修改或删除新旧任何镜像缓存，也不是续期或保活；既有缓存生命周期仍由 `ALIYUN::ECI::ImageCache` 或栈外流程负责，是否清理另按快照费用判断（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。新目标不存在或已过期删除时，刷新后查询会失败，需调用方处理。

## 栈更新批量筛选候选列表的刷新与条件变更

适用场景：模板用 `DATASOURCE::ECI::ImageCaches` 按缓存名称、资源组、快照 ID 或缓存 ID 批量筛出候选 ID，且缓存池由栈外流程持续新增、删除或退役。官方定义将 `SnapshotId`、`ResourceGroupId`、`ImageCacheId`、`ImageCacheName`、`Limit` 与 `RefreshOptions` 都标为可选且允许更新；筛选字段与 `Limit` 调整的是查询边界，`RefreshOptions` 决定栈更新是否重查。它们都不创建、修改或删除缓存（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。

- **默认 `Never` 的时效边界**：更新资源栈时从不刷新数据源资源，`ImageCacheIds` 与 `ImageCaches` 仍是上次查询时点的结果，可能漏掉后来新增且符合筛选条件的缓存，也可能仍含已删除或已退役的 ID。典型情形是栈更新期间新增了符合筛选条件的缓存而旧候选已删除：默认列表已过期；本次更新要基于当前候选做决策时，先把 `RefreshOptions` 设为 `Always` 重筛，再对符合筛选条件的新候选逐个单查核验，全部通过后才切换引用。不要把“栈更新成功”当作候选列表已重筛，不要按旧列表直接切换引用，也不要仅凭过期列表断言当前没有可用缓存并重复新建。
- **应显式选择 `Always`**：更新资源栈时始终刷新数据源资源。更新流程或下游依赖最新候选列表、缓存池在栈外持续变化且本次更新要基于当前候选做决策，或筛选条件、`Limit` 变更后需要按新边界和当前缓存池重筛时，应显式设置 `Always`。刷新后先用 `ImageCacheIds` 定位，再对候选逐个单查核验 `Images`、`Progress`、`ExpireDateTime` 等完整判据，全部通过才切换引用。
- **可保留默认 `Never`**：筛选条件与 `Limit` 不变、缓存池变化不参与本次栈更新决策，且接受沿用上次查询结果时，可保留默认策略。允许更新筛选条件或 `Limit` 只表示可在模板更新中调整查询边界，不等于强制重查；是否重查仍由 `RefreshOptions` 决定。
- **筛选边界与终局判据分开**：名称、资源组、快照、缓存 ID 与 `Limit` 只是筛选边界，批量列表项不含 `EliminationStrategy` 等单数返回字段，不能从批量结果推断完整可用性。查询目标选择与单复数字段差异见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

查询目标选择、已知/未知 ID 的查询顺序与空淘汰策略判断见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
