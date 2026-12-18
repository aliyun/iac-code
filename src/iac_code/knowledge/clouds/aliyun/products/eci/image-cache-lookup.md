# 查询与复用已有镜像缓存（DATASOURCE::ECI::ImageCache / ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 何时采用

镜像缓存已存在（栈外、其他栈或本栈先创建），需要读取详情或发现可用缓存时使用数据源。两类数据源均只读、不创建缓存；需要新预热时见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

选型：已知缓存 ID、要单个缓存的详情，用 `DATASOURCE::ECI::ImageCache`；不知道 ID、要按条件筛选或批量获取，用 `DATASOURCE::ECI::ImageCaches`，拿到 ID 后再用单数查询取完整详情。只需要缓存 ID 时，直接对创建资源取 `ImageCacheId` 即可，不必引入数据源。

## 同一模板内：传入 ID 复用，未传 ID 新建

适用场景：同一份模板既可能在调用方传入可复用缓存 ID 时只读查询复用，也可能在未提供 ID 时才创建预热。用一个可选 String 参数承载已有缓存 ID，并按“ID 是否为空”构造互补条件，典型约定为空字符串表示未提供：

```json
"Conditions": {
  "ReuseImageCache": { "Fn::Not": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] } },
  "CreateImageCache": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] }
}
```

条件名仅示意；关键是两个条件互斥且覆盖全部输入。`Condition` 控制资源或输出是否存在，`Fn::If` 才是在同一个输出或属性值里二选一取值（[Conditions](https://help.aliyun.com/en/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/en/ros/user-guide/function-if)）。挂接关系一一对应：

- `<新建缓存逻辑ID>`：`Type` 为 `ALIYUN::ECI::ImageCache`，`Condition` 为 `CreateImageCache`；其 `Properties` 仍须满足镜像、缓存名、交换机、安全组等创建前提（见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）。
- `<查询缓存逻辑ID>`：`Type` 为 `DATASOURCE::ECI::ImageCache`，`Condition` 为 `ReuseImageCache`，`Properties.ImageCacheId` 用 `Ref` 引用同一个已有缓存 ID 参数，只读查询不创建缓存（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
- 输出与下游引用用同一个 `Fn::If` 在两分支之间统一取缓存 ID，不要分别声明两个输出再让调用方自行选择；仅需缓存 ID 时，复用分支也可直接 `Ref` 传入参数，需要详情时才引入查询资源：

```json
{ "Fn::If": ["ReuseImageCache",
  { "Fn::GetAtt": ["<查询缓存逻辑ID>", "ImageCacheId"] },
  { "Fn::GetAtt": ["<新建缓存逻辑ID>", "ImageCacheId"] }] }
```

不要用两个互不相关的业务条件分别控制创建和查询；创建资源、查询数据源和统一取值应使用同一组互补条件。

复用前先确认传入 ID 对应缓存仍然可用：未过期、未被淘汰或删除，且制作进度已完成；校验顺序与制作停滞、拉取失败、极速缓存误判、到期淘汰的分诊动作见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)，必要时先用 `DATASOURCE::ECI::ImageCaches` 筛选确认；镜像缓存对应快照，保留期间产生快照费用（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。传入无效或已删除 ID 时查询会失败，该模式不会自动回退到新建，需要调用方或上层流程处理。新建分支仍须满足镜像缓存创建前提：必填 `Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`，公网镜像需 NAT 网关或 EIP 出口，私有仓库需登录凭证（[ALIYUN::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。

漏配互补条件会造成两类具体后果：两分支同时生效会重复预热、再次制作快照，并使快照保留期间继续产生费用；若创建条件不成立而输出或下游仍无条件引用创建资源，则会引用未创建的逻辑 ID，导致栈创建或更新失败。参数默认值与空值约定必须和条件中的空串判断一致；改用其他哨兵值时同步修改两个条件。

## DATASOURCE::ECI::ImageCache：按 ID 查询单个缓存

官方定义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

- `ImageCacheId`（必填，String）：目标缓存必须已存在；查询栈外已有缓存时由调用方经 String 参数传入真实 ID，不得虚构，也不能无 ID 自动枚举。到期被删除的缓存无法查询。
- `RefreshOptions`（可选，String）：资源栈更新时的刷新策略，`Never`（默认值，更新时不刷新数据源）或 `Always`（更新时始终刷新）；栈更新迁移既有缓存引用时的取舍与只读边界见下文“栈更新迁移既有缓存引用时的刷新策略”。

返回字段（`Fn::GetAtt` 合法目标，共 14 个，依官方定义）：`ContainerGroupId`、`CreateTime`、`EliminationStrategy`、`Events`、`ExpireDateTime`、`FlashSnapshotId`、`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`ImageCacheTags`、`Images`、`Progress`、`ResourceGroupId`、`SnapshotId`。

字段取舍：

- `SnapshotId` 是镜像缓存对应的快照 ID；`FlashSnapshotId` 是本地快照 ID。两者是不同字段，按需求选取，不得混用或互相替代。
- `Progress` 为缓存对应快照的创建进度，`100%` 表示制作完成；`Events` 为镜像缓存拉取镜像的事件信息，用于定位拉取环节；`EliminationStrategy` 为淘汰策略，默认为空表示一直保留；`ExpireDateTime` 为到期时间。复用旧缓存前用后两者确认缓存仍然有效。进度停滞、拉取事件与到期淘汰的判断和动作见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

## 栈更新迁移既有缓存引用时的刷新策略

适用场景：模板经 `DATASOURCE::ECI::ImageCache` 引用**栈外已有**镜像缓存，后续通过更新栈切换传入的 `ImageCacheId`，或所引用缓存由外部流程管理、状态可能变化。官方属性表标注 `ImageCacheId` 与 `RefreshOptions` 均允许更新，因此栈更新可以调整查询目标与刷新策略（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。本节只讨论已确定用数据源查询时的刷新时机；“传入 ID 复用、未传 ID 新建”的条件化选型见上文，不在此重复。

注意区分：切换数据源的查询目标（`ImageCacheId` 允许更新）不需要重建缓存；但若目的是改变缓存自身的镜像列表等不允许更新的属性，则须先另建缓存、确认制作完成后再切换引用，见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。合并迁移先按该专题盘点计数并拆分，再按本节切换查询目标；旧缓存须待全部承接方完成并切换后才退役。

- **可保留默认 `Never`**：更新资源栈时从不刷新数据源资源。若查询主要用于首次取得本栈引用所需标识或确认目标缓存存在，后续更新不依赖该缓存的最新状态、查询目标保持不变，或明确接受沿用既有查询结果，可不必显式设置；但不要把“栈更新”本身等同于重新查询。
- **应显式选择 `Always`**：更新资源栈时始终刷新数据源资源，每次更新都重新查询。例如把传入的 `ImageCacheId` 从旧缓存切换到新缓存，且复用前要以新目标的当前 `Progress`、`ExpireDateTime` 确认制作完成、未到期，或输出会被更新流程和下游消费时，应显式要求重新查询，以免默认策略让下游继续使用旧的 `Progress`、`SnapshotId`、`ExpireDateTime` 等查询结果，误判缓存可用性或引用错快照。
- **刷新对象是查询结果，不是缓存资源**：该数据源只读，仅凭设置 `RefreshOptions` 或切换查询 `ImageCacheId`，不会创建、修改或删除新旧任何镜像缓存，也不是续期或保活；既有缓存的生命周期仍由 `ALIYUN::ECI::ImageCache` 或栈外管理流程负责，其保护不受刷新策略影响。旧缓存是否清理另按复用与快照费用判断（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- **切换 ID 的保护边界**：把查询从旧缓存 ID 改到新缓存 ID，只改变本栈的查询目标与返回字段，不会删除旧缓存，也不会自动生成新缓存；迁移引用不需要重建缓存。新目标不存在或已过期删除时，刷新后的查询会失败，需要调用方处理。

## DATASOURCE::ECI::ImageCaches：批量查询与筛选

官方定义：[DATASOURCE::ECI::ImageCaches](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

- 筛选属性全部可选：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`（均 String），`Limit`（Integer，查询结果条数上限；官方未给出取值范围，需要精确上限时核对官方定义）。可不带筛选条件查询；结果集可能较大时用 `Limit` 限制条数。
- 返回值：`ImageCacheIds`（镜像缓存 ID 列表）、`ImageCaches`（镜像缓存详情列表），均为列表而非单值。官方定义给出的列表项字段为：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`Progress`、`ContainerGroupId`、`ResourceGroupId`、`ExpireDateTime`、`Images`（镜像列表）、`Events`（拉取镜像事件）。
- 单复数差异：`CreateTime`、`EliminationStrategy`、`FlashSnapshotId`、`ImageCacheSize`、`ImageCacheTags` 是单数查询的返回字段，复数 `ImageCaches` 列表项不含这些字段（依两份官方定义对比）；需要这些详情时用单数查询。两类的属性与返回清单不能互相套用。
- 复数类型公开文档未列出 `RefreshOptions`；需要刷新策略时以官方 schema 核实，不要照搬单数类型写法。

## 依赖与引用方式

- **栈外已有缓存**：ID 由调用方经 String 参数传入，参数不写 `Default` 即表达必填（无默认值又未传值时 ROS 报错）；`Required` 等展示元数据不参与校验，调用方未要求时不添加（细则见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）：

```json
{ "ImageCacheId": { "Ref": "<String参数名>" } }
```

- **同栈先创建后查询**：查询资源的 `ImageCacheId` 用 `Fn::GetAtt` 指向缓存资源，建立隐式依赖（查询在创建之后执行），与声明顺序无关：

```json
{ "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] } }
```

- 输出取详情字段时 `Fn::GetAtt` 指向数据源资源，例如取快照 ID：`{ "Fn::GetAtt": ["<查询逻辑ID>", "SnapshotId"] }`；仅需缓存 ID 时也可直接引用创建资源的 `ImageCacheId`。不要用 `Ref` 指向资源自身代替返回属性，不要把传入的缓存 ID 当作快照 ID，也不要把创建资源的属性（如 `EipInstanceId`）当作数据源输入。
- **条件部署**：缓存创建挂接条件时，同分支依赖它的数据源与相应输出应挂接相同条件，避免条件不成立时引用未创建的资源；“传入 ID 复用、未传 ID 新建”的互补二选一写法见上文“同一模板内：传入 ID 复用，未传 ID 新建”。

## 易错边界

- 数据源只读：ID 不存在或缓存已过期删除时，应创建缓存或改用列表查询，不能指望数据源代为创建。
- 单数数据源不能无 ID 枚举；枚举与筛选属于 `DATASOURCE::ECI::ImageCaches`。
- `SnapshotId`、`FlashSnapshotId`、`Progress` 等只能对数据源取，不是 `ALIYUN::ECI::ImageCache` 的已确认返回值。
