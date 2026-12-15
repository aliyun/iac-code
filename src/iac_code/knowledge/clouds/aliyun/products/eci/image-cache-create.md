# 创建并预热镜像缓存（ALIYUN::ECI::ImageCache）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。官方资源定义：[ALIYUN::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

## 何时采用

镜像首次使用、没有可复用的镜像缓存，或需要自行控制缓存大小、保留期与制作时机时，在栈内用本资源创建。已有可用缓存时优先复用，避免重复制作快照并持续计费（见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)、[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

## 依赖与前提

必填属性（均位于 `Properties` 下）：

- `Image`（List）：要缓存的容器镜像，官方描述列表内为镜像 ID，最多 20 个；列表项具体写法以官方资源文档为准，可经 `Type: Json` 参数用 `Ref` 整体传入，参数值须符合官方列表结构。
- `ImageCacheName`（String）：缓存名称。
- `SecurityGroupId`、`VSwitchId`（String）：已有安全组与交换机，真实 ID 由调用方或用户提供。`VSwitchId` 按 GetResourceType 官方摘要为逗号分隔字符串，最多 10 个（如 `vsw-*,vsw-*`），不是 JSON 列表；公开文档页仅写单个交换机 ID，多交换机写法使用前按实时 schema 核实。

必填项由调用方提供真实值，经无 `Default` 的参数用 `Ref` 逐项绑定到对应属性；上游以专用参数交付某属性值时直接绑定该参数，不再为同一属性另设参数。`EipInstanceId` 为可选 String，只接收已有 EIP 实例 ID，不要把数据源输入 `ImageCacheId` 误作创建属性。

必填性与展示元数据是两层：无 `Default` 又未传值时 ROS 报错，表达“必填且无默认值”省略 `Default` 即可；`Required`、`Label`、`Description`、`Placeholder` 仅前端展示、不参与校验，不要为标记必填加 `Required: true`，调用方限定只用指定字段时参数与输出只保留所需字段、未要求的元数据不添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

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

- `ImageCacheSize`（Integer，可选）：缓存大小，单位 GiB，摘要标注默认 20；镜像总体积较大时显式设置，默认值以实时 schema 为准。
- `RetentionDays`（Integer，可选）：保留天数，到期后缓存过期并被删除；未设置时的 ROS 默认策略未确认，使用前核对资源 schema，不推断。官方提示：未设置保留时长的手动创建缓存会持续产生快照费用，不再使用时应及时手动删除（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- 注意区分：ECI **自动创建**的缓存由系统管理（创建后从未使用 7 天删除；使用过则距上次使用超 30 天删除，见[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)），该策略不是 ROS `RetentionDays` 的默认值。
- 归属属性：`ResourceGroupId`（资源组）、`ZoneId`（可用区），按组织与位置规划填写。

## 输出与引用

已确认的返回属性仅 `ImageCacheId`；`Ref` 对该资源的返回值以官方文档为准。`SnapshotId`、`Progress` 等详情字段须另接 `DATASOURCE::ECI::ImageCache` 查询获取。

局部片段（仅 `Properties` 示意，尖括号为占位符，不是完整模板）：

```json
"Properties": {
  "Image": { "Ref": "<镜像列表Json参数>" },
  "ImageCacheName": { "Ref": "<缓存名称参数>" },
  "SecurityGroupId": { "Ref": "<安全组参数>" },
  "VSwitchId": { "Ref": "<交换机参数>" }
}
```

引用缓存标识：`{ "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }`。

## 首次配置与创建后变更的生效边界

适用场景：业务镜像版本升级、修改既有缓存的 `Image` 列表，或调整缓存名、网络、资源组、仓库凭证等首次创建时确定的配置。本节判断“配置变更能否原地生效”，不是“复用还是新建”的选型（后者见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)）。

**该改动不支持原地更新**：官方资源正文属性表中 `Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`、`EipInstanceId`、`ResourceGroupId`、`ImageRegistryCredential`（及其 `Server`、`UserName`、`Password` 子项）的“允许更新”均为**否**（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。判断方法：先定位要改的属性再查该列，按属性级标注、与变更幅度无关——即使只替换 `Image` 中的一个镜像版本，或把 `Image` 换成新列表，都不会把既有缓存原地刷新成新内容。结论：改模板不能原地生效，须另建并在确认可用后切换引用。

**首次配置即需定稿**：上述属性只能创建时设定，事后改动只能另建；数量上限、容量与公网出口等创建前提见上文。

**变更路径：另建 → 确认制作状态 → 切换引用 → 处置旧缓存。**

1. **另建新缓存**：用目标版本的镜像列表新建一份 `ALIYUN::ECI::ImageCache`（同栈新增逻辑 ID 或另建栈）。另建是新建资源而非补丁更新，必填项与所需可选项须重新提供；仍须满足上文创建前提（镜像与凭证数量上限、公网出口与容量）。新旧缓存各自独立制作快照，要缩短制作时间可评估 `AutoMatchImageCache` 复用镜像层（见上文）。
2. **确认新缓存可用**：本资源已确认输出仅 `ImageCacheId`；制作状态经 `DATASOURCE::ECI::ImageCache` 的 `Progress`（快照创建进度百分比字符串）判断，`100%` 表示制作完成（[DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches)）；开启极速镜像缓存时该进度指标准快照，`FlashSnapshotId` 存在不代表标准快照已完成。查询成功、字段存在或 `RefreshOptions: Always` 刷新成功都不等于制作完成，`SnapshotId` 只用于核对快照标识、不单独证明可用。`Progress` 是查询时点值，默认 `Never` 在栈更新时不重查，须以当前查询结果（显式 `Always` 或重新查询）判断，不能沿用旧进度。再用 `Images` 核对内容确为目标镜像版本，并结合 `ExpireDateTime` 确认未到期；为空时不推断已过期或永久有效，按创建时的保留配置与官方定义核对。查询目标必须指向新缓存——同栈用 `Fn::GetAtt` 引用新缓存逻辑 ID 的 `ImageCacheId`（依赖写法见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)）。OpenAPI 侧以 `Status=Ready` 表示可用，但 `Status` 不在该数据源已确认返回清单内，不能作为 `Fn::GetAtt` 目标。制作未完成、内容不符或已过期时不得进入切换：保持旧引用不动，按上文创建前提排查，可看 `Events` 定位拉取失败。
3. **切换下游引用**：确认可用后，再把数据源查询目标、输出与消费缓存 ID 的下游资源显式切到新 `ImageCacheId`；切换查询目标时按 `RefreshOptions: Always` 重新读取新目标详情，刷新策略与只读保护边界见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。切换后回读下游实际消费的目标 ID，确认已指向新缓存。
4. **处置旧缓存**：切换引用不会删除旧缓存；是否清理由 `RetentionDays` 到期删除或手动删除决定，避免两份快照长期同时计费（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

顺序不可颠倒：先确认新缓存制作完成，再切换下游引用。同一次栈更新里既新增缓存又把下游指向它，不等于“先完成再切换”：隐式依赖只保证查询在创建之后执行，数据源不会等待 `Progress` 到 `100%`。要按制作完成再切换就分两次变更：先只新增缓存资源、下游仍指旧缓存，查询确认完成后再更新模板切换引用；不能分次时由栈外流程确认状态后再切换。不推断自动替换或回退：官方未承诺原地更新，也不假定平台自动替换旧缓存或回退到旧版本；更新时是否触发替换或报错以 ROS 实际更新语义为准，操作上按“显式另建并切换”执行。

区分 ROS 模板更新与栈外 OpenAPI 升级：栈外 [UpdateImageCache](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-updateimagecache) 只支持 `Ready`（创建完成）或 `UpdateFailed`（更新失败）状态的缓存，状态不符报 `ImageCache.IncorrectStatus`；即使不改镜像列表也必须传入 `Image`，否则只刷新 meta 数据、镜像不会更新到最新版本。该手动运维路径不改变“改模板不能原地刷新”的结论，也不会让栈内引用自动替换或回退；ROS 栈管理的缓存仍按“另建→确认→切换→处置”执行。

证据边界：上述“均不允许更新”针对官方资源正文属性表所列属性；`ImageCacheSize`、`RetentionDays`、`AcrRegistryInfo`、`AutoMatchImageCache`、`ZoneId` 等扩展属性来自 GetResourceType 摘要，其“允许更新”标注未在官方资源正文属性表中列出，改动前按实时 schema 核实，不据此推断能否原地更新。

## 易错边界

- `VSwitchId` 写成 JSON 列表是常见错误，正确形式是逗号分隔字符串；`Image`、`ImageRegistryCredential`、`AcrRegistryInfo` 才是列表。
- 创建失败先按容量、公网出口、仓库凭证排查；这些是创建前提，不是创建后可原地更新的配置。
- 不要删除制作过程中的中转 ECI 实例、云盘或生成的快照。
- 不得把数据源的返回字段（如 `SnapshotId`、`FlashSnapshotId`）当作本资源的 `Fn::GetAtt` 目标。
- 镜像版本变化不等于可原地更新；新缓存未制作完成就切换下游引用会指向不可用缓存（见上文生效边界）。
