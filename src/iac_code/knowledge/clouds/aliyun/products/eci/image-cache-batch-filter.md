# 镜像缓存批量查询筛选（DATASOURCE::ECI::ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页处理未知 ID 的批量定位、名称精确/包含取舍、两列表关联、`ContainerGroupId` 边界与批量配置排查；仅按入口接线已知 ID 时不必读本页。单查字段与复用判据见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，栈更新重查与 `Limit` 截断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 何时采用

- 未知 ID：按受支持线索批量筛候选，取 `ImageCacheIds` 与 `ImageCaches`，再按“取得列表之后”逐个单查。
- 已知真实 `ImageCacheId`：默认直接单查；调用方明确指定本批量类型时按其绑定 `ImageCacheId`，不擅自改类型；仅需 ID 列表直接取 `ImageCacheIds`。
- 只有名称线索：不要默认“有名称就能筛出目标”，先按下节分清精确还是包含。
- 仅持 `ContainerGroupId`：它不是查询入口，按下文补齐受支持线索或真实缓存 ID。
- 要把进度、到期等详情与 ID 列表对应：按下文「排障核对」以详情项内 ID 关联，不按下标配对。
- 模板在参数/属性/输出层面报错，或查询成功却筛不到目标：先按下文「配置排查」查接线，再判存在性与缓存状态。

## 名称线索：先确认精确匹配还是包含匹配

官方把 `ImageCacheName` 列为可选查询属性，描述仅为“镜像缓存名称”，未说明精确还是包含匹配（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。先确认调用方要哪一种，再选路径：

| 调用方意图 | 可走的路径 | 不可做的假设 |
| --- | --- | --- |
| 完整名称、要精确命中 | 完整名称作受支持线索批量筛选，命中后按“取得列表之后”核对名称与完整复用判据 | 不据此断言服务端就是精确匹配 |
| 部分名称、要包含匹配 | 先向调用方或既有记录补齐完整名称、`ResourceGroupId`、`SnapshotId` 或真实 `ImageCacheId` 等受支持线索，再批量筛候选并逐个单查 | 不把片段填入 `ImageCacheName` 并期望筛出目标，不假定子串或模糊筛选 |
| 线索补不齐 | 说明匹配语义未证实，向调用方或既有记录索要受支持线索后再定位 | 不虚构包含筛选，也不据未命中断言目标不存在 |

“未证实”不等于已支持，也不等于已证实不支持；确需按部分名称检索，先核对官方 ROS 定义或实时 schema，确认存在该能力后再接入。

## ContainerGroupId 只是返回字段

查询属性全部可选、允许更新，六项清单见[产品入口](knowledge://clouds/aliyun/products/eci/eci.md)资源选择表。`ContainerGroupId` 只出现在返回的 `ImageCaches` 列表项中，不是查询属性；单数 `DATASOURCE::ECI::ImageCache` 也只把它列为返回字段，必填输入仍是 `ImageCacheId`（[官方批量定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)、[官方单数定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。查询清单与返回清单不能互相套用：`Properties` 只写官方查询属性，不另造同名参数；顶层 `Fn::GetAtt` 只取 `ImageCacheIds` 与 `ImageCaches`，`ContainerGroupId` 不能作顶层取值目标，也不能填进 `ImageCacheId`、`ImageCacheName` 或 `SnapshotId` 冒充筛选。字段是否支持以本资源官方定义或实时 schema 为准，不从容器组资源或其他产品页面借同名字段推断。

仅持 `ContainerGroupId` 时按序处理：

1. 向调用方、既有记录或上游流程索要 `ImageCacheId`、完整 `ImageCacheName`、`SnapshotId` 或 `ResourceGroupId`（名称取舍见上节）；已知真实缓存 ID 直接单查，只有其他线索时先批量筛候选。
2. 按受支持条件取得列表后，按下节比对列表项 `ContainerGroupId` 定位；必须按容器组精确检索时，先核对官方 ROS 定义或实时 schema，确认存在该入口后再接入，不虚构筛选能力。

## 取得列表之后

- 在返回的 `ImageCaches` 列表项中比对 `ImageCacheName` 或 `ContainerGroupId` 辅助定位，这是读取返回字段，不是查询能力；命中后取该列表项 `ImageCacheId`，逐个用 `DATASOURCE::ECI::ImageCache` 单查 `Images`、`Progress`、`ExpireDateTime` 等完整判据，候选可用性以单查结果为准。
- 片段未命中、宽泛枚举未命中或条数达到 `Limit`，都不能断言目标不存在；继续收窄受支持条件，或向持有记录的一方取得缓存 ID。是否新建按创建前提与业务需要判断，不是“目标不存在”已获证明。

## 排障核对：ID 列表与详情列表能否按下标配对

适用场景：模板同时输出 `ImageCacheIds` 与 `ImageCaches`，供下游选缓存或核对某份缓存的 `Progress`、`ExpireDateTime`；或排障时想把 ID 列表第 i 项与详情列表第 i 项拼成同一份缓存来判断进度。

官方批量定义的顶层返回只有这两个列表：`ImageCacheIds` 是镜像缓存 ID 列表，`ImageCaches` 是详情列表，详情项自带 `ImageCacheId`，并含 `Progress`、`ExpireDateTime`、`SnapshotId` 等字段；正文未说明两列表按顺序一一对应，也未给出排序或对齐规则（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。按消费方式分别判断：

- **同时消费两列表，选缓存或核对进度、到期**：不得按下标（位置）拼接。模板侧确需详情时直接输出 `ImageCaches` 列表本身，每项自带 `ImageCacheId`，由下游按 ID 取用；不要在模板里用相同下标从两个列表各取一项拼成同一份缓存。以详情项内的 `ImageCacheId` 为关联键，在详情列表中按 ID 值查找匹配项或建映射，把 `Progress`、`ExpireDateTime` 等读数归到对应缓存。第 i 个 ID 与第 i 个详情项可能是不同缓存，错配会把进度或到期安到别的缓存上，进而误复用不可用缓存，或把可用缓存误判为停滞；即使某次返回恰好顺序一致，也不是官方保证。
- **目标 ID 在详情列表中没有对应项**：按缺失处理，不借用相邻项或其他位置的读数补位；收窄受支持条件重筛，或对该 ID 用 `DATASOURCE::ECI::ImageCache` 单查取当前值。
- **仅需 ID**：只取 `ImageCacheIds`，不引入详情列表，也不为“对齐”而同时输出两列表；出现在 ID 列表不证明制作完成或可复用，复用前仍逐个单查核验 `Images`、`Progress`、`ExpireDateTime` 等完整判据，见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
- **排障自检**：对“按下标拼接两列表判断某缓存进度”的写法应拒绝——顺序对应未获官方证实，排障结论不能建立在未证实的顺序假设上；改用项内 `ImageCacheId` 关联，或按该 ID 单查。

“未证实顺序对应”不等于已证实乱序：确需按位置配对，先核对官方定义或 ROS `GetResourceType` 实时 schema 存在明确顺序保证，再据此接线。按项内 ID 关联也只解决读数归属，不证明制作完成或可复用，异常分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)；两列表都是查询时点值，栈更新重查时效与 `Limit` 截断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)，无论是否重查都不按位置拼接。

## 配置排查：报错或筛不到目标时先查接线

适用场景：使用本批量类型的模板在参数、属性或输出层面报错，或查询执行成功却筛不到目标缓存。先按下列顺序排除接线问题，再按缓存状态分诊；顺序颠倒会把模板错误当成“缓存不存在”而重复新建。

1. **先分清字段属于单数还是复数**：本类型六项查询属性全部可选、无必填项，不传 `ImageCacheId` 不构成必填错误；单数 `DATASOURCE::ECI::ImageCache` 的 `ImageCacheId` 必填规则不适用于本类型，反之也不能无 ID 用单数枚举。`Properties` 只写本类型的官方查询属性，不搬单数输入或创建资源属性（[官方批量定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)、[官方单数定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
2. **查询属性的类型与承载参数**：六项查询属性的类型与 ROS 参数承载按[产品入口](knowledge://clouds/aliyun/products/eci/eci.md)资源选择表及「外部输入与真实 ID」核对（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)、[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。本类型查询属性没有列表或对象类型，不为它们声明 `Json` 或 `CommaDelimitedList`；列表、对象用 `Json` 的情形属于创建侧属性，见[创建专题](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
3. **每个筛选值的语义与来源**：`ImageCacheId` 只接受真实镜像缓存 ID，`SnapshotId` 只接受快照 ID，`ResourceGroupId` 只接受资源组 ID，`ImageCacheName` 只接受缓存名称。业务开关、模式或档位类参数的取值是业务枚举，不是上述任何标识，接进筛选属性往往不报类型错误，只表现为筛不到目标。调用方明确指定的绑定按[产品入口](knowledge://clouds/aliyun/products/eci/eci.md)「外部输入与真实 ID」直接 `Ref` 该参数，不另设同义参数，也不改用其他资源的输入；其余参数名可自定，但 `Properties` 的键必须是本类型官方查询属性名。
4. **条件与顶层返回目标**：数据源与消费其返回值的输出挂接同一条件（见产品入口「关键约束与操作判断」）；顶层 `Fn::GetAtt` 只用 `ImageCacheIds` 与 `ImageCaches`，`Progress`、`ExpireDateTime`、`ContainerGroupId` 等详情字段不是顶层目标，只能从详情列表项内取或对该 ID 单查；两列表的关联按「排障核对：ID 列表与详情列表能否按下标配对」以项内 `ImageCacheId` 为准。
5. **接线无误后才谈存在性**：空列表或目标未命中不能证明缓存不存在——名称匹配语义未证实、`Limit` 可能截断、默认 `Never` 可能沿用上次查询结果。按上文名称取舍收窄受支持线索；重查时效、`Limit` 截断与释义来源差异见[刷新专题](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。确无合格候选时，新建依据是业务需要与创建前提。
6. **候选已定位再判状态**：制作进度、到期、淘汰与拉取异常按[排查专题](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)分诊；刷新或反复更新栈只重新读取结果，不能修复类型、绑定或条件错误。

## 易错边界

- 批量只读；`ImageCacheIds` 是镜像缓存 ID 列表，不是容器组 ID 列表，不要把容器组 ID 冒充缓存 ID、快照 ID 或缓存名称。
- 同时消费 `ImageCacheIds` 与 `ImageCaches` 时不按下标拼接，按详情项内 `ImageCacheId` 关联，顺序对应未获官方证实（判据见「排障核对：ID 列表与详情列表能否按下标配对」）。
- `Limit` 截断后的重查与切换见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
