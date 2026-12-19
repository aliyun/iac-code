# 查询与复用已有镜像缓存（DATASOURCE::ECI::ImageCache / ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 配置迁移的决策顺序

适用场景：已有缓存因创建属性不可更新而需调整配置（镜像清单、版本或创建期变化），判断是否继续用、何时新建与旧缓存处置。官方正文所列创建属性的“允许更新”均为否（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)），按固定先后执行：不要先新建再回头查，也不要把刷新当作迁移；从入口进入时，本节即完整决策索引，命中哪一步再读对应小节。

1. **先判目标配置是否变化**：比对目标 `Image` 清单与版本、缓存名、网络与仓库访问、容量与保留要求；未变才进入第 2 步查询，任一变化直接进入第 3 步新建评估。当前状态与复用判据见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
2. **按是否已知缓存 ID 选查询路径**：已知 ID 直接单查，不要先批量再单查；未知 ID 先批量筛选再逐个单查；核验 `Images`、`Progress`、`ExpireDateTime`、`EliminationStrategy`，全部通过才只读复用，查不到合格候选才进入第 3 步。单查字段见下文；批量见复数数据源节；分诊见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
3. **确需变更才新建，先满足前提**：另建 `ALIYUN::ECI::ImageCache`，必填 `Image`（单份最多 20 个）、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`；公网镜像须 NAT 网关或 `EipInstanceId`，私有仓库须 `ImageRegistryCredential`（阿里云 ACR 镜像可不填），镜像总大小不超过容量。新建前提、合并迁移计数拆分、另建→确认→切换顺序见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
4. **最后处理旧缓存**：切换引用不删除旧缓存；旧缓存承载的镜像全部被“制作完成且引用已切换”的新缓存覆盖后才可退役；任一承接方未完成或未切换就保留。退役条件与共享保护见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)；快照失效与复用风险见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

补充边界：`ImageCacheSize`、`RetentionDays` 等扩展属性是否可更新官方正文未标注，按实时 schema 核实，不推断；刷新不是续期，删除快照会使缓存失效。减少重复查询：同一候选的完整判据以一次单查为准，批量仅用于找未知 ID；`RefreshOptions: Always` 用于切换目标后的栈更新，不用同一目标反复刷新来推进制作。

## 何时采用

镜像缓存已存在（栈外、其他栈或本栈先创建），需要读取详情或发现可用缓存时使用数据源。两类数据源均只读、不创建缓存；需要新预热时见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

选型：已知缓存 ID、要单个缓存的详情，用 `DATASOURCE::ECI::ImageCache`；不知道 ID、要按条件筛选或批量获取，用 `DATASOURCE::ECI::ImageCaches`，拿到 ID 后再用单数查询取完整详情。只需要缓存 ID 时，直接对创建资源取 `ImageCacheId` 即可，不必引入数据源。

## 同一模板内：传入 ID 复用，未传 ID 新建

同一份模板既可能传入可复用缓存 ID 只读复用，也可能未提供 ID 时才创建预热：用可选 String 参数承载已有缓存 ID，按“ID 是否为空”构造互补条件，典型约定空字符串表示未提供。

```json
"Conditions": {
  "ReuseImageCache": { "Fn::Not": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] } },
  "CreateImageCache": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] }
}
```

条件名仅示意；关键是两条件互斥且覆盖全部输入，创建资源、查询数据源与统一取值用同一组条件。`Condition` 控制存在性，`Fn::If` 在同一输出或属性值里二选一（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)）。挂接一一对应：

- `<新建缓存逻辑ID>`：`Type` 为 `ALIYUN::ECI::ImageCache`，`Condition` 为 `CreateImageCache`，`Properties` 仍须满足创建前提（见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）。
- `<查询缓存逻辑ID>`：`Type` 为 `DATASOURCE::ECI::ImageCache`，`Condition` 为 `ReuseImageCache`，`ImageCacheId` 用 `Ref` 引用同一已有缓存 ID 参数，只读不创建（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
- 输出与下游用同一 `Fn::If` 统一取缓存 ID，不要声明两个输出让调用方选择；仅需缓存 ID 时复用分支可直接 `Ref` 传入参数，需详情才引入查询资源：

```json
{ "Fn::If": ["<复用条件>", { "Fn::GetAtt": ["<查询逻辑ID>", "ImageCacheId"] }, { "Fn::GetAtt": ["<新建逻辑ID>", "ImageCacheId"] }] }
```

复用分支先按“配置迁移的决策顺序”核验传入 ID；无效或已删除 ID 查询失败，该模式不自动回退新建，需调用方或上层流程处理（见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）。

漏配互补条件的后果：两分支同时生效会重复预热并持续计费；创建分支不生效而输出或下游仍引用创建资源，会引用未创建逻辑 ID。空值与条件哨兵必须一致，改用其他哨兵时同步修改两个条件。

## DATASOURCE::ECI::ImageCache：按 ID 查询单个缓存

官方定义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

- `ImageCacheId`（必填，String）：目标缓存必须已存在；栈外已有缓存由调用方经 String 参数传入真实 ID，不得虚构，也不能无 ID 枚举；到期删除的缓存无法查询。
- `RefreshOptions`（可选，String）：资源栈更新时的刷新策略，`Never`（默认值，更新时不刷新数据源）或 `Always`（更新时始终刷新）；取舍见下文刷新策略节。

返回字段（`Fn::GetAtt` 合法目标，共 14 个，依官方定义）：`ContainerGroupId`、`CreateTime`、`EliminationStrategy`、`Events`、`ExpireDateTime`、`FlashSnapshotId`、`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`ImageCacheTags`、`Images`、`Progress`、`ResourceGroupId`、`SnapshotId`。

字段取舍：

- `SnapshotId` 是镜像缓存对应的快照 ID；`FlashSnapshotId` 是本地快照 ID。两者是不同字段，按需求选取，不得混用或替代。
- `Progress` 为对应快照的创建进度，`100%` 表示制作完成；`Events` 为拉取镜像的事件信息，用于定位拉取环节；`EliminationStrategy` 为淘汰策略，默认为空表示一直保留；`ExpireDateTime` 为到期时间。判断和动作见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

## 栈更新迁移既有缓存引用时的刷新策略

适用场景：模板经 `DATASOURCE::ECI::ImageCache` 引用**栈外已有**镜像缓存，后续更新栈切换传入的 `ImageCacheId`，或引用缓存由外部流程管理。官方属性表标注 `ImageCacheId` 与 `RefreshOptions` 均允许更新，栈更新可调整查询目标与刷新策略（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。切换查询目标不需要重建缓存；要改镜像列表等不允许更新的属性，先按“配置迁移的决策顺序”另建并确认后再切换，合并迁移先计数拆分，见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

- **可保留默认 `Never`**：更新资源栈时从不刷新数据源资源。查询目标不变、后续更新不依赖该缓存最新状态，或接受沿用既有查询结果时，可不显式设置；但不要把“栈更新”本身等同于重新查询。
- **应显式选择 `Always`**：更新资源栈时始终刷新数据源资源，每次更新重查。把 `ImageCacheId` 从旧缓存切到新缓存、复用前要以新目标当前 `Progress`、`ExpireDateTime` 确认可用，或输出被更新流程和下游消费时，应显式重查，以免下游沿用旧的 `Progress`、`SnapshotId`、`ExpireDateTime`，误判可用性或引用错快照。
- **刷新对象是查询结果，不是缓存资源**：该数据源只读，设置 `RefreshOptions` 或切换查询 `ImageCacheId` 只改变本栈查询目标与返回字段，不创建、修改或删除新旧任何镜像缓存，也不是续期或保活；既有缓存生命周期仍由 `ALIYUN::ECI::ImageCache` 或栈外流程负责，是否清理另按快照费用判断（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。新目标不存在或已过期删除时，刷新后查询会失败，需调用方处理。

## DATASOURCE::ECI::ImageCaches：批量查询与筛选

官方定义：[DATASOURCE::ECI::ImageCaches](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

- 筛选属性全部可选：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`（均 String），`Limit`（Integer，结果条数上限；官方未给出取值范围，精确上限核对官方定义）。可不带筛选查询；结果集较大时用 `Limit` 限制条数。
- 返回值：`ImageCacheIds`（ID 列表）、`ImageCaches`（详情列表），均为列表而非单值。列表项字段为：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`Progress`、`ContainerGroupId`、`ResourceGroupId`、`ExpireDateTime`、`Images`（镜像列表）、`Events`（拉取镜像事件）。
- 单复数差异：`CreateTime`、`EliminationStrategy`、`FlashSnapshotId`、`ImageCacheSize`、`ImageCacheTags` 是单数查询的返回字段，复数 `ImageCaches` 列表项不含这些字段（依两份官方定义对比）；需要这些详情时用单数查询。两类的属性与返回清单不能互相套用。
- 复数类型公开文档未列出 `RefreshOptions`；需要刷新策略时以官方 schema 核实，不要照搬单数类型写法。

## 依赖与引用方式

- **栈外已有缓存**：ID 由调用方经 String 参数传入，参数不写 `Default` 即表达必填（无默认值又未传值时 ROS 报错）；`Required` 等展示元数据不参与校验，调用方未要求时不添加（见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）：

```json
{ "ImageCacheId": { "Ref": "<String参数名>" } }
```

- **同栈先创建后查询**：查询资源的 `ImageCacheId` 用 `Fn::GetAtt` 指向缓存资源，建立隐式依赖（查询在创建之后执行），与声明顺序无关：

```json
{ "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] } }
```

- 输出取详情字段时 `Fn::GetAtt` 指向数据源资源，例如取快照 ID：`{ "Fn::GetAtt": ["<查询逻辑ID>", "SnapshotId"] }`；仅需缓存 ID 时也可直接取创建资源的 `ImageCacheId`。不要用 `Ref` 指向资源自身代替返回属性，不要把传入缓存 ID 当作快照 ID，也不要把创建资源属性（如 `EipInstanceId`）当作数据源输入。
- **条件部署**：缓存创建挂接条件时，同分支依赖它的数据源与相应输出应挂接相同条件，避免条件不成立时引用未创建的资源；互补二选一写法见上文“同一模板内：传入 ID 复用，未传 ID 新建”。

## 易错边界

- 数据源只读：ID 不存在或缓存已过期删除时，应创建缓存或改用列表查询，不能指望数据源代为创建。
- 单数数据源不能无 ID 枚举；枚举与筛选属于 `DATASOURCE::ECI::ImageCaches`。
- `SnapshotId`、`FlashSnapshotId`、`Progress` 等只能对数据源取，不是 `ALIYUN::ECI::ImageCache` 的已确认返回值。
