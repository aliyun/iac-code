# 基础型加速 IP 创建与变更

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。本页覆盖两类所属 ID、返回属性与既有 IP 纳管、所属变更、仅换绑定的分支决策。**按需读取**：只新增加速 IP 时本页已给出必填、可更新性与返回契约，不必预读其他专题；盘点现状读[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)，Schema 通道与临时故障读[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)，标准型加速地域读[加速地域配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。

## 适用条件摘要

`ALIYUN::GA::BasicAccelerateIp` 只为基础型 GA 实例创建加速 IP，不创建实例、加速地域、监听、终端节点组或转发规则，也不用于标准型 GA；标准型 EIP 加速地域用 `ALIYUN::GA::IpSets`，字段、更新语义和返回属性不能互套。实例与所属加速地域须已存在或经用户确认：复用时经 `GetBasicAccelerator` 或用户确认取 ID；同栈创建时先确认当前 `ALIYUN::GA::Basic*` 资源链是否覆盖这两个依赖，不在本资源上拼出缺失资源。既有 IP 纳管、所属变更或仅换绑定先走下文分支。

`AcceleratorId` 是基础型 GA 实例 ID，`IpSetId` 是同一实例的加速地域实例 ID；两者均必填且不可更新，创建后经 `Fn::GetAtt` 返回 `AccelerateIpId`。查实例用 `GetBasicAccelerator`，查 Schema 用 `GetResourceType`，都不能替代创建。

静态约束来自[ROS `ALIYUN::GA::BasicAccelerateIp` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)，基础型与标准型边界见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)；生成与变更前仍须核对当前 Schema 与真实云端状态。

## 两类 ID 与依赖

两项 ID 不同，来源与用途：

| 对象 | 正确来源与用途 | 不能替代 |
|------|----------------|----------|
| `AcceleratorId` | 用户确认或真实查询的基础型 GA 实例 ID；同栈创建时取实例资源实际返回 ID | 加速地域实例 ID、监听 ID、终端节点 ID、标准型实例 ID |
| `IpSetId` | 同一基础型实例下的加速地域实例 ID；按官方 ROS 页指引经 `GetBasicAccelerator` 查询，或取用户确认的真实查询结果 | 地域名、带宽包 ID、IP 地址、标准型 `IpSets` 返回值 |

两个 ID 须属于同一基础型实例；来源冲突或缺证据先澄清或查询，不猜测补齐，也不把一个 ID 填入两个属性。同栈创建时下游引用取对应资源实际返回的 ID，外部输入只承载确认或查询结果。

## 输出与下游引用

`AccelerateIpId` 是创建后经 `Fn::GetAtt` 返回的加速 IP 实例 ID（官方返回值列出该属性），不是 IP 地址或 `IpSetId`，供输出与下游绑定引用；IP 地址、状态等现状信息走只读查询，完整返回以官方定义与当前 Schema 为准。创建与只读查询各自支持的返回属性分别核对，`GetBasicAccelerator` 的响应字段不是 ROS 输出，输出不用输入参数代替资源返回值。

逐个资源核对调用方明确绑定的 ID、其余参数的命名用途与下游引用，防止实例 ID、加速地域实例 ID、标准型 IpSet ID 与外部输入互相误接；既有绑定不因参数名相似改接另一资源。把 `AcceleratorId` 的 `Ref` 改指向另一输入参数只改变取值来源，不改变不可更新语义：新输入取值等于现值仍属仅纳管，不同即落入分支二，不因“只改引用”跳过现状核对。

资源按调用方条件启用时，引用 `AccelerateIpId` 的输出用一致的有效条件，避免资源未启用时求值；只调整启用分支时复用既有条件，保留未授权变更的参数与字段。

## 既有加速 IP 纳管与迁移分支

先按真实查询核对现状并逐项确认授权，再选分支；不为通过模板校验重建既有对象，也不把提交模板当作云端已接管或已替换的承诺。只读查询成功不代表有导入、更新、删除或替换权限。

**查询顺序有依赖**（入口见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)）：先 `GetBasicAccelerator` 核对实例并取得加速地域实例 ID；再对每个 `IpSetId` 调 `ListBasicAccelerateIps`（必填 `RegionId`、`IpSetId`，不能只凭实例 ID 列举全部加速 IP），记录 `AccelerateIpId`、`AcceleratorId`、`State`，区分“云端已有 IP”与“待新建 IP”；再用 `ListBasicAccelerateIpEndpointRelations` 按 `AcceleratorId`（可用 `AccelerateIpId` 过滤）核对下游绑定；`ListBasicEndpoints` 必填 `EndpointGroupId`，缺该 ID 先向调用方确认或查当前 API 文档，不猜测。三个列表接口均必填 `RegionId`，沿 `NextToken` 取全，不据首页空结果断言无资源。

逐项确认授权覆盖加速 IP、所属实例、加速地域、绑定与终端节点；未授权对象保持原值，不顺带创建、变更或删除。

- 云端已有该 IP、两类所属 ID 与现值一致 → 分支一，仅纳管。
- 目标 `AcceleratorId` 或 `IpSetId` 与现值不同 → 分支二，所属变更。
- 两类所属 ID 不变、只改 IP 与终端节点的关联 → 分支三，仅换绑定。
- 真实查询确认云端尚无该 IP → 直接新建，两项 ID 取自查询或上游资源返回。

### 分支一：仅把既有加速 IP 纳入模板

- 纳管云端已有 IP，不是重新创建：模板中的 `AcceleratorId`、`IpSetId` 逐项等于真实查询确认的现值，不改 ID，不借校验失败之名重建既有 IP。
- 能否导入接管以当前 ROS 能力与实际验证为准。按[资源导入标识获取](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)调用 `GetResourceTypeTemplate` 取 `TemplateBody`，再用 `GetTemplateSummary` 读 `ResourceIdentifierSummaries[].ResourceIdentifiers` 确定导入标识，不把 `AccelerateIpId` 输出属性猜成导入标识。
- 导入已有栈或创建导入栈分别按[导入已有资源到栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)与[通过导入创建栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)核对，均经 [`CreateChangeSet`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 以 `ChangeSetType=IMPORT` 执行，`ResourcesToImport` 的 `ResourceIdentifier`、`LogicalResourceId`、`ResourceType` 须与模板一致。官方导入流程要求模板资源声明 `DeletionPolicy`，否则导入不成功；保留既有对象时评估 `Retain` 等策略，取值以官方定义和当前 ROS 验证为准。这是导入流程要求，不是本资源属性约束，未走导入分支不据此增删模板字段。
- 执行前确认模板目标与云端现状一致、授权覆盖该 IP 及关联对象，执行后核对模板与云端状态。未验证导入时按新建评估：创建得到新 `AccelerateIpId` 的新对象，不等于纳管既有 IP，须评估重复创建、冲突与回退；不假定自动纳管、自动去重或无中断，也不承诺导入结果。

### 分支二：更换所属实例或加速地域 ID

- 两项所属 ID 必填且不可更新。变更任一 ID 不是原地修改，也不能为通过校验静默重建既有对象。
- 只改 `IpSetId` 是换接入地域，入口 IP 与接入位置随之变化；改 `AcceleratorId` 是跨实例迁移，`IpSetId` 必须重新取自目标实例（`GetBasicAccelerator`），不能沿用原实例的加速地域实例 ID。
- 先用 `GetResourceType` 核对当前 Schema 的可更新性，再用 [`PreviewStack`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack) 以本次实际 `Parameters` 预览；接管已有栈按官方定义传 `StackId`，核对 `Action`、`Replacement` 与 `PhysicalResourceId`，确认是否替换及被影响的既有 IP，与盘点结果对照，不预设字面相等；不符时回到现状清单修正，不重复提交求原地生效。
- 更改集预览不检查账号限额、不可更新属性与权限不足，这些仍会导致更新失败并触发 ROS 回滚尝试；是否替换还取决于当前 ROS 替换策略（`ReplacementOption` 仅对 `UPDATE` 生效，修改更新优先于替换更新），不假定必然原地或替换，替换可能产生新 `AccelerateIpId` 与入口 IP 变化。
- 新 `AccelerateIpId` 与旧 IP 是不同对象，引用旧 IP 的绑定不会自动指向新 IP；`ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 三项 ID 均不可更新，须按授权新建或替换绑定，旧绑定处置单独授权。
- 业务不允许入口 IP 突变时，可评估先按授权新建目标加速 IP 与绑定、验证后切换流量并处置旧 IP；同实例同加速地域能否并存多个加速 IP 及配额须先经真实查询核对，不假定可行。
- 执行替换前逐项取得显式授权并记录保护清单（见下节）；影响与回退未确认不执行。预览显示替换不等于云端已替换，不承诺替换结果。

### 分支三：仅更换终端节点绑定

- 两类所属 ID 不变、只调整加速 IP 与终端节点的关联时，不改本资源的两个 ID，改用 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`；新增、迁入、换 ID 与回退见[基础型加速 IP 与终端节点绑定迁移与保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)。`AccelerateIpId`、`EndpointId` 属绑定资源，不得加到本资源；完整属性以官方定义与当前 Schema 为准。

### 显式授权与保护清单

- **基础型实例与加速地域**：不因纳管、换绑或 IP 替换而删除、重建、改付费/规格或变更地域；确需调整另列授权。
- **既有加速 IP**：记录 `AccelerateIpId` 与当前 `State`；旧 IP 保留、解绑或释放须显式授权，释放前确认无绑定和引用，未授权不处置。
- **下游绑定与引用**：列出该 IP 的 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 绑定，以及其他模板、`Fn::GetAtt`/`Ref` 输出、下游资源与客户端入口配置对旧 `AccelerateIpId`/旧 IP 的依赖及迁移方式；替换后确认引用指向新 `AccelerateIpId` 与恢复路径。
- **终端节点**：核对 `EndpointId` 与所属实例/组，不随 IP 或绑定变更顺带删除、重建。
- **中断与回退**：明确入口 IP 变化、切换窗口、流量影响，以及恢复原 ID/原绑定/原入口的步骤与验证；未确认不执行替换。

标准型 `ALIYUN::GA::IpSets` 的 `AccelerateRegion` 列表、`Bandwidth` 下限、地域数量和线路字段不适用于 `BasicAccelerateIp`，反向同理。

## 排查顺序

1. 先定分支与授权范围，再核对两类 ID 的来源与所属关系；用 `GetResourceType` 核对本资源当前 Schema 的必填、类型、可更新性与 `Fn::GetAtt` 输出，不用 Terraform 或另一 ROS 资源字段补缺。
2. 现状按上节只读接口取全，不用创建资源代替查询；纳管或所属 ID 变更前以变更预览确认影响与保护清单，未授权不替换、不处置旧 IP、不顺带改动实例/地域/绑定/终端节点。
3. 报错先分类：字段名、类型或引用错误改模板表达，不改云端对象；目标加速地域不存在先经 `GetBasicAccelerator` 核对；不可更新字段冲突属替换需求，回分支二取授权，重试同一模板无效；已存在或绑定冲突先核对是否应走纳管或换绑分支。权限不足与限流如实报告，临时故障按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)的重试边界处理；查询为空、不存在、无资格与临时失败是不同结论，不据失败断言不存在。
4. 部署结果以变更预览和云端状态查询确认，本地结构校验通过不等于创建、导入或替换成功；价格、售卖能力、云端结果和业务连通性不在本页推断。
