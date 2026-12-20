# 既有加速 IP 纳管与迁移保护

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。本页处理 `ALIYUN::GA::BasicAccelerateIp` 既有 IP 的现状盘点、纳管、所属实例/加速地域变更与替换保护；资源选择、两项 ID 契约与按意图排列的查阅路径见[基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)，只改模板表达或仅新增加速 IP 时不必读本页。仅换终端节点绑定见[基础型绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)。

## 现状盘点与分支判定

纳管或所属变更才需要本页。先按真实查询核对现状并逐项确认授权，再选分支；不为通过模板校验重建既有对象，也不把提交模板当作云端已接管或已替换的承诺。只读查询成功不代表有导入、更新、删除或替换权限。

**查询顺序有依赖**（接口入口见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)；同一请求已有有效 ID 与现状清单复用，缺失、冲突或被本次变更作废才重查）：

1. 两项所属 ID 已确认且未变化则复用；缺失、冲突或跨实例才调 `GetBasicAccelerator` 核对实例并取得加速地域实例 ID。
2. 对每个 `IpSetId` 调 `ListBasicAccelerateIps`（必填 `RegionId`、`IpSetId`，不能只凭实例 ID 列举全部加速 IP），记录 `AccelerateIpId`、`AcceleratorId`、`State`，区分“云端已有 IP”与“待新建 IP”。
3. `ListBasicAccelerateIpEndpointRelations` 按 `AcceleratorId`（可用 `AccelerateIpId` 过滤）核对下游绑定。
4. 需要终端节点明细时再调 `ListBasicEndpoints`（必填 `EndpointGroupId`，缺该 ID 先向调用方确认或查当前 API 文档，不猜测）。

三个列表接口均必填 `RegionId`，沿 `NextToken` 取全分页后再判存在性，不据首页空结果断言无资源。授权须覆盖加速 IP、所属实例、加速地域、绑定与终端节点；未授权对象保持原值，不顺带创建、变更或删除。

- 云端已有该 IP、两类所属 ID 与现值一致 → 分支一，仅纳管。
- 目标 `AcceleratorId` 或 `IpSetId` 与现值不同 → 分支二，所属变更。
- 两类所属 ID 不变、只改 IP 与终端节点的关联 → 分支三，仅换绑定。
- 真实查询确认云端尚无该 IP → 直接新建，两项 ID 取自查询或上游资源返回。

### 分支一：仅把既有加速 IP 纳入模板

- 纳管云端已有 IP，不是重新创建：模板中的 `AcceleratorId`、`IpSetId` 逐项等于真实查询确认的现值，不改 ID，不借校验失败之名重建既有 IP。
- 能否导入接管以当前 ROS 能力与实际验证为准。按[资源导入标识获取](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)调用 `GetResourceTypeTemplate` 取 `TemplateBody`，再用 `GetTemplateSummary` 读 `ResourceIdentifierSummaries[].ResourceIdentifiers` 确定导入标识，不把 `AccelerateIpId` 输出属性猜成导入标识。
- 导入已有栈或创建导入栈分别按[导入已有资源到栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)与[通过导入创建栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)核对，均经 [`CreateChangeSet`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 以 `ChangeSetType=IMPORT` 执行，`ResourcesToImport` 的 `ResourceIdentifier`、`LogicalResourceId`、`ResourceType` 须与模板一致。官方导入流程要求模板资源声明 `DeletionPolicy`，否则导入不成功；保留既有对象时评估 `Retain` 等策略，取值以官方定义和当前 ROS 验证为准。这是导入流程要求，不是本资源属性约束，未走导入分支不据此增删模板字段。
- 执行前确认模板目标与云端现状一致、授权覆盖该 IP 及关联对象，执行后核对模板与云端状态。未验证导入时按新建评估：创建得到新 `AccelerateIpId` 的新对象，不等于纳管既有 IP，须评估重复创建、冲突与回退；不假定自动纳管、去重或无中断，也不承诺导入结果。

### 分支二：更换所属实例或加速地域 ID

- 两项所属 ID 必填且不可更新。变更任一 ID 不是原地修改，也不能为通过校验静默重建既有对象。
- 只改 `IpSetId` 是换接入地域，入口 IP 与接入位置随之变化；改 `AcceleratorId` 是跨实例迁移，`IpSetId` 必须重新取自目标实例（`GetBasicAccelerator`），不能沿用原实例的加速地域实例 ID。
- 先按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)的通道判定核对当前 Schema 的可更新性（同一请求已有有效结果则复用），再用 [`PreviewStack`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack) 以本次实际 `Parameters` 预览；接管已有栈按官方定义传 `StackId`，核对 `Action`、`Replacement` 与 `PhysicalResourceId`，确认是否替换及被影响的既有 IP，与盘点结果对照，不预设字面相等；不符时回到现状清单修正，不重复提交求原地生效。
- 更改集预览不检查账号限额、不可更新属性与权限不足，这些仍会导致更新失败并触发 ROS 回滚尝试；是否替换还取决于当前 ROS 替换策略（`ReplacementOption` 仅对 `UPDATE` 生效，修改更新优先于替换更新），不假定必然原地或替换，替换可能产生新 `AccelerateIpId` 与入口 IP 变化。
- 新 `AccelerateIpId` 与旧 IP 是不同对象，引用旧 IP 的绑定不会自动指向新 IP；`ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 三项 ID 均不可更新，须按授权新建或替换绑定，旧绑定处置单独授权。
- 业务不允许入口 IP 突变时，可评估先按授权新建目标加速 IP 与绑定、验证后切换流量并处置旧 IP；同实例同加速地域能否并存多个加速 IP 及配额须先经真实查询核对，不假定可行。
- 执行替换前逐项取得显式授权并记录保护清单（见下文）；影响与回退未确认不执行。预览显示替换不等于云端已替换，不承诺替换结果。

### 分支三：仅更换终端节点绑定

- 两项所属 ID 不变时本资源两个 ID 不动，改用 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`；新增、迁入、换 ID 与回退见[绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)。

### 显式授权与保护清单

- **基础型实例与加速地域**：不因纳管、换绑或 IP 替换而删除、重建、改付费/规格或变更地域；确需调整另列授权。
- **既有加速 IP**：记录 `AccelerateIpId` 与当前 `State`；旧 IP 保留、解绑或释放须显式授权，释放前确认无绑定和引用，未授权不处置。
- **下游绑定与引用**：列出该 IP 的 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 绑定，以及其他模板、`Fn::GetAtt`/`Ref` 输出、下游资源与客户端入口配置对旧 `AccelerateIpId`/旧 IP 的依赖及迁移方式；替换后确认引用指向新 `AccelerateIpId` 与恢复路径。
- **终端节点**：核对 `EndpointId` 与所属实例/组，不随 IP 或绑定变更顺带删除、重建。
- **中断与回退**：明确入口 IP 变化、切换窗口、流量影响，以及恢复原 ID/原绑定/原入口的步骤与验证；未确认不执行替换。
