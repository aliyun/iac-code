# 创建并预热镜像缓存（ALIYUN::ECI::ImageCache）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。官方资源定义：[ALIYUN::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

## 何时采用

镜像首次使用、没有可复用的镜像缓存，或需要自行控制缓存大小、保留期与制作时机时，在栈内用本资源创建。已有可用缓存时优先复用（见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)）：镜像缓存对应一份快照，保留期间产生快照费用，重复制作徒增成本（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

## 依赖与前提

必填属性（均位于 `Properties` 下）：

- `Image`（List）：要缓存的容器镜像，官方描述列表内为镜像 ID，最多 20 个；列表项具体写法以官方资源文档为准，可经 `Type: Json` 参数用 `Ref` 整体传入，参数值须符合官方列表结构。
- `ImageCacheName`（String）：缓存名称。
- `SecurityGroupId`、`VSwitchId`（String）：已有安全组与交换机，真实 ID 由调用方或用户提供。`VSwitchId` 按 GetResourceType 官方摘要为逗号分隔字符串，最多 10 个（如 `vsw-*,vsw-*`），不是 JSON 列表；公开文档页仅写单个交换机 ID，多交换机写法使用前按实时 schema 核实。

创建过程的产品行为（[CreateImageCache 注意事项](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-createimagecache)）：

- 系统会自动创建一个中转 ECI 实例和一块 ESSD PL1 类型云盘用于制作缓存，创建过程中删除它们会导致缓存创建失败。
- 缓存制作生成对应快照，删除快照会使缓存失效；排查“缓存突然失效”时先检查快照是否被清理。
- 创建前评估待缓存镜像总大小：超过设置的缓存容量会创建失败。

## 网络与仓库访问决策

- **公网镜像**：需要公网出口。推荐为交换机配置 NAT 网关；否则通过 `EipInstanceId` 绑定弹性公网 IP，二者居其一（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。公网镜像拉取失败先排查这一前提。
- **私有仓库**：用 `ImageRegistryCredential` 提供仓库登录信息，最多 10 组；列表项含 `Server`（不带 http:// 或 https:// 前缀的仓库地址）、`UserName`、`Password`。阿里云 ACR 的镜像信息可以不填。凭证类参数可按需设置 `NoEcho: true` 避免回显。
- **ACR 企业版自定义域名**：使用自定义域名的 ACR 企业版镜像，需通过 `AcrRegistryInfo` 指定 ACR 实例配置免密，且必须设置 `AcrRegistryInfo.N.InstanceId`（[CreateImageCache 使用建议](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-createimagecache)）；ROS 列表项其余内部结构以官方资源 schema 核实。
- **复用镜像层加速制作**：`AutoMatchImageCache`（Boolean，可选）开启后，新缓存可复用已有缓存的镜像层，加快制作速度；OpenAPI 侧默认 `false`（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)），ROS 属性默认值以资源 schema 为准。

## 容量与保留期

以下扩展属性来自 GetResourceType 官方摘要，公开文档页未全部列出，启用前按实时 schema 核实：

- `ImageCacheSize`（Integer，可选）：缓存大小，单位 GiB，摘要标注默认 20；镜像总体积较大时显式设置。用户明确选择的规格即使等于默认值也应显式写入。
- `RetentionDays`（Integer，可选）：保留天数，到期后缓存过期并被删除；未设置时的 ROS 默认策略在离线摘要中被截断，使用前核对资源 schema，不推断。官方提示：未设置保留时长的手动创建缓存会持续产生快照费用，不再使用时应及时手动删除（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- 注意区分：ECI **自动创建**的缓存由系统管理（创建后从未使用 7 天删除；使用过则距上次使用超 30 天删除，见[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)），该策略不是 ROS `RetentionDays` 的默认值。
- 归属属性：`ResourceGroupId`（资源组）、`ZoneId`（可用区），按组织与位置规划填写。

## 输出与引用

已确认的返回属性仅 `ImageCacheId`；`Ref` 对该资源的返回值以官方文档为准。`SnapshotId`、`Progress` 等详情字段须另接 `DATASOURCE::ECI::ImageCache` 查询获取。

最短局部片段（仅 `Properties` 示意，尖括号为占位符，不是完整模板）：

```json
"Properties": {
  "Image": { "Ref": "<镜像列表Json参数>" },
  "ImageCacheName": { "Ref": "<缓存名称参数>" },
  "SecurityGroupId": { "Ref": "<安全组参数>" },
  "VSwitchId": { "Ref": "<交换机参数>" }
}
```

引用缓存标识：`{ "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }`。

## 易错边界

- `VSwitchId` 写成 JSON 列表是常见错误，正确形式是逗号分隔字符串；`Image`、`ImageRegistryCredential`、`AcrRegistryInfo` 才是列表。
- 镜像总大小超容量、公网镜像无公网出口，是创建失败的两类常见原因；先核对容量与网络，再排查其他配置。
- 不要删除制作过程中的中转 ECI 实例、云盘或生成的快照。
- 不得把数据源的返回字段（如 `SnapshotId`、`FlashSnapshotId`）当作本资源的 `Fn::GetAtt` 目标。
- 被截断或本页未确认的默认值与列表项结构（`RetentionDays` 默认策略、`AcrRegistryInfo` 列表项），以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)或 ROS/GetResourceType 核实，不凭 API/SDK 参数名推断 ROS 层级。
