# 镜像缓存查询刷新与切换

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 栈更新迁移既有缓存引用时的刷新策略

适用场景：模板经 `DATASOURCE::ECI::ImageCache` 引用**栈外已有**镜像缓存，后续更新栈切换传入的 `ImageCacheId`，或引用缓存由外部流程管理。官方属性表标注 `ImageCacheId` 与 `RefreshOptions` 均允许更新，栈更新可调整查询目标与刷新策略（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。切换查询目标不需要重建缓存；要改镜像列表等不允许更新的属性，先按“配置迁移的决策顺序”另建并确认后再切换，合并迁移先计数拆分，见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

- **可保留默认 `Never`**：更新资源栈时从不刷新数据源资源。查询目标不变、后续更新不依赖该缓存最新状态，或接受沿用既有查询结果时，可不显式设置；但不要把“栈更新”本身等同于重新查询。
- **应显式选择 `Always`**：更新资源栈时始终刷新数据源资源，每次更新重查。把 `ImageCacheId` 从旧缓存切到新缓存、复用前要以新目标当前 `Progress`、`ExpireDateTime` 确认可用，或输出被更新流程和下游消费时，应显式重查，以免下游沿用旧的 `Progress`、`SnapshotId`、`ExpireDateTime`，误判可用性或引用错快照。
- **刷新对象是查询结果，不是缓存资源**：该数据源只读，设置 `RefreshOptions` 或切换查询 `ImageCacheId` 只改变本栈查询目标与返回字段，不创建、修改或删除新旧任何镜像缓存，也不是续期或保活；既有缓存生命周期仍由 `ALIYUN::ECI::ImageCache` 或栈外流程负责，是否清理另按快照费用判断（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。新目标不存在或已过期删除时，刷新后查询会失败，需调用方处理。

查询目标选择、已知/未知 ID 的查询顺序与空淘汰策略判断见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
