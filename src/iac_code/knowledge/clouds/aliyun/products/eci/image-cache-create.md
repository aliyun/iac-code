# 创建并预热镜像缓存（ALIYUN::ECI::ImageCache）

返回产品入口：[弹性容器实例 ECI](knowledge://clouds/aliyun/products/eci/eci.md)。官方资源定义：[ALIYUN::ECI::ImageCache](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

## 何时采用

首次使用镜像、无可复用缓存，或要自行控制缓存大小、保留期与制作时机时，在栈内用本资源创建。已有可用缓存优先复用，避免重复制作快照并持续计费（见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)、[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

## 依赖与前提

必填属性（均位于 `Properties` 下）：

- `Image`（List）：要缓存的容器镜像，官方描述列表内为镜像 ID，最多 20 个；可经 `Type: Json` 参数用 `Ref` 整体传入，值须符合官方列表结构（见官方资源文档）。
- `ImageCacheName`（String）：缓存名称。
- `SecurityGroupId`、`VSwitchId`（String）：已有安全组与交换机。`VSwitchId` 按 GetResourceType 官方摘要为逗号分隔字符串，最多 10 个（如 `vsw-*,vsw-*`），不是 JSON 列表；公开文档页仅写单个 ID，多交换机写法按实时 schema 核实。

必填项由调用方提供真实值，经无 `Default` 的参数用 `Ref` 逐项绑定；上游以专用参数交付某属性值时直接绑定该参数，不再为同一属性另设参数。`EipInstanceId` 为可选 String，只接收已有 EIP 实例 ID，不要把数据源输入 `ImageCacheId` 误作创建属性。

必填性与展示元数据是两层：无 `Default` 又未传值时 ROS 报错，表达“必填且无默认值”省略 `Default` 即可；`Required`、`Label`、`Description`、`Placeholder` 仅前端展示、不参与校验，不要为标记必填加 `Required: true`，调用方限定字段时参数与输出只保留所需字段、未要求的元数据不添加（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

创建过程的产品行为（[CreateImageCache 注意事项](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-createimagecache)）：

- 系统会自动创建一个中转 ECI 实例和一块 ESSD PL1 类型云盘用于制作缓存，创建过程中删除它们会导致缓存创建失败。
- 缓存制作生成对应快照，删除快照会使缓存失效。
- 创建前评估待缓存镜像总大小：超过设置的缓存容量会创建失败。

## 网络与仓库访问决策

- **公网镜像**：需要公网出口。推荐为交换机配置 NAT 网关；否则通过 `EipInstanceId` 绑定弹性公网 IP，二者居其一（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）；拉取失败先查这一前提。
- **私有仓库**：用 `ImageRegistryCredential` 提供登录信息，最多 10 组；列表项含 `Server`（不带 http:// 或 https:// 前缀的仓库地址）、`UserName`、`Password`。阿里云 ACR 的镜像信息可以不填。凭证类参数可按需设置 `NoEcho: true` 避免回显。
- **ACR 企业版自定义域名**：使用自定义域名的 ACR 企业版镜像，须通过 `AcrRegistryInfo` 指定 ACR 实例配置免密，且必须设置 `AcrRegistryInfo.N.InstanceId`（[CreateImageCache 使用建议](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-createimagecache)）；ROS 列表项其余结构以官方资源 schema 核实。
- **复用镜像层加速制作**：`AutoMatchImageCache`（Boolean，可选）开启后，新缓存可复用已有缓存的镜像层加速制作；OpenAPI 侧默认 `false`（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)），ROS 属性默认值以资源 schema 为准。

## 容量与保留期

以下扩展属性来自 GetResourceType 官方摘要，公开文档页未全部列出，启用前按实时 schema 核实：

- `ImageCacheSize`（Integer，可选）：缓存大小，单位 GiB，摘要标注默认 20；镜像总体积较大时显式设置，默认值以实时 schema 为准。
- `RetentionDays`（Integer，可选）：保留天数，到期后缓存过期删除；未设置时的 ROS 默认策略未确认，使用前核对 schema，不推断。官方提示：未设置保留时长的手动创建缓存持续产生快照费用，不再使用时及时手动删除（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。
- ECI **自动创建**的缓存由系统管理（创建后从未使用 7 天删除；使用过则距上次使用超 30 天删除，见[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)），该策略不是 ROS `RetentionDays` 的默认值。
- 归属属性：`ResourceGroupId`（资源组）、`ZoneId`（可用区），按组织与位置规划填写。

## 输出与引用

已确认的返回属性仅 `ImageCacheId`；`Ref` 的返回值以官方文档为准。`SnapshotId`、`Progress` 等详情字段须另接 `DATASOURCE::ECI::ImageCache` 查询获取。

引用缓存标识：`{ "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }`。

## 首次配置与创建后变更的生效边界

适用场景：升级镜像版本、改 `Image` 列表，或调整缓存名、网络、资源组、仓库凭证等创建期配置。“复用还是新建”的选型见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

**该改动不支持原地更新**：官方资源正文属性表中 `Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`、`EipInstanceId`、`ResourceGroupId`、`ImageRegistryCredential`（含 `Server`、`UserName`、`Password`）的“允许更新”均为**否**（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。按属性级标注判断，与变更幅度无关：换一个镜像版本或整份 `Image` 列表都不会原地刷新既有缓存，须另建并在确认可用后切换引用。

**首次配置即需定稿**：上述属性只能创建时设定，前提见上文。

**变更路径：另建 → 确认制作状态 → 切换引用 → 处置旧缓存。**

1. **另建新缓存**：用目标版本的镜像列表新建一份 `ALIYUN::ECI::ImageCache`（同栈新增逻辑 ID 或另建栈）。另建是新建资源而非补丁更新，必填项与所需可选项重新提供并满足上文前提（数量上限、公网出口与容量）；合并多份旧缓存的镜像时先按下节计数拆分。新旧缓存各自独立制作快照，可评估 `AutoMatchImageCache` 复用镜像层缩短制作时间。
2. **确认新缓存可用**：制作状态经 `DATASOURCE::ECI::ImageCache` 判断——`Progress` 到 `100%`（[DescribeImageCaches](https://www.alibabacloud.com/help/zh/eci/developer-reference/api-eci-2018-08-08-describeimagecaches)）、`Images` 为目标镜像版本、`ExpireDateTime` 未到期才算可用，任一不符就保持旧引用不动并按上文前提排查。查询或刷新成功都不等于制作完成；`Progress` 是查询时点值，默认 `Never` 在栈更新时不重查。查询目标必须指向新缓存：同栈用 `Fn::GetAtt` 引用新缓存逻辑 ID 的 `ImageCacheId`；`FlashSnapshotId`、`SnapshotId`、`Events` 等返回字段与 `Status` 误用的分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
3. **切换下游引用**：确认可用后，把数据源查询目标、输出与消费缓存 ID 的下游资源显式切到新 `ImageCacheId`；切换查询目标时按 `RefreshOptions: Always` 重新读取新目标详情（刷新策略与只读保护边界见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)）。切换后回读下游实际消费的目标 ID。
4. **处置旧缓存**：切换引用不会删除旧缓存；清理由 `RetentionDays` 到期或手动删除决定，避免两份快照长期同时计费（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

顺序不可颠倒：先确认制作完成再切换。同一次栈更新里既新增缓存又把下游指向它，不等于“先完成再切换”——隐式依赖只保证查询在创建之后执行，数据源不等待 `Progress` 到 `100%`。因此分两次变更：先只新增缓存、下游仍指旧缓存，确认完成后再更新模板切换引用；不能分次时由栈外流程确认状态后再切换。官方未承诺原地更新，也不假定平台自动替换或回退旧版本，更新时替换还是报错以 ROS 实际语义为准，操作上按“显式另建并切换”执行。

区分栈外 OpenAPI 升级：[UpdateImageCache](https://help.aliyun.com/zh/eci/developer-reference/api-eci-2018-08-08-updateimagecache) 只支持 `Ready`（创建完成）或 `UpdateFailed`（更新失败）状态的缓存，状态不符报 `ImageCache.IncorrectStatus`；即使不改镜像列表也必须传入 `Image`，否则只刷新 meta 数据、镜像不更新到最新版本。该路径不改变“改模板不能原地刷新”的结论，栈内引用也不会自动替换或回退，仍按“另建→确认→切换→处置”执行。

证据边界：“均不允许更新”仅针对官方正文属性表所列属性；`ImageCacheSize`、`RetentionDays`、`AcrRegistryInfo`、`AutoMatchImageCache`、`ZoneId` 等扩展属性来自 GetResourceType 摘要，正文未标注其“允许更新”，改动前按实时 schema 核实，不推断。

## 合并迁移多份旧缓存：镜像清单计数与拆分

把多份旧缓存的镜像重新规划到新缓存（合并或重分组）时，新缓存份数由目标镜像条目数决定，与旧缓存份数或体积无关：

1. **汇总并计数**：ID 不确定先用 `DATASOURCE::ECI::ImageCaches` 筛候选，再逐份用 `DATASOURCE::ECI::ImageCache` 读 `Images`；按业务目标去重汇总成目标清单，给出条目数 N。计数对象是最终 `Image` 条目，不是缓存份数。
2. **按每份 20 个上限拆分**：`Image` 最多缓存 20 个镜像（schema 约束 `Length.Max = 20`）且不允许更新（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)）。上限针对每份缓存的列表，不是多份合计：N ≤ 20 才可合入一份；N > 20 不得合并为单份，也不能靠更新既有缓存追加，须拆成多份、每份 `Image` 不超过 20 个，最少份数为 N/20 向上取整，再按业务或仓库归属分组。拆分在提交模板前完成，不用超限清单试探创建。
3. **每份各自满足前提**：每份是独立 `ALIYUN::ECI::ImageCache`（独立逻辑 ID、各自 `ImageCacheName`），各自满足上文必填项、公网出口（NAT 网关或 `EipInstanceId`）与私有仓库凭证前提，并按该份镜像总大小评估 `ImageCacheSize`；拆分不豁免前提。
4. **逐份确认、逐份切换**：每份按上文“另建 → 确认 → 切换”执行，`Progress` 为 `100%` 且 `Images` 与该份清单一致后，才把消费这部分镜像的下游引用切到对应新 `ImageCacheId`。单数数据源一次只查一份缓存（`ImageCacheId` 为单值），多份承接按份查询与输出。
5. **旧缓存保留条件**：切换引用不删除旧缓存。旧缓存承载的镜像全部被“制作完成且引用已切换”的新缓存覆盖后才可退役（`RetentionDays` 到期或手动删除）；任一承接方未完成、未切换或失败时，保留仍覆盖未迁移镜像的旧缓存。失败份按创建前提修正后另建重试，不靠刷新旧缓存或反复更新栈修复。

规划结论须给出：计数 N、每份 ≤20 的拆分清单（份数不少于 N/20 向上取整，写明各份承接的镜像）、旧缓存保留或退役条件。

## 易错边界

- `VSwitchId` 是逗号分隔字符串，不是 JSON 列表；`Image`、`ImageRegistryCredential`、`AcrRegistryInfo` 才是列表。
- 创建失败先按容量、公网出口、仓库凭证排查；这些是创建前提，不是可原地更新的配置。
