# 镜像缓存查询刷新与切换

## 统一刷新规则

`RefreshOptions` 只在资源栈更新时决定数据源是否重查，适用于 `DATASOURCE::ECI::ImageCache` 与 `DATASOURCE::ECI::ImageCaches`：`Never` 为默认值，更新资源栈时从不刷新数据源资源；`Always` 为更新资源栈时始终刷新数据源资源（[单个数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)、[批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。

- 刷新对象是查询结果，不是缓存资源：数据源只读，刷新不创建、修改或删除缓存，也不是轮询、等待、续期或修复动作；缓存生命周期仍由 `ALIYUN::ECI::ImageCache` 或栈外流程负责（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- 官方标注查询条件与 `RefreshOptions` 允许更新，只表示可在模板更新中调整查询目标或边界，不等于强制重查；是否在栈更新时重查仍由 `RefreshOptions` 决定。
- 刷新后的结果仍只是查询时点值；需要持续观察制作进度时用控制台或 OpenAPI 按同一 ID 查询，不为取状态反复更新栈。

## 单个缓存切换

适用场景：模板经 `DATASOURCE::ECI::ImageCache` 引用栈外已有缓存，更新栈时切换传入的 `ImageCacheId`，或引用缓存由外部流程管理（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。

- **可保留默认 `Never`**：查询目标不变、后续更新不依赖该缓存最新状态，或接受沿用既有查询结果时，可不显式设置。
- **应显式选择 `Always`**：把 `ImageCacheId` 从旧缓存切到新缓存、复用前要以新目标当前 `Progress`、`ExpireDateTime` 确认可用，或输出被更新流程和下游消费时，应显式重查，以免下游沿用旧的 `Progress`、`SnapshotId`、`ExpireDateTime`。新目标不存在或已过期删除时，刷新后查询会失败，需调用方处理；切换后回读下游实际消费的缓存 ID。
- 切换查询目标不需要重建缓存；要改镜像清单等不允许更新的属性，先按“配置迁移的决策顺序”另建并确认后再切换，见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

## 批量候选重筛

适用场景：模板用 `DATASOURCE::ECI::ImageCaches` 按缓存名称、资源组、快照 ID 或缓存 ID 批量筛出候选 ID，且缓存池由栈外流程持续新增、删除或退役（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。

- `Never` 沿用旧列表，可能漏掉新增缓存，或保留已删除的 ID。
- 下游依赖最新列表，或需按新筛选条件或 `Limit` 重查时，显式设置 `Always`，再用 `ImageCacheIds` 定位并逐个单查。
- **可保留默认 `Never`**：筛选条件与 `Limit` 不变、缓存池变化不参与本次栈更新决策，且接受沿用上次查询结果时使用。

## 条数上限下的候选完整性

`Limit` 限制返回条数。[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)列出 `ImageCacheIds` 与 `ImageCaches`，未列总数或分页字段。

- 达到 `Limit` 不能确认候选已穷尽；目标缓存未出现不能单独证明不存在，不能据此直接新建。
- 官方摘录未给出 `Limit` 默认值、取值范围、排序或分页协议，不要虚构翻页参数或“还有下一页”判据；需要精确边界时查官方定义或实时 schema。
- 继续用已支持的 `ImageCacheName`、`ResourceGroupId`、`SnapshotId`、`ImageCacheId` 收窄定位；名称匹配语义未证实，精确/包含取舍见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)。对候选再逐个用 `DATASOURCE::ECI::ImageCache` 查 `Images`、`Progress`、`ExpireDateTime` 等完整判据。若仍无合格候选，可按创建前提评估新建，但决策依据是业务需要与创建前提，不是“目标不存在”已获证明。
- 需要在栈更新时重新执行同一筛选时设置 `Always`；重查不改变 `Limit` 的截断边界，也不能代替更精确的条件定位。

查询目标选择、已知/未知 ID 的查询顺序与单复数字段差异见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
