# 基础型加速 IP 与终端节点绑定迁移与保护

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。本页处理 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 的绑定创建、既有绑定迁入与变更保护；只新增加速 IP 时的资源选择与两类 ID 辨析见[基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)。仅换绑定且三项 ID 已确认时，入口+本页即完整依据；只在需要发起真实查询、Schema 冲突或重试边界时才读[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)与[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

## 适用条件摘要

本资源用于为基础型全球加速实例创建加速 IP 与终端节点的绑定关系：只表达“绑定”，不创建基础型实例、加速 IP、加速地域或终端节点，也不是只读查询。实例、加速 IP 与终端节点应已存在或已由用户确认；标准型 GA 的监听、终端节点组、转发规则与 `ALIYUN::GA::IpSets` 体系不适用本资源，反向也不能用本资源创建标准型接入或路由对象。

静态约束来自[ROS `ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicacceleratoripendpointrelation)：`AccelerateIpId`、`AcceleratorId`、`EndpointId` 均必填且均不允许更新；`Fn::GetAtt` 可返回 `AccelerateIpId`、`AcceleratorId`、`EndpointId`。基础型与标准型能力边界见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。生成或变更模板前核对一次当前 Schema：会话暴露 `GetResourceType` 时用它，未暴露时复用本页已按官方资源页核对的静态约束并一次性标注未确认，不用文档通道补 Schema（通道判定与重试边界见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)）；按绑定分支核对所需云端状态，同一请求已有有效 Schema/现状结果复用，缺失、冲突或被本次变更作废才重查。`IpSetId` 是 `ALIYUN::GA::BasicAccelerateIp` 的创建输入，不是本资源属性；不要为绑定资源补 `IpSetId`。

## 何时采用

- 需要为基础型实例建立加速 IP 与终端节点的绑定，或把既有绑定纳入模板管理时采用；只新增加速 IP 用 `ALIYUN::GA::BasicAccelerateIp`，不要把本资源当作创建加速 IP 的入口或查询接口。
- 从[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)按“仅换绑定”转入时，复用已确认且未变化的实例与地域结论，不重复实例/地域查询；三项绑定 ID 缺失或冲突才补查，列表取全分页再判存在性。
- 准备更换绑定的加速 IP、终端节点或目标实例时也先读本页：三项 ID 均不允许更新，不能按原地修改处理。
- 同栈创建基础型实例、加速 IP 或终端节点时，先确认当前 `ALIYUN::GA::Basic*` 资源链是否覆盖这些依赖；缺失时报告限制并改用真实查询结果，不在本资源上编造属性或资源。

## 三项 ID 与来源

| ID | 正确来源 | 不能替代 |
|----|----------|----------|
| `AcceleratorId` | 基础型 GA 实例 ID；用户确认、真实查询或上游资源返回 | 加速地域实例 ID、监听 ID、标准型实例 ID |
| `AccelerateIpId` | 加速 IP 实例 ID；[`ListBasicAccelerateIps`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicaccelerateips) 必填 `RegionId` 与 `IpSetId`，返回 `AccelerateIpId`、`AcceleratorId`、`State` | IP 地址、加速地域实例 ID（`IpSetId`）、标准型 `IpSets` 返回值 |
| `EndpointId` | 终端节点 ID；[`ListBasicEndpoints`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicendpoints) 必填 `RegionId` 与 `EndpointGroupId`，返回 `EndpointId`、`EndpointGroupId`、`AcceleratorId` | 终端节点组 ID、终端节点地址或名称、监听 ID |

- 三个查询接口均按 `MaxResults`/`NextToken` 翻页，先取全再判断，不把首页为空当作资源不存在。`IpSetId` 可按[基础型加速 IP 专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)经 `GetBasicAccelerator` 或用户确认核对。
- 两个对象列表均返回 `AcceleratorId`，须逐项与目标基础型实例比对后再引用；来源冲突、查询为空或缺证据时先澄清或换查询条件，不用猜测值补齐。
- 既有绑定现状用 [`ListBasicAccelerateIpEndpointRelations`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicaccelerateipendpointrelations)：必填 `RegionId`、`AcceleratorId`，可选 `EndpointId`、`AccelerateIpId`，返回绑定双方的 ID 与 `State`。`RegionId` 是全球加速所在地域，官方示例为 `cn-hangzhou`；它与 `IpSetId` 表示的加速地域实例不是同一类 ID。

## 既有绑定迁入与新建接管

- 迁入模板前逐项记录现状：目标 `AcceleratorId`、候选 `AccelerateIpId` 与 `EndpointId`、既有绑定及引用方；用查询结果区分“云端已有绑定”与“待新建绑定”。
- 新建关联适用于云端尚无绑定或已获授权新建；确认三个 ID 均真实且同属目标基础型实例后创建，结果用 `Fn::GetAtt` 的三个返回属性核对，不用输入参数或只读查询响应冒充资源输出。
- 导入接管仅在实际验证既有绑定与模板目标一致、且本次授权覆盖该实例、加速 IP、终端节点和绑定关系后采用。未验证导入时，按新建关联评估重复创建、冲突或影响，并准备回退。
- 不假定模板提交后自动接管既有绑定、自动去重或无中断换绑；重复、冲突与并发行为以当前 GA API 文档和云端查询为准。

## 变更、替换与回退

- 三项 ID 均不允许更新。更换绑定的加速 IP、终端节点或实例时不是原地修改；先比较原配置与目标配置，再按当前 ROS 的替换路径评估旧绑定删除与新绑定创建的先后顺序、入口 IP 变化、流量切换、下游引用与业务中断。
- 重复提交同一模板不能让不可更新字段生效。执行替换前确认回退方案：恢复原 ID 绑定、旧入口与流量路径；未确认影响时不执行。
- 仅调整绑定时，不顺带修改实例、加速 IP、加速地域或终端节点；确需调整时另列授权范围并单独评估，加速 IP 自身的替换边界见[既有加速 IP 纳管与迁移保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-migration-protection.md)。

## 排查顺序

1. 确认实例类型是基础型，且本次目标是绑定关系而非新创建加速 IP 或终端节点。
2. 逐项核对三项 ID 的来源与所属实例；`AccelerateIpId` 不是 `IpSetId` 或 IP 地址，`EndpointId` 不是终端节点组 ID。
3. 生成或变更前核对当前 Schema（已有有效结果复用），确认必填属性、类型、可更新性与 `Fn::GetAtt` 输出；不要用另一 ROS 资源、Terraform 字段或只读 API 响应补缺。
4. 创建或迁移失败时，先核对 ID 混淆、跨实例引用、既有绑定冲突、授权范围与云端状态，再核对 Schema；查询为空、资源不存在、无权限与接口临时失败是不同结论。
5. 部署结果以变更预览和云端查询确认；本地结构校验通过不等于绑定成功，“资源创建成功”不等于“导入接管成功”或“无中断换绑完成”。价格与售卖能力不在本页推断。

完整属性、当前 Schema、枚举和错误码以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicacceleratoripendpointrelation)和当前 OpenAPI 文档为准；本页只保留影响迁移、授权和变更判断的约束。
