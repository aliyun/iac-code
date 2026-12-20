# 查询与复用已有镜像缓存（DATASOURCE::ECI::ImageCache / ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 配置迁移的决策顺序

适用场景：已有缓存因创建属性不可更新而需调整配置（镜像清单、版本或创建期变化），判断是否继续用、何时新建与旧缓存处置。官方正文所列创建属性的“允许更新”均为否（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)），按固定先后执行：不要先新建再回头查，也不要把刷新当作迁移；本节即完整决策索引，命中哪一步再读对应小节。

1. **先判目标配置是否变化**：比对目标 `Image` 清单与版本、缓存名、网络与仓库访问、容量与保留要求；未变才进入第 2 步查询，任一变化直接进入第 3 步新建评估。当前状态与复用判据见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
2. **按是否已知缓存 ID 选查询路径**：已知 ID 直接单查，不要先批量再单查；未知 ID 先批量筛选再逐个单查；核验 `Images`、`Progress`、`ExpireDateTime`、`EliminationStrategy`，全部通过才只读复用，查不到合格候选才进入第 3 步。单查字段见下文；批量见复数数据源节；分诊见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
3. **确需变更才新建，先满足前提**：另建 `ALIYUN::ECI::ImageCache`，必填 `Image`（单份最多 20 个）、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`；公网镜像须 NAT 网关或 `EipInstanceId`，私有仓库须 `ImageRegistryCredential`（阿里云 ACR 镜像可不填），镜像总大小不超过容量。新建前提、合并迁移计数拆分、另建→确认→切换顺序见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
4. **最后处理旧缓存**：切换引用不删除旧缓存；旧缓存承载的镜像全部被“制作完成且引用已切换”的新缓存覆盖后才可退役；任一承接方未完成或未切换就保留。退役条件与共享保护见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)；快照失效与复用风险见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

补充边界：`ImageCacheSize`、`RetentionDays` 等扩展属性是否可更新官方正文未标注，按实时 schema 核实；刷新不是续期，删除快照会使缓存失效。同一候选完整判据以一次单查为准，批量仅用于找未知 ID；栈更新重查与切换目标见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 何时采用

镜像缓存已存在（栈外、其他栈或本栈先创建），需要读取详情或发现可用缓存时使用数据源。两类数据源均只读、不创建缓存；需要新预热时见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

选型：已知 ID 取单个详情用 `DATASOURCE::ECI::ImageCache`；不知道 ID 先用 `DATASOURCE::ECI::ImageCaches` 筛选，拿到 ID 后再单查完整详情。仅需缓存 ID 直接取创建资源 `ImageCacheId`，不必引入数据源。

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

漏配互补条件会重复预热计费或引用未创建逻辑 ID；空值与条件哨兵必须一致，改哨兵须同步两个条件。

## DATASOURCE::ECI::ImageCache：按 ID 查询单个缓存

官方定义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

- `ImageCacheId`（必填，String）：目标缓存必须已存在；栈外已有缓存由调用方经 String 参数传入真实 ID，不得虚构，也不能无 ID 枚举；到期删除的缓存无法查询。
- `RefreshOptions`（可选，String）：控制栈更新时是否重查；语义与取舍见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

返回字段（`Fn::GetAtt` 合法目标，共 14 个，依官方定义）：`ContainerGroupId`、`CreateTime`、`EliminationStrategy`、`Events`、`ExpireDateTime`、`FlashSnapshotId`、`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`ImageCacheTags`、`Images`、`Progress`、`ResourceGroupId`、`SnapshotId`。

字段取舍：

- `SnapshotId` 是镜像缓存对应的快照 ID；`FlashSnapshotId` 是本地快照 ID。两者是不同字段，按需求选取，不得混用或替代。
- `Progress` 为对应快照的创建进度，`100%` 表示制作完成；`Events` 为拉取镜像的事件信息，用于定位拉取环节；`ExpireDateTime` 为到期时间。判断和动作见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

### 淘汰策略为空：复用还是新建

适用场景：已拿到真实 `ImageCacheId`，用 `DATASOURCE::ECI::ImageCache` 单查成功，返回的 `EliminationStrategy` 为空。官方口径是“默认为空，表示一直保留”（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。

- **空值不是失效，也不是必须新建**：按官方口径理解为默认保留，不是字段缺失、查询失败或缓存不可用；不要因此再批量查询或另建同配置缓存。已知 ID 时一次单查已含完整判据；若当前结果是 `RefreshOptions: Never` 沿用的旧查询值，按刷新策略在栈更新时重查，不为空值本身反复重试。
- **空值只解决淘汰维度，不单独证明可复用**：仍须用当前查询结果核对 `Images` 为目标镜像与版本、`Progress` 为 `100%`、`ExpireDateTime` 未到期，且目标配置未变化时才只读复用。任一项不满足时先按“配置迁移的决策顺序”处理：制作未完成、镜像不符或到期分别按[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)分诊；配置已变化或查不到合格候选才评估新建，不能仅凭空值新建。
- **与保留期、自动缓存生命周期区分**：`EliminationStrategy` 是数据源返回字段；`RetentionDays` 是创建侧保留天数属性，未设置只表示模板未显式指定，其 ROS 默认与到期行为须按实时 schema 核实；ECI 自动创建缓存另有系统回收策略，不是空淘汰策略或 `RetentionDays` 未设置的默认值。空值不改变 `ExpireDateTime`，也不免除快照费用与不再使用后的清理判断。除空值与常见 `LRU` 外的其他取值和阈值官方摘录未给出，按官方定义或实时 schema 核实。

## DATASOURCE::ECI::ImageCaches：批量查询与筛选

官方定义：[DATASOURCE::ECI::ImageCaches](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

- 查询属性全部可选且官方标注允许更新：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`（均 String），`Limit`（Integer，结果条数上限；官方未给出默认值、取值范围或排序）。结果集较大时用 `Limit` 限制条数；达到上限不能认定穷尽，处理见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
- `ContainerGroupId` 仅是返回字段、不可作查询条件；见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)。
- 返回值：`ImageCacheIds`（ID 列表）、`ImageCaches`（详情列表），均为列表而非单值。列表项字段为：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`Progress`、`ContainerGroupId`、`ResourceGroupId`、`ExpireDateTime`、`Images`（镜像列表）、`Events`（拉取镜像事件）。
- 单复数差异：`CreateTime`、`EliminationStrategy`、`FlashSnapshotId`、`ImageCacheSize`、`ImageCacheTags` 是单数查询的返回字段，复数 `ImageCaches` 列表项不含这些字段（依两份官方定义对比）；需要这些详情时用单数查询。两类的属性与返回清单不能互相套用。
- `RefreshOptions`（String，可选）：资源栈更新时是否重查；批量列表时效性、筛选条件变更与 `Limit` 上限边界见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 依赖与引用方式

- **栈外已有缓存**：ID 由调用方经 String 参数传入，参数不写 `Default` 即表达必填（未传值时 ROS 报错），这已是“必填且无默认值”的完整表达；`Required` 仅前端展示、不参与校验，不要为“保险”补写 `Required: true`，需求限定字段时它就是多余字段（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，创建侧接入规则见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）：

```json
{ "ImageCacheId": { "Ref": "<String参数名>" } }
```

- **同栈先创建后查询**：查询资源的 `ImageCacheId` 用 `Fn::GetAtt` 指向缓存资源，建立隐式依赖（查询在创建之后执行），与声明顺序无关：

```json
{ "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] } }
```

- 输出取详情字段时 `Fn::GetAtt` 指向数据源资源，例如 `{ "Fn::GetAtt": ["<查询逻辑ID>", "SnapshotId"] }`；仅需缓存 ID 可直接取创建资源 `ImageCacheId`。不要用 `Ref` 指向资源自身，不要把传入缓存 ID 当作快照 ID，也不要把创建资源属性当作数据源输入。
- **条件部署**：缓存创建挂接条件时，同分支依赖它的数据源与相应输出应挂接相同条件，避免条件不成立时引用未创建的资源；互补二选一写法见上文“同一模板内：传入 ID 复用，未传 ID 新建”。

## 易错边界

- 数据源只读：ID 不存在或缓存已过期删除时，应创建缓存或改用列表查询，不能指望数据源代为创建。
- 单数数据源不能无 ID 枚举；枚举与筛选属于 `DATASOURCE::ECI::ImageCaches`。
- `SnapshotId`、`FlashSnapshotId`、`Progress` 等只能对数据源取，不是 `ALIYUN::ECI::ImageCache` 的已确认返回值。
