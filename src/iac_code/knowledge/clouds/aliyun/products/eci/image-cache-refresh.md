# 镜像缓存查询刷新与切换

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页处理栈更新重查、查询目标切换、批量候选时效与 `Limit` 上限边界；仅按入口接入已知 ID 的查询属性与返回清单、且不涉及栈更新重查或 `Limit` 边界时，不必读本页。

## 统一刷新规则

`RefreshOptions` 只在资源栈更新时决定数据源是否重查，适用于 `DATASOURCE::ECI::ImageCache` 与 `DATASOURCE::ECI::ImageCaches`：`Never` 为默认值，更新资源栈时从不刷新数据源资源；`Always` 为更新资源栈时始终刷新数据源资源（[单个数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)、[批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。官方 `AllowedValues` 完整枚举即 `Always`、`Never` 两值（单查资源 schema 约束为 `["Always","Never"]`，批量定义列出同样两值），没有 `Auto` 等第三值；不得以其他产品数据源的刷新枚举推断本类型存在额外取值。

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

- **默认 `Never` 的时效边界**：`ImageCacheIds` 与 `ImageCaches` 仍是上次查询时点的结果，可能漏掉后来新增且符合筛选条件的缓存，也可能仍含已删除或已退役的 ID；本次更新要基于当前候选决策时，先显式 `Always` 重筛，再逐个单查核验；不要把“栈更新成功”当作列表已重筛，也不要仅凭过期列表断言无可用缓存并重复新建。
- **应显式选择 `Always`**：更新流程或下游依赖最新候选列表、缓存池持续变化且本次更新要基于当前候选决策，或筛选条件、`Limit` 变更后需要按新边界重筛时使用；刷新后先用 `ImageCacheIds` 定位，再逐个单查完整判据。
- **可保留默认 `Never`**：筛选条件与 `Limit` 不变、缓存池变化不参与本次栈更新决策，且接受沿用上次查询结果时使用。

## 条数上限下的候选完整性

适用场景：本次 `DATASOURCE::ECI::ImageCaches` 查询已按目标条件执行，返回条数达到 `Limit`。官方定义将 `Limit` 说明为查询结果条数上限，所列顶层返回为 `ImageCacheIds` 与 `ImageCaches` 列表；该摘录未见总数或分页字段（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。

- 达到 `Limit` 不能确认候选已穷尽；目标缓存未出现不能单独证明不存在，不能据此直接新建。
- 官方摘录未给出 `Limit` 默认值、取值范围、排序或分页协议，不要虚构翻页参数或“还有下一页”判据；正文释义为“查询结果条数上限”，而 `GetResourceType` 属性摘要的描述文案写作 “Number of pages”，该文案差异不构成翻页能力证据，也不据此推断页大小；需要精确边界时查官方定义或实时 schema。
- 继续用已支持的 `ImageCacheName`、`ResourceGroupId`、`SnapshotId`、`ImageCacheId` 收窄定位；名称匹配语义未证实，精确/包含取舍见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)。对候选再逐个用 `DATASOURCE::ECI::ImageCache` 查 `Images`、`Progress`、`ExpireDateTime` 等完整判据。若仍无合格候选，可按创建前提评估新建，但决策依据是业务需要与创建前提，不是“目标不存在”已获证明。
- 需要在栈更新时重新执行同一筛选时设置 `Always`；重查不改变 `Limit` 的截断边界，也不能代替更精确的条件定位。

查询目标选择、已知/未知 ID 的查询顺序与单复数字段差异见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
