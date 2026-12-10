# 查询与复用已有镜像缓存（DATASOURCE::ECI::ImageCache / ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 何时采用

镜像缓存已存在（栈外、其他栈或本栈先创建），需要读取详情或发现可用缓存时使用数据源。两类数据源均只读、不创建缓存；需要新预热时见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

选型：已知缓存 ID、要单个缓存的详情，用 `DATASOURCE::ECI::ImageCache`；不知道 ID、要按条件筛选或批量获取，用 `DATASOURCE::ECI::ImageCaches`，拿到 ID 后再用单数查询取完整详情。只需要缓存 ID 时，直接对创建资源取 `ImageCacheId` 即可，不必引入数据源。

## DATASOURCE::ECI::ImageCache：按 ID 查询单个缓存

官方定义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

- `ImageCacheId`（必填，String）：目标缓存必须已存在；查询栈外已有缓存时由调用方经 String 参数传入真实 ID，不得虚构，也不能无 ID 自动枚举。到期被删除的缓存无法查询。
- `RefreshOptions`（可选，String）：资源栈更新时的刷新策略，`Never`（默认值，更新时不刷新数据源）或 `Always`（更新时始终刷新）。缓存状态（如 `Progress`）随时间变化，需要在每次栈更新时拿到最新状态才选 `Always`。

返回字段（`Fn::GetAtt` 合法目标，共 14 个，依官方定义）：`ContainerGroupId`、`CreateTime`、`EliminationStrategy`、`Events`、`ExpireDateTime`、`FlashSnapshotId`、`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`ImageCacheTags`、`Images`、`Progress`、`ResourceGroupId`、`SnapshotId`。

字段取舍：

- `SnapshotId` 是镜像缓存对应的快照 ID；`FlashSnapshotId` 是本地快照 ID。两者是不同字段，按需求选取，不得混用或互相替代。
- `Progress` 为缓存对应快照的创建进度，可用于判断缓存是否制作完成、排查创建卡顿；`EliminationStrategy` 为淘汰策略，默认为空表示一直保留；`ExpireDateTime` 为到期时间。复用旧缓存前用后两者确认缓存仍然有效。

## DATASOURCE::ECI::ImageCaches：批量查询与筛选

官方定义：[DATASOURCE::ECI::ImageCaches](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

- 筛选属性全部可选：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`（均 String），`Limit`（Integer，查询结果条数上限；官方未给出取值范围，需要精确上限时核对官方定义）。可不带筛选条件查询；结果集可能较大时用 `Limit` 限制条数。
- 返回值：`ImageCacheIds`（镜像缓存 ID 列表）、`ImageCaches`（镜像缓存详情列表），均为列表而非单值。官方定义给出的列表项字段为：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`Progress`、`ContainerGroupId`、`ResourceGroupId`、`ExpireDateTime`、`Images`（镜像列表）、`Events`（拉取镜像事件）。
- 单复数差异：`CreateTime`、`EliminationStrategy`、`FlashSnapshotId`、`ImageCacheSize`、`ImageCacheTags` 是单数查询的返回字段，复数 `ImageCaches` 列表项不含这些字段（依两份官方定义对比）；需要这些详情时用单数查询。两类的属性与返回清单不能互相套用。
- 复数类型公开文档未列出 `RefreshOptions`；需要刷新策略时以官方 schema 核实，不要照搬单数类型写法。

## 依赖与引用方式

- **栈外已有缓存**：ID 由调用方经 String 参数传入：

```json
{ "ImageCacheId": { "Ref": "<String参数名>" } }
```

- **同栈先创建后查询**：查询资源的 `ImageCacheId` 用 `Fn::GetAtt` 指向缓存资源，建立隐式依赖（查询在创建之后执行），与声明顺序无关：

```json
{ "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] } }
```

- 输出取详情字段时 `Fn::GetAtt` 指向数据源资源，例如取快照 ID：`{ "Fn::GetAtt": ["<查询逻辑ID>", "SnapshotId"] }`；仅需缓存 ID 时也可直接引用创建资源的 `ImageCacheId`。
- **条件部署**：缓存创建挂接条件时，依赖它的数据源与相应输出应挂接相同条件，避免条件不成立时引用未创建的资源。

## 易错边界

- 数据源只读：ID 不存在或缓存已过期删除时，应创建缓存或改用列表查询，不能指望数据源代为创建。
- 单数数据源不能无 ID 枚举；枚举与筛选属于 `DATASOURCE::ECI::ImageCaches`。
- `SnapshotId`、`FlashSnapshotId`、`Progress` 等只能对数据源取，不是 `ALIYUN::ECI::ImageCache` 的已确认返回值。
