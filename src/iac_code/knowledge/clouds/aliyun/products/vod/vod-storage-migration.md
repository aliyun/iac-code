# 点播存储配置迁移与既有资源保护

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。接入前提见[接入自有 OSS Bucket 作为点播存储](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)，只读查询的输入、刷新策略与返回属性见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 何时进入本页

- 旧接入仍由本栈管理，且必须变更 `ALIYUN::VOD::Storage` 的 `StorageLocation` / `StorageType`：两者官方标注不允许更新，只能经替换更新完成（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)）。
- 只改 `DefaultUpload` 等允许更新的属性属原地更新，不进入本页决策。
- 旧接入由控制台或其他栈管理、本栈只查询：只改数据源输入与下游引用，不要为了迁移新建接入资源去接管其生命周期；查询目标切换是允许更新的原地更新，但默认不刷新，判断见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- `DATASOURCE::VOD::Storage` 只读，任何刷新策略都不能保护接入关系。

## 保护对象与证据边界

- 保护对象分层：ROS 接入资源与云端接入关系、Bucket/对象、媒资注册与播放链路、栈输出与下游引用各不相同；本资源只管理接入关系，不管理 Bucket 生命周期。「解除关联不删 Bucket/文件」只描述控制台手动操作（见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)），不能外推为 ROS 替换/删除后旧接入关系、媒资注册或播放链路仍可用。
- [接入资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)未说明删除/替换时云端接入关系的具体动作，也未说明 `DeletionPolicy=Retain` 是否覆盖替换清理。替换通用语义为删旧建新、物理 ID 变化（[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)），按「旧接入可能被移除、新接入被创建」规划，不承诺一定保留或解除；重要迁移先在测试栈验证实际影响，再操作生产栈。

## 替换开关与预览

- `UpdateStack` 的 `ReplacementOption` 默认 `Disabled`，须显式设为 `Enabled`（控制台在「配置资源栈」步骤启用「替换更新」）；修改更新的优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)）。它只控制是否允许删旧建新，不是保留旧接入关系的策略。
- 提交前用更改集或 `PreviewStack` 预览（[更改集数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)、[PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)）：`Action=Remove` 表示释放资源；`Action=Modify` 且 `Replacement=True`（`RequiresRecreation=Always`、`Evaluation=Static`）删旧建新；`Replacement=False` 不重建；`Replacement=Conditional`（如 `Evaluation=Dynamic`，目标值取决于 `Ref` / `Fn::GetAtt`）执行时才确定是否替换，不能当作安全更新。
- 更改集不检查是否超出账号限制、资源是否支持更新、权限是否足够，这些都会导致更新失败；预览成功不等于执行成功（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。

## 迁移前先核对

- 盘点指向旧逻辑 ID 的 `Ref`、`Fn::GetAtt`、`DependsOn`、`Condition`、栈 `Outputs` 与数据源 `StorageLocation` 绑定，记录旧/新 `StorageLocation`、`StorageType`。替换后逻辑 ID 不变但物理资源已换，引用自动指向新资源，`StorageLocation`、`GroupId` 等返回值随之变化；把旧值固化进自身配置的下游消费方不会自动感知，须逐项更新；移除旧资源前先迁移这些引用，否则引用悬空。
- 核对 `GroupId`、`StorageLocation`、`DefaultUpload`、`StorageAcl`、`StorageUsage` 等输出是否被下游使用；数据源需要最新查询值时显式设 `RefreshOptions: Always`，它只触发重查、不提供删除或替换保护（默认 `Never` 的语义见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
- 核对新 Bucket 仍满足[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)的「接入前提」；旧接入若为默认上传地址（`DefaultUpload: true`），确认新接入的默认上传与上传路由；新地址上的存量媒资仍需注册，新接入不会自动注册旧媒资。并存期新上传落到该地域设为默认的存储（控制台「设为默认」或 `DefaultUpload`），改默认即改上传落点，用数据源的 `DefaultUpload` 核对归属。

## ROS 保护属性与策略怎么选

- **`DeletionPolicy`（资源级）**：取值 `Delete`（默认）/ `Retain`，官方语义只覆盖移除与删栈：移除时 `Delete` 删除资源本身，`Retain` 保留资源本身但脱离该栈管理（[Resources](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。删除整个资源栈时，`Retain` 的资源始终保留，`Delete` 的资源仅当列入 `DeleteStack` 的 `RetainResources` 参数时保留（同页）。对本资源保留的是接入关系，不是 Bucket、对象或媒资；`Retain` 后栈内输出与引用不能继续依赖它。
- **`Retain` 不是替换保护**：官方未承诺替换更新中保留旧接入关系，需要保留时按下文并行迁移；[Resources](https://help.aliyun.com/zh/ros/user-guide/resources) 的资源级属性未定义 `UpdateReplacePolicy`，不要移植其他编排工具的同名属性。
- **移除但保留云端现状（两次生效的更新）**：先只把旧资源 `DeletionPolicy` 改为 `Retain` 并完成该次栈更新、确认生效（已是 `Retain` 则跳过），再在第二次更新中从模板 `Resources` 与相关 `Outputs` 移除该资源；`Retain` 生效前直接删掉资源块，资源本身会被删除。官方流程只承诺保留资源本身，VOD 接入关系是否仍保留需在云端核对（[从资源栈中移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)）。
- **栈策略防误更新**：设栈策略后未显式允许的更新默认拒绝，只写一条 Deny 旧逻辑 ID 会连带拒绝其他资源更新。只保护旧接入时，用 `Allow Update:*`（`Principal: '*'`、`Resource: '*'`）加对 `LogicalResourceId/<旧逻辑ID>` 的 `Deny`，或单条 `Allow Update:*` 配 `NotResource: LogicalResourceId/<旧逻辑ID>`；Deny 覆盖 Allow。`Update:*` 覆盖 `Update:Modify` / `Update:Delete`（把资源从模板移除的更新），`Update:Replace` 保留但暂不支持，不能据此承诺替换保护。策略仅在更新期间生效，是防误操作保障而非访问控制；一经设置不能从栈移除、只能更新，处置旧资源前用 `StackPolicyDuringUpdateBody` / `StackPolicyDuringUpdateURL` 临时放行（仅本次更新生效）或更新策略（[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。
- **栈删除保护**：资源栈级开关，只防止资源栈被删除，不是资源级替换保护（[开启删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）。

## 保留旧关系还是允许删除

- **迁移期需要保留旧接入（灰度切换、回滚窗口、存量媒资仍经旧地址输出）**：保持旧资源输入不变，用新逻辑 ID（或独立栈）接入新地址/类型；先创建并验证新接入，把下游引用与输出切到新资源并验证，再决定旧资源去留：按上述流程以 `Retain` 移出模板（资源本身按 ROS 语义保留，云端接入现状须核验），或确认不再需要后允许删除。
- **保留旧接入且仍要由 ROS 管理**：移栈路径为旧资源设 `Retain` → 从源栈移除（资源保留）→ 导入目标栈（[移动资源](https://help.aliyun.com/zh/ros/user-guide/move-a-resource-between-stacks)）。导入须声明 `DeletionPolicy`（否则导入失败）并给出资源标识属性与真实云端标识值（[导入已有资源](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)）；标识属性用 `GetResourceTypeTemplate` 取模板后 `GetTemplateSummary` 读 `ResourceIdentifierSummaries[].ResourceIdentifiers`，不猜（[获取标识属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)）。截至 2026-12，[官方支持清单](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)未列出 VOD，不能默认导入移栈；清单会扩展，需要时先复核，仍未列出则回退并行接入或 `Retain` 移出后由控制台/API 管理。移栈只改管理归属，不保证云端接入关系与媒资状态。
- **确认旧接入可废弃（无下游引用、存量媒资已迁移或不再使用）**：才允许开启替换更新一次删旧建新，或按 `Delete` 语义移除旧资源；变更前仍完成上述引用与媒资核对，变更后执行下文核验。
- **接入侧与查询侧分步更新**：更新已有栈时，先把数据源输入指向新存储（下游需要最新查询值才显式设 `RefreshOptions: Always`，一次性交付/首次创建不补写），确认输出与下游链路正常，再处置旧接入资源；同一次更新既替换接入又改查询目标，预览判读与失败定位都更难。

## 迁移后云端核验（不保证云端结果）

离线校验、更改集预览、栈事件成功或输出值只证明模板/计划/执行信号，不证明云端 Bucket、接入关系与存量媒资完好。逐项核验：

1. 点播控制台「媒资管理配置 > 存储管理」页或对应 API（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）：新接入存在且地址/类型正确；旧接入按决策保留或解除；默认上传指向符合预期；跨存储核对新旧并存与默认上传归属可用 `DATASOURCE::VOD::Storages`（见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)）。
2. OSS 控制台或 API：旧 Bucket 仍存在、存量对象无异常减少、抽样可访问；此步是兜底核对，不能省略。
3. 点播媒资侧：存量媒资仍可检索、可获取播放地址，转码产物可用；新地址媒资按注册规则可用；新增上传落到预期默认地址。
4. 下游：更新后的输出值与上传、转码、播放链路抽查业务可用。

任一步不符合预期，停止清理与重复替换，先复核预览、资源定义与云端状态，再重评保留/删除；不要继续删除旧接入或旧文件。

## 容易踩的坑

- 在更新场景直接修改 `StorageLocation` / `StorageType`：不支持更新，只能替换且默认关闭；要保留旧接入就保持旧资源输入不变、并行接入新地址，而不是只改输入。
- 把「解除关联不删 Bucket/文件」当成 ROS 替换/删除后接入关系、媒资或播放链路不受影响。
- 保护语义误用：`DeletionPolicy=Retain` 未承诺替换保护，`ReplacementOption=Disabled` 只是不允许替换，栈删除保护是栈级开关，都不是资源级替换保护；栈策略的默认拒绝与写法见上文。
- 未预览 `Remove` / `Replacement`、未核对下游引用与输出就提交变更；或把栈事件替换成功当迁移完成，跳过云端核验。
- 更新已有栈切换查询目标却保留默认 `Never`：栈更新不重查，输出仍是旧存储的值（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)）；`Always` 的取舍与生效范围见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
