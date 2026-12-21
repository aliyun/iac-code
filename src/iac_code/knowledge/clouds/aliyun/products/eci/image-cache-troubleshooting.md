# 镜像缓存制作停滞与复用异常排查

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。

## 何时用本页

已拿到 `ImageCacheId`，制作停滞、复用前不确定可用，或查询成功但下游拉取慢/启动失败时用本页。选型、条件复用与刷新见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，创建前提与变更见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。无缓存先按前提新建；ID 不确定先用 `DATASOURCE::ECI::ImageCaches` 筛选。

## 先取当前值，再下判断

1. **确认查询目标就是待判断的那份缓存**：同栈用 `Fn::GetAtt` 指向创建资源的 `ImageCacheId`，栈外由调用方传入真实 ID；判断新缓存时不要让查询仍指向旧缓存。
2. **读当前返回**：用 `DATASOURCE::ECI::ImageCache` 取 `Progress`、`Events`、`SnapshotId`、`FlashSnapshotId`、`ExpireDateTime`、`EliminationStrategy`，必要时加 `Images`、`ImageCacheSize`（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
3. **必须是当前查询结果**：`RefreshOptions` 默认 `Never`，栈更新不会重查；`Always` 也只在栈更新时刷新，不是轮询或等待机制。`Progress` 是查询时点值，旧进度与旧到期时间不能当作现状。隐式依赖只保证查询在创建之后执行，不等待 `Progress` 到 `100%`；创建后立即查到未完成属正常，单次未完成不是故障，持续观察用控制台或 [DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches) 按同一 ID 重查，不为取进度反复更新栈。官方摘录未给出统一停滞时限，不臆造超时。
4. **批量只筛候选，关联按项内 ID**：复数 `ImageCaches` 列表项不含完整判据字段，候选仍须单查后按本页判断。同时输出 `ImageCacheIds` 与 `ImageCaches` 时，不得按下标拼接判断某缓存的进度或到期：顺序对应未获官方证实，按详情项内 `ImageCacheId` 关联或对该 ID 单查（判据见[批量筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)）。

## 分清三件事：查询成功 ≠ 制作完成 ≠ 可复用

- **查询成功**：只说明该 ID 当前存在且可读；返回 `ImageCacheId`、`SnapshotId` 不证明内容正确，`SnapshotId` 仅核对快照标识。
- **制作完成**：以 `Progress`（缓存对应快照的创建进度，百分比字符串）为准，`100%` 表示完成；开启极速镜像缓存时先创建一份临时使用的本地快照再创建标准快照，该进度指**标准快照**（[DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches)）。
- **可复用**：还要求 `Images` 为目标镜像版本、`ExpireDateTime` 未到期、缓存未被淘汰或清理。

三者缺一都不得切换下游引用；数据源只读，刷新或反复更新栈只重新读取状态，不制作快照、不续期、也不修正创建配置。

## 字段 → 判断 → 动作

以下字段均为单缓存查询的返回项（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）：

| 观察到的返回字段 | 判断 | 动作 |
| --- | --- | --- |
| `Progress` 未到 `100%`，`Events` 无拉取异常，重查时进度在推进 | 标准快照仍在制作，镜像体积大时耗时更长 | 继续等待，按同一 ID 重新查询取当前进度；不重复新建同一份缓存，也不提前切换下游引用 |
| `Progress` 长期停在同一值，`Events` 出现拉取报错或反复重试 | 镜像拉取受阻，配置错误不能靠刷新修复 | 按事件消息核对公网出口、仓库凭证、镜像地址与版本、镜像总大小与容量（见下节）；修正配置后**另建**缓存，确认完成再切换，不在既有缓存上改 |
| `Progress` 长期停滞，`Events` 为空或仅正常事件 | 事件无报错不代表制作正常；先排除 `Never` 沿用的旧查询值 | 按下节核对创建前提与中转资源；仍停滞就**另建**、确认完成再切换，勿无限等待或刷新 |
| `FlashSnapshotId` 非空，但 `Progress` 未到 `100%` | 把极速缓存的临时本地快照误当整份缓存完成 | 完成与否只看 `Progress`；`FlashSnapshotId` 与 `SnapshotId` 是不同字段，不互相替代，也不作为完成依据 |
| `FlashSnapshotId` 为空，而业务预期极速能力 | 未取到本地快照，不能据此判定标准缓存不可用 | 仍以 `Progress` 判标准快照；极速缓存的开启条件按官方说明与资源 schema 核实 |
| `Progress` 为 `100%`，但 `Images` 不是目标镜像或版本 | 缓存可用但内容不符 | 换用内容匹配的缓存，或以目标镜像列表另建；`Image` 不允许原地更新，刷新不会改变缓存内容 |
| `ExpireDateTime` 早于当前时间 | 已到期，按保留配置过期删除 | 更换可用缓存或另建；刷新不能续期，保留期由创建时的 `RetentionDays` 决定。该字段为空时不推断已过期或永久有效，按创建时的保留配置与官方定义核对 |
| `EliminationStrategy` 为 `LRU` | 该缓存可被自动删除：镜像缓存数量达到配额限制时，系统自动删除最不常用的 `LRU` 缓存 | 每次复用前重新确认缓存仍能查到且制作完成；关键业务优先用自己创建并显式管理保留期的缓存，不长期依赖可能被淘汰的缓存 |
| `EliminationStrategy` 为空 | 官方含义是一直保留，不因 `LRU` 被淘汰 | 先给保留语义，再按下文校验顺序核对进度、镜像、到期与快照；不等于永久可用 |
| `Progress` 已完成且未到期，但缓存突然不可用 | 优先怀疑对应快照被删除 | 按创建侧排查（制作期的中转实例、云盘与生成的快照不可删除），必要时另建，见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md) |
| 查询直接失败（ID 不存在或已被删除） | 缓存已不可用，不是“进度慢” | 用 `DATASOURCE::ECI::ImageCaches` 筛选可用缓存或另建；数据源不会代为创建，也不会自动回退到新建 |

`Events` 定位拉取环节。OpenAPI 事件项含 `Type`、`Reason`、`Message`、`FirstTimestamp`、`LastTimestamp`、`Count`、`Name` 等；官方示例 `Type: Normal`、`Reason: Started` 等仅为常见示例，不是完整枚举。失败原因读 `Reason`/`Message`，`Count` 与两个时间戳判断是否反复重试；`Events` 为空或仅正常事件不证明拉取成功，完成仍以 `Progress` 为准，事件条数不等于进度。ROS 侧列表项结构按官方 schema 核实（[DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches)）。控制台详情页可看状态与事件，状态“创建完成”才表示成功（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

## 拉取事件指向的核对方向

`Events` 指向拉取问题或进度长期停滞时按下列方向核对，它们都是**创建期前提**，修正须落到另建的新缓存：

1. **公网出口**：拉取公网镜像须为交换机配置 NAT 网关，或用 `EipInstanceId` 绑定已有 EIP，二者居其一。
2. **仓库凭证**：私有仓库用 `ImageRegistryCredential`（`Server` 不带 `http://` 或 `https://` 前缀）；使用自定义域名的 ACR 企业版镜像须配 `AcrRegistryInfo` 并设置其 `InstanceId`。
3. **镜像与容量**：核对镜像地址与版本是否可拉取；待缓存镜像总大小超过 `ImageCacheSize` 会创建失败。

同时确认制作期间自动创建的中转 ECI 实例、云盘与生成的快照未被删除：删除中转资源会导致创建失败，删除快照会使缓存失效。数量上限、列表项写法与完整创建前提见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。修正只能落到**新缓存**，另建与切换的分次顺序见下文“动作边界”。

## 复用前校验顺序

1. 查得到：ID 真实，缓存未被删除或到期清理。
2. 当前查询的 `Progress` 为 `100%`。
3. `Images` 为目标镜像与标签。
4. `ExpireDateTime` 未到期；为空时按创建时的保留配置核对，不臆断。
5. `EliminationStrategy` 为空即一直保留；为 `LRU` 时接受可能被自动删除的风险，或改用一直保留的缓存。
6. 下游确实消费该缓存 ID：切换后回读实际引用目标。

任一项不满足即不复用、不切换。更换时先用 `DATASOURCE::ECI::ImageCaches` 按名称、资源组等筛候选 ID，逐个按本页判断；达到 `Limit` 时按[刷新专题](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)处理边界，仍无合格候选才另建。ECI 自动创建缓存的系统回收策略与 `RetentionDays` 区别、旧缓存处置见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

## 动作边界：这些都不是修复

- **反复刷新或反复更新栈**：只重新读取结果，不推进制作、不续期、不重建缓存。
- **查询成功、已有缓存 ID、字段存在**：只证明记录存在，不证明制作完成或可复用。
- **原地改配置**：镜像、名称、网络、仓库、容量、保留期或可用区等官方标注不可更新的创建配置须另建修正；`ResourceGroupId` 的可更新例外不扩大到制作配置，刷新不能修复。
- **先切换后确认**：按“另建 → 确认完成 → 切换引用 → 处置旧缓存”分两次变更执行；同一次栈更新既新增缓存又把下游指向它，不等于“先完成再切换”，未确认完成就切换会指向不可用缓存。完整顺序与生效边界见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
- **删除制作中的中转实例、云盘或快照来“重置”缓存**：会导致创建失败或缓存失效。
- **用 `Status` 作 `Fn::GetAtt` 目标**：OpenAPI 侧以 `Status=Ready` 表示可用，但 `Status` 不在该数据源已确认返回清单内，不能作为 `Fn::GetAtt` 目标。
- **据 OpenAPI 参数名推断 ROS 可配属性**：创建资源的官方属性摘要未列出淘汰策略与极速开关，需要这些能力时按官方资源定义或实时 schema 核实，不推断。

## 与模板侧错误的区分

报错若发生在参数或属性层面，先分清是模板问题还是缓存状态问题：单数数据源输入只有 `ImageCacheId`（必填）与 `RefreshOptions`（可选）；复数 `ImageCaches` 六项全可选，输出只能取各自返回清单内的属性，创建资源已确认输出仅 `ImageCacheId`。外部输入的必填表达、参数字段取舍与 `Fn::GetAtt` 取值见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，创建侧属性与生效边界见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)；确认模板无误后再回到上文按缓存状态分诊。

## 核实入口

- 单缓存返回字段与含义：[DATASOURCE::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。
- 进度与标准快照、本地快照、`LRU` 淘汰与事件项结构：[DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches)。
- 控制台状态与事件、快照费用与自动创建缓存的清理：[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)。
- 官方摘录未给出的取值（如 `Events` 的完整事件类型、`EliminationStrategy` 除空与 `LRU` 外的取值、淘汰阈值）不推断，按官方定义或 ROS `GetResourceType` 实时 schema 核实；文档或元数据查询临时失败时按已确认事实继续，不据此断言字段不受支持。
