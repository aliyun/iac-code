# 镜像缓存批量查询筛选（DATASOURCE::ECI::ImageCaches）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页处理不知道缓存 ID 时的批量定位，重点是仅持 `ContainerGroupId` 时它是否可作查询入口，还是只能在返回列表中读取；单查字段、复用判据与引用方式见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，栈更新重查与 `Limit` 截断见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。

## 何时采用

- 不知道镜像缓存 ID，需要先定位候选：用 `DATASOURCE::ECI::ImageCaches` 按官方支持的线索筛选，取回 `ImageCacheIds` 与 `ImageCaches` 列表；列表只用于定位，最终逐个单查完整判据。
- 已知真实 `ImageCacheId`：直接用 `DATASOURCE::ECI::ImageCache` 单查，不要先批量再单查。
- 仅持 `ContainerGroupId`：不能把它当作筛选条件，按下文先补齐受支持线索或真实缓存 ID。

## 查询条件与返回字段是两份清单

官方批量查询正文列出的查询属性只有 `ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`、`Limit`、`RefreshOptions`，全部可选且允许更新；`ContainerGroupId` 只出现在返回的 `ImageCaches` 列表项中，不是官方查询属性，也不是批量查询入口（[官方批量数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)）。

- `Properties` 只写官方列为查询属性的字段；`Fn::GetAtt` 能取到某字段，不代表它能作为筛选条件，返回清单与查询清单不能互相套用。
- `ContainerGroupId` 的正确位置是读取：批量查询成功后从 `ImageCaches` 列表项取值，用于把已查到的缓存与容器组记录对应；它不是 `Properties` 输入，也不能填进 `ImageCacheId`、`ImageCacheName` 或 `SnapshotId` 冒充筛选。
- 该数据源顶层 `Fn::GetAtt` 返回为 `ImageCacheIds` 与 `ImageCaches`；`ContainerGroupId` 是列表项字段，不能作为数据源资源的顶层取值目标。
- 单数 `DATASOURCE::ECI::ImageCache` 也只把 `ContainerGroupId` 列为返回字段，必填输入仍是 `ImageCacheId`（[官方单个数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)）。
- 是否支持某字段以本资源官方定义或实时 schema 为准，不从容器组资源或其他产品页面借同名字段推断。

## 仅有容器组 ID 时的处理顺序

适用场景：调用方只提供 `ContainerGroupId`，需要定位对应的镜像缓存。

1. 先取得受支持线索或真实缓存 ID：向调用方、既有记录或上游流程索要 `ImageCacheId`、`ImageCacheName`、`SnapshotId` 或 `ResourceGroupId`。已知真实缓存 ID 直接单查；只有其他线索时先批量筛候选。
2. 确实只有 `ContainerGroupId` 时，不要把它写入 `Properties`，也不要为它另造同名参数传给数据源。已按受支持条件取得列表后，可在返回的 `ImageCaches` 列表项中比对 `ContainerGroupId` 辅助定位，命中后取该列表项的 `ImageCacheId`，再逐个单查核验 `Images`、`Progress`、`ExpireDateTime` 等完整判据。
3. 宽泛枚举未命中或返回条数达到 `Limit` 不能证明不存在；继续收窄官方支持的筛选条件，或向持有容器组记录的一方取得缓存 ID。是否新建按创建前提与业务需要判断，不以“未找到”为充分依据。
4. 必须按容器组精确检索时，先核对官方 ROS 定义或实时 schema，确认存在该入口后再接入，不要在 ROS 模板里虚构筛选能力。

## 易错边界

- 把 `ContainerGroupId` 从返回列表抄进查询条件，是把返回字段当输入；该写法没有官方依据，不能当作可用筛选。
- 不要把容器组 ID 冒充缓存 ID、快照 ID 或缓存名称；`ImageCacheIds` 是镜像缓存 ID 列表，不是容器组 ID 列表。
- 批量查询只读，不接管缓存生命周期；`RefreshOptions` 只决定栈更新时是否重查。
- 候选可用性以单查结果为准；达到 `Limit` 或宽泛枚举未命中都不等于无可用缓存。
