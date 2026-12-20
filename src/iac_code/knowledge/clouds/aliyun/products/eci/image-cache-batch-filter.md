# 镜像缓存批量查询筛选（DATASOURCE::ECI::ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页处理未知 ID 的批量定位、名称精确/包含取舍与 `ContainerGroupId` 边界；仅按入口接线已知 ID 时不必读本页。单查字段与复用判据见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，栈更新重查与 `Limit` 截断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 何时采用

- 未知 ID：按受支持线索批量筛候选，取 `ImageCacheIds` 与 `ImageCaches`，再按“取得列表之后”逐个单查。
- 已知真实 `ImageCacheId`：默认直接单查；调用方明确指定本批量类型时按其绑定 `ImageCacheId`，不擅自改类型；仅需 ID 列表直接取 `ImageCacheIds`。
- 只有名称线索：不要默认“有名称就能筛出目标”，先按下节分清精确还是包含。
- 仅持 `ContainerGroupId`：它不是查询入口，按下文补齐受支持线索或真实缓存 ID。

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

## 易错边界

- 批量只读；`ImageCacheIds` 是镜像缓存 ID 列表，不是容器组 ID 列表，不要把容器组 ID 冒充缓存 ID、快照 ID 或缓存名称。
- `Limit` 截断后的重查与切换见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
