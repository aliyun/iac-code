# 镜像缓存批量候选收敛与下游切换（DATASOURCE::ECI::ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页处理批量查询已经执行后的可选复用分支：把条件关闭、0、1、多份候选收敛为唯一真实 `ImageCacheId`，并决定下游何时切换引用；筛选属性、名称匹配、两列表关联与批量接线排障见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)，单查字段判读见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

## 官方事实与不可默认的选择语义

官方批量定义把 `ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`、`Limit`、`RefreshOptions` 列为可选查询属性，顶层返回 `ImageCacheIds`（ID 列表）与 `ImageCaches`（详情列表），详情项自带 `ImageCacheId` 并含 `Progress`、`ExpireDateTime`、`Images`、`Events` 等字段；该定义未说明返回排序、唯一性、优先级或自动选择规则（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。因此批量命中只证明“存在候选”，不证明“可复用”，也不证明“任选一份都等价”。

- 不得把 `ImageCacheIds` 的首项、列表位置靠前者或随机项当作默认选择。
- 不得把 `Progress` 最高、`ExpireDateTime` 最近或最远等当作优先级；这些只是候选详情字段，官方未把它们定义为选择规则。
- 不得因多份候选名称相同、资源组相同或镜像相近就任选一份；名称匹配语义本身也未获官方证实。
- `Limit` 只限制返回条数，不表达排序、优先级或穷尽性；`Limit: 1` 不能用来制造唯一性。
- 目标镜像清单不是本类型的查询属性，只能在取得候选后按返回 `Images` 比对，不能填进 `Properties` 筛选。
- 调用方明确给出真实 `ImageCacheId` 时按其指定执行；其他业务偏好须转成受支持线索或唯一 ID，模板侧仍不发明排序或优先级。

## 条件关闭与 0/1/多候选分支

数据源、输出和下游消费挂接同一条件；条件关闭或本次未执行查询时，下游不得引用 `ImageCacheIds` 或 `ImageCaches`，保留既有显式绑定或让缺失输入显式失败，不虚构候选（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)）。条件成立后按本次返回的候选份数分支：

| 分支 | 下游能否切换 | 处理 |
| --- | --- | --- |
| 条件关闭或查询未执行 | 不能 | 下游没有任何路径消费批量返回；数据源与消费其返回值的资源/输出同条件。 |
| 0 个候选 | 不能 | 空列表不证明目标不存在：先补齐受支持线索、核对 `Limit` 截断与 `RefreshOptions` 时效，或向调用方索要真实 ID；确需新建时按创建前提另建并确认后再切换。 |
| 1 个候选 | 先不切换 | 该 ID 只是候选。先用 `DATASOURCE::ECI::ImageCache` 单查并核验制作完成、镜像一致且未到期；通过后才可作为被选 ID。 |
| 多个候选 | 不能默认任选 | 按调用方目标镜像清单和受支持线索继续收敛；仍不唯一时索要真实 ID、补线索，或另建确认后再切换。多份候选即使全部合格，也未获官方优先级，不由模板任选。 |

0 个候选或多候选无法收敛时，不得把“批量查询成功”写成“唯一目标已确定”；应明确列出候选数量、已用线索与缺失决策依据。

## 收敛到唯一真实 ID

1. **先收集调用方目标**：目标 `Image` 清单与版本、完整 `ImageCacheName`、`ResourceGroupId`、`SnapshotId`，以及调用方是否已给出真实 `ImageCacheId`。缺失线索先向调用方或既有记录补齐，不虚构包含匹配或排序。
2. **只用受支持筛选**：`Properties` 仅绑定官方批量查询属性；不把容器组 ID、业务开关或其他资源输入冒充缓存 ID、快照 ID、资源组 ID 或缓存名称。
3. **按详情项内 ID 归属**：读取 `ImageCaches` 时以每项自带 `ImageCacheId` 为关联键；不按下标与 `ImageCacheIds` 拼接。若只有 ID 列表而需要详情，对该 ID 单查。
4. **比对业务线索**：候选的 `Images`、`ImageCacheName`、`ResourceGroupId`、`SnapshotId` 等须与调用方要求一致；仅名称或资源组相同不足以证明内容一致。
5. **逐个单查核验**：对收敛后仍剩的候选用 `DATASOURCE::ECI::ImageCache` 查 `Progress`、`Images`、`ExpireDateTime`，并按需核对 `EliminationStrategy`（[官方单数定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。`Progress` 为 `100%`、`Images` 为目标镜像与版本、`ExpireDateTime` 未到期（为空按保留配置核对）才通过。
6. **形成唯一结论**：只剩一份通过核验的候选时，其详情项 `ImageCacheId` 或调用方直接提供的真实 ID 即被选 ID；仍有不止一份通过时，回到上表“多个候选”处理，不任选。被选 ID 来源可追溯：调用方真实 ID、唯一详情项 ID，或新建并确认后的 `ImageCacheId`，不是首项、下标、缓存名称、快照 ID 或另一资源的输入。

单查核验项与异常分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)；`Limit` 与重查时效见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 下游切换前提

- **被选 ID 已唯一且已核验**：下游改绑前必须已经得到唯一真实 `ImageCacheId`，并完成上节单查核验；批量命中、列表非空、首项存在或进度较高都不是切换依据。
- **显式改绑目标**：下游消费的缓存 ID、输出或调用方参数显式切到被选 ID；不要用列表首项、随机候选或未经验证的下标取值代替显式目标。切换后回读下游实际消费的 ID。
- **切换与创建分开**：被选 ID 来自新建缓存时，先另建、确认 `Progress` 为 `100%` 且 `Images` 一致，再切换引用；同一次栈更新既新增又指向不等于先确认后切换，见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
- **刷新只解决读数时效**：切换查询目标或复用前需要当前状态时显式 `RefreshOptions: Always`，但它只在栈更新时重查，不是等待或修复机制，见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
- **旧缓存后处置**：切换引用不删除旧缓存；其镜像全部被制作完成且引用已切换的新缓存覆盖后才可退役，处置顺序见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。

无法唯一确定时停止复用分支：向调用方索要真实 ID、补充受支持线索，或按[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)另建，确认完成后再切换；不得把批量命中本身当作可复用或自动回退依据。

## 易错边界

- 条件关闭却仍输出或引用批量结果，会引用未创建的数据源；数据源与消费点必须同条件。
- 多候选时选首项、进度最高、到期时间最近/最长，都是未获官方证实的取舍；单候选也要先核对目标镜像，不把“返回一条”当唯一性证明。
- 目标镜像清单、业务开关不是 `DATASOURCE::ECI::ImageCaches` 查询属性；`Limit` 只限制返回条数，不表达排序或优先级。
- 若只消费 `ImageCacheIds`，也不要按下标与 `ImageCaches` 拼配详情；需要详情时对该 ID 单查。
