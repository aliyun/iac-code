# 查询与复用已有镜像缓存（DATASOURCE::ECI::ImageCache / ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 配置迁移的决策顺序

适用场景：已有缓存的不可更新配置需调整（镜像清单、版本或创建期变化），判断是否继续用、何时新建与旧缓存处置。官方资源摘要仅 `ResourceGroupId` 标注“允许更新”，镜像、名称、网络、仓库、容量、保留期与可用区等常用属性标注“不支持更新”（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。按固定先后执行，不要先新建再回头查，也不要把刷新当作迁移；命中哪一步再读对应专题。

1. **先判目标配置是否变化**：比对目标 `Image` 清单与版本、缓存名、网络与仓库访问、容量与保留要求；未变才进入第 2 步查询，任一变化直接进入第 3 步新建评估。当前状态与复用判据见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
2. **按是否已知缓存 ID 选查询路径**：已知 ID 直接单查，不要先批量再单查；未知 ID 先按[批量专题](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)确认名称精确/包含取舍与受支持线索，再筛候选并逐个单查。核验 `Images`、`Progress`、`ExpireDateTime`、`EliminationStrategy`，全部通过才只读复用；`EliminationStrategy` 为空是“一直保留”的正常取值、不是未通过，按下文空值判读先给保留语义再完成其余核验；查不到合格候选才进入第 3 步。
3. **确需变更才新建，先满足前提**：另建 `ALIYUN::ECI::ImageCache`；必填项、公网出口、仓库凭证与容量评估，以及合并迁移的计数拆分和另建→确认→切换顺序见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
4. **最后处理旧缓存**：切换引用不删除旧缓存；旧缓存承载的镜像全部被“制作完成且引用已切换”的新缓存覆盖后才可退役，任一承接方未完成或未切换就保留。退役条件与共享保护见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)，快照失效与复用风险见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

补充边界：`ResourceGroupId` 的可更新例外不扩大到镜像内容或制作配置；未列字段按实时 schema 核实。刷新不是续期，删除快照会使缓存失效。同一候选的完整判据以一次单查为准，批量只用于找未知 ID；栈更新重查与切换目标见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 何时采用

镜像缓存已存在（栈外、其他栈或本栈先创建），需要单查返回字段、复用判据、条件复用或配置迁移顺序时读本页；单复数选型与接线字段见产品入口资源选择表，仅按入口接线已知 ID 的查询不必读本页。两类数据源均只读、不创建缓存，需要新预热见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

## 同一模板内：传入 ID 复用，未传 ID 新建

用可选 String 参数承载已有缓存 ID，按“ID 是否为空”构造互补条件，典型约定空字符串表示未提供。

```json
"Conditions": {
  "ReuseImageCache": { "Fn::Not": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] } },
  "CreateImageCache": { "Fn::Equals": [{ "Ref": "<已有缓存ID参数>" }, ""] }
}
```

条件名仅示意；关键是两条件互斥且覆盖全部输入，创建资源、查询数据源与统一取值用同一组条件。`Condition` 控制存在性，`Fn::If` 在同一输出或属性值里二选一（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)）。挂接一一对应：

- 新建资源 `ALIYUN::ECI::ImageCache` 挂 `CreateImageCache`，`Properties` 仍须满足创建前提（见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)）。
- 查询资源 `DATASOURCE::ECI::ImageCache` 挂 `ReuseImageCache`，`ImageCacheId` 用 `Ref` 引用同一已有缓存 ID 参数，只读不创建（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
- 输出与下游用同一 `Fn::If` 统一取缓存 ID，不要声明两个输出让调用方选择；仅需缓存 ID 时复用分支可直接 `Ref` 传入参数，需详情才引入查询资源：

```json
{ "Fn::If": ["<复用条件>", { "Fn::GetAtt": ["<查询逻辑ID>", "ImageCacheId"] }, { "Fn::GetAtt": ["<新建逻辑ID>", "ImageCacheId"] }] }
```

复用分支先按“配置迁移的决策顺序”核验传入 ID；无效或已删除 ID 查询失败，该模式不自动回退新建，需调用方或上层流程处理。漏配互补条件会重复预热计费或引用未创建逻辑 ID；空值与条件哨兵必须一致，改哨兵须同步两个条件。

## DATASOURCE::ECI::ImageCache：按 ID 查询单个缓存

官方定义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

- `ImageCacheId`（必填，String）：目标缓存必须已存在；栈外已有缓存由调用方经 String 参数传入真实 ID，不得虚构，也不能无 ID 枚举；到期删除的缓存无法查询。
- `RefreshOptions`（可选，String）：控制栈更新时是否重查，语义与取舍见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

返回字段（`Fn::GetAtt` 合法目标，共 14 个）的完整清单见[产品入口](knowledge://clouds/aliyun/products/eci/eci.md)资源选择表，依上述官方定义；本页只给字段取舍与判读。

字段取舍：`SnapshotId` 是镜像缓存对应的快照 ID，`FlashSnapshotId` 是本地快照 ID，两者是不同字段，不得混用或替代；`Progress` 为对应快照的创建进度，`100%` 表示制作完成；`Events` 为拉取镜像的事件信息，用于定位拉取环节；`ExpireDateTime` 为到期时间。判断与动作见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

### 淘汰策略为空：先给保留语义，再判复用或退役

适用场景：复用或退役已有缓存时，用 `DATASOURCE::ECI::ImageCache` 按真实 `ImageCacheId` 单查成功，返回的 `EliminationStrategy` 为空。该判读只针对单查返回的这个字段：批量列表项不含 `EliminationStrategy`，列表里没出现该字段不等于策略为空，须先单查取值再判读。官方口径是“默认为空，表示一直保留”（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。判读顺序固定：先给出“一直保留”的保留语义，再说明仍须完成的核验；不因空值直接判缓存不可用，也不停留在语义就判可复用。若只拿到空策略、其余状态未核验，结论只能停在“一直保留，复用或退役待核验”，并列出待核验项，不得直接判可复用、已退役或需续期。

- **空值即一直保留，不是异常信号**：不表示策略缺失、查询失败或缓存不可用，也不表示即将淘汰或必须续期；不要因此再批量查询、另建同配置缓存或为“续期”更新栈。若当前结果是 `RefreshOptions: Never` 沿用的旧查询值，按刷新策略在栈更新时重查，不为空值本身反复重试。
- **空值只解决淘汰维度，不证明制作完成或可复用**：仍须用当前查询结果核对 `Images` 为目标镜像与版本、`Progress` 为 `100%`、`ExpireDateTime` 未到期（为空按下条核对），且目标配置未变化时才只读复用；任一项不满足按“配置迁移的决策顺序”处理，分诊见[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **空值语义只属于 `EliminationStrategy`**：官方正文未给 `Progress`、`Images`、`ExpireDateTime` 定义同样的空值含义；它们为空时不套用“一直保留”，仍按各自判据核验制作进度、镜像清单与到期状态，`ExpireDateTime` 为空按创建保留配置核对。
- **退役同样不由空值决定**：一直保留只说明不会被 `LRU` 自动淘汰，不等于永久可用；到期删除或快照被删除仍会使缓存失效。是否退役按上文决策顺序第 4 步——镜像全部被“制作完成且引用已切换”的新缓存覆盖后才退役；保留期间快照费用持续，不再使用时及时清理。空值不改变 `ExpireDateTime`，也不免除清理判断。
- **不反推创建缺省，区分自动缓存生命周期**：`EliminationStrategy` 是数据源返回字段，其为空不是创建属性 `RetentionDays` 缺省值的证据；`RetentionDays` 未设置只表示模板未显式指定，到期删除与未确认的 ROS 默认见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。ECI 自动创建缓存另有系统回收策略，不是空淘汰策略或 `RetentionDays` 未设置的默认值。除空值与常见 `LRU` 外的其他取值和阈值官方摘录未给出，按官方定义或实时 schema 核实。

## DATASOURCE::ECI::ImageCaches：批量定位

筛选路径、名称精确/包含取舍、`ContainerGroupId` 边界与两列表关联规则见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)；栈更新重查与 `Limit` 截断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。本页只保留单复数差异：

- 批量列表项含 `ImageCacheId`、`ImageCacheName`、`SnapshotId`、`Progress`、`ContainerGroupId`、`ResourceGroupId`、`ExpireDateTime`、`Images`（镜像列表）、`Events`（拉取镜像事件）；顶层输出见产品入口。
- `CreateTime`、`EliminationStrategy`、`FlashSnapshotId`、`ImageCacheSize`、`ImageCacheTags` 是单数查询返回字段，复数列表项不含；需要这些详情时用单数查询。两类属性与返回清单不能互相套用（[批量官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)、[单数官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。

## 依赖与引用方式

- **栈外已有缓存**：ID 由调用方经 String 参数传入，`ImageCacheId` 用 `Ref` 引用该参数；必填表达与 `Required`/`Default` 取舍见产品入口「外部输入与真实 ID」，创建侧接入规则见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)：

```json
{ "ImageCacheId": { "Ref": "<String参数名>" } }
```

- **同栈先创建后查询**：查询资源的 `ImageCacheId` 用 `Fn::GetAtt` 指向缓存资源，建立隐式依赖（查询在创建之后执行），与声明顺序无关：

```json
{ "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] } }
```

- 输出取详情字段时 `Fn::GetAtt` 指向数据源资源，例如 `{ "Fn::GetAtt": ["<查询逻辑ID>", "SnapshotId"] }`；仅需缓存 ID 可直接取创建资源 `ImageCacheId`。不要用 `Ref` 指向资源自身，不要把传入缓存 ID 当作快照 ID，也不要把创建资源属性当作数据源输入。
- **条件部署**：数据源与消费其返回值的输出挂接同一条件（见产品入口「关键约束与操作判断」）；互补二选一写法见上文。

## 易错边界

- 数据源只读：ID 不存在或缓存已过期删除时，应创建缓存或改用列表查询，不能指望数据源代为创建。
- 单数数据源不能无 ID 枚举；枚举与筛选属于 `DATASOURCE::ECI::ImageCaches`。
- `SnapshotId`、`FlashSnapshotId`、`Progress` 等只能对数据源取，不是 `ALIYUN::ECI::ImageCache` 的已确认返回值。
