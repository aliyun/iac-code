# 创建并预热镜像缓存（ALIYUN::ECI::ImageCache）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。本页已核对官方正文的常用字段；未列扩展属性、完整属性表或可运行示例时，再查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

## 何时采用

首次使用镜像、无可复用缓存，或需要自行控制容量、保留期与制作时机时创建。已有可用缓存优先复用，避免重复制作快照并持续计费（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。查询顺序、条件复用或刷新见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，制作停滞或复用异常见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。

## 依赖与创建前提

- **必填属性**：`Image`（List，单份最多 20 个，可经 `Type: Json` 参数用 `Ref` 整体传入，值须符合列表结构）、`ImageCacheName`、`SecurityGroupId`（已有安全组）、`VSwitchId`（已有交换机）。`VSwitchId` 为逗号分隔字符串，最多 10 个（如 `vsw-*,vsw-*`），不是 JSON 列表；多交换机写法按实时 schema 核实。
- **公网出口**：拉取公网镜像推荐为交换机配置 NAT 网关，或用 `EipInstanceId` 绑定已有 EIP，二者居其一。
- **私有仓库**：用 `ImageRegistryCredential` 提供登录信息，最多 10 组；列表项含 `Server`（不带 `http://` 或 `https://` 前缀）、`UserName`、`Password`。阿里云 ACR 镜像可不填；使用自定义域名的 ACR 企业版镜像须用 `AcrRegistryInfo` 指定实例并设置 `AcrRegistryInfo.N.InstanceId`（[CreateImageCache](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-createimagecache)）。凭证类参数可按需设置 `NoEcho: true` 避免回显。
- **容量与制作期**：待缓存镜像总大小不得超过 `ImageCacheSize`，超过会创建失败。制作过程自动创建中转 ECI 实例和一块 ESSD PL1 云盘，生成的缓存对应快照；制作期间删除中转资源会导致创建失败，删除快照会使缓存失效。
- **参数接入**：真实资源 ID 与镜像值由调用方提供；必填表达、调用方指定绑定与 `Required`、`Label` 取舍见产品入口「外部输入与真实 ID」，专用参数名不必与 ROS 属性名一致。`EipInstanceId` 是 String 属性，只接收已有 EIP 实例 ID（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）：调用方为它提供专用参数时直接 `Ref` 绑定该参数，承载参数按属性类型补 `String`；业务开关、模式或档位类参数的取值是业务枚举，不是 EIP 实例 ID，不得接进该属性，也不得改用数据源返回的 `ImageCacheId` 或其他资源输入。误接可能通过参数类型检查，但取值不是 EIP 实例 ID，无法满足公网镜像拉取的出口前提；先核对本资源的显式绑定与属性名，再判网络与缓存状态。

## 容量、保留期与归属

- `ImageCacheSize`（Integer，可选）：缓存大小，单位 GiB，官方摘要默认 20；镜像总体积较大时显式设置，默认值以实时 schema 为准。
- `RetentionDays`（Integer，可选）：保留天数，到期后缓存过期删除。未设置时的 ROS 默认策略未确认，使用前核对 schema；未设置保留时长的手动缓存会持续产生快照费用，不再使用时及时清理。
- ECI 自动创建的缓存由系统管理：创建后从未使用 7 天删除，使用过则距上次使用超 30 天删除；该策略不是 ROS `RetentionDays` 的默认值。`ResourceGroupId`、`ZoneId` 分别按资源组与可用区规划；`AutoMatchImageCache`（Boolean，可选）开启后可复用已有缓存镜像层加速制作，OpenAPI 侧默认 `false`，ROS 默认值以 schema 为准。

## 输出与引用

已确认返回属性仅 `ImageCacheId`；`SnapshotId`、`Progress`、`Events` 等详情须用 `DATASOURCE::ECI::ImageCache` 查询。引用缓存 ID 用 `{ "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }`。

## 创建后变更与切换

官方资源摘要仅 `ResourceGroupId` 标注“允许更新”；`Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`、`AcrRegistryInfo`、`AutoMatchImageCache`、`EipInstanceId`、`ImageCacheSize`、`ImageRegistryCredential`、`RetentionDays`、`ZoneId` 标注“不支持更新”（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。镜像版本、名称、网络、仓库、容量、保留期或可用区变更须另建并切换；资源组归属按官方可更新标注处理，例外不扩大到镜像内容或制作配置。“复用还是新建”的固定先后见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

变更路径固定为：

1. 按目标配置另建新缓存，满足上文必填项、网络、仓库与容量前提。
2. 用单数数据源确认 `Progress` 为 `100%` 且 `Images` 与目标清单一致。
3. 确认可用后，把数据源查询目标、输出与下游消费的缓存 ID 显式切到新缓存；切换时按 `RefreshOptions: Always` 重读新目标详情，并回读下游实际消费的缓存 ID（刷新取舍见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)）。
4. 旧缓存先保留；其镜像全部被制作完成且引用已切换的新缓存覆盖后，才可按保留期到期或手动删除退役。

顺序不可颠倒：另建与切换分两次变更；不能分次时，先由栈外流程确认状态后再切换。同一次栈更新既新增缓存又把下游指向它，不等于“先完成再切换”；隐式依赖只保证查询在创建之后执行，不等待 `Progress` 到 `100%`。栈外 [UpdateImageCache](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-updateimagecache) 只支持 `Ready` 或 `UpdateFailed` 状态，且即使不改镜像也必须传 `Image`，否则只刷新元数据、镜像不更新到最新版本；该路径不改变栈内“另建、确认、切换、退役”的操作顺序。

## 合并迁移多份旧缓存

1. ID 不确定先用 `DATASOURCE::ECI::ImageCaches` 筛候选，再逐份单查 `Images`；按业务目标去重汇总，计数对象是最终 `Image` 条目 N，不是旧缓存份数或体积。
2. 每份 `Image` 不超过 20 个。N ≤ 20 可合入一份；N > 20 必须拆成多份，最少份数为 N/20 向上取整，再按业务或仓库归属分组；拆分在提交模板前完成，不用超限清单试探创建。
3. 每份是独立 `ALIYUN::ECI::ImageCache`（独立逻辑 ID 与各自 `ImageCacheName`），并独立满足必填项、公网出口、仓库凭证与容量评估；拆分不豁免任何创建前提。
4. 每份按“另建、确认、切换”执行；`Progress` 为 `100%` 且 `Images` 一致后，才把消费该部分镜像的下游切到对应新 `ImageCacheId`。单数数据源一次只查一份缓存，多份承接按份查询与输出。
5. 旧缓存承载的镜像全部被“制作完成且引用已切换”的新缓存覆盖后才可退役；任一承接方未完成、未切换或失败时，保留仍覆盖未迁移镜像的旧缓存。失败份修正前提后另建重试，不靠刷新旧缓存或反复更新栈修复。

规划结论应给出计数 N、每份不超过 20 个镜像的拆分清单、旧缓存保留或退役条件。

## 易错边界

- `VSwitchId` 是逗号分隔字符串；`Image`、`ImageRegistryCredential`、`AcrRegistryInfo` 才是列表。
- 创建失败先核对容量、公网出口与仓库凭证；这些是创建期前提，不能靠刷新或在既有缓存上改配置修复。
- 不要删除制作中的中转实例、云盘或快照；删除快照会使缓存失效。
