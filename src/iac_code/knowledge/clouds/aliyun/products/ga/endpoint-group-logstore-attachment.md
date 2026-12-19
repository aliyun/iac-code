# 终端节点组日志库关联条件与变更

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。资源定位、Schema 查询与临时故障边界见[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)；依赖、地域与关联现状的运行时查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

本页适用于把已有 SLS 日志库关联到终端节点组，或调整既有关联。关联的作用是把终端节点组的访问日志投递到该日志库，能力与限制见[使用访问日志](https://help.aliyun.com/zh/ga/user-guide/using-access-logs)。静态约束来自[ROS `ALIYUN::GA::LogStoreToEndpointGroupAttachment` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-logstoretoendpointgroupattachment)；生成与变更前仍须核对当前 ROS Schema 与真实云端状态。

## 何时采用与资源边界

- 已有 GA 实例、监听、终端节点组和 SLS 项目/日志库，本次只新建或调整日志库与终端节点组的关联时选用本资源。
- 本资源只建立关联，不创建 SLS 项目或日志库，也不创建 GA 实例、监听、终端节点组；这些依赖须已存在或由同栈其他资源提供。它不是只读查询，不能用来查询日志或现有关联。控制台开启访问日志时可顺带新建 Project/Logstore，本资源没有这一步。
- 需要新建终端节点组时用 `ALIYUN::GA::EndpointGroup`/`ALIYUN::GA::EndpointGroups`，监听用 `ALIYUN::GA::Listener`；需要 SLS 项目/日志库时用 SLS 对应资源。不在本资源上拼出缺失资源，也不承诺自动创建 SLS 资源、日志内容或云端生效结果。
- 填写现有 ID 与名称只表达期望配置，不证明 ROS 已导入或接管既有关联，也不保证自动去重；现状以只读查询和云端状态确认。

## 支持范围与前置依赖

选型阶段核对，不满足时报告限制（依据[使用访问日志](https://help.aliyun.com/zh/ga/user-guide/using-access-logs)）：

- **实例类型**：仅标准型 GA 实例支持访问日志，基础型实例不支持；已有基础型实例时不能用本资源补齐日志能力。
- **地域**：终端节点组所在地域须已开通 SLS；该地域为阿里云 POP 点时不支持访问日志。部分实例版本需申请升级后才能开启。
- **资源前置**：监听与终端节点组已创建，SLS 项目与日志库已存在且日志库属于该项目。
- **监听路由类型**：访问日志指南的操作路径指向智能路由类型监听，ROS 资源页未限定路由类型；自定义路由场景先用只读接口或控制台确认该组可关联，不据任一侧推断支持或不支持。
- **权限**：控制台开启时自动创建服务关联角色 `AliyunServiceRoleForGaFlowlog`（策略 `AliyunServiceRolePolicyForGaFlowlog`）。用 ROS 或 API 时先确认该角色与 SLS 写入权限已具备，不假定本资源会创建角色。
- **成本**：访问日志不额外收 GA 费用，按 SLS 计费；自定义 Header 增加 SLS 费用。

## 配置前核对顺序

1. 判定新建还是变更：新建且六项输入已确认时按本页静态约束配置；变更或现状不明时按[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)查既有关联，查询临时失败不等于没有关联。
2. 核对 GA 资源链归属（实例→监听→终端节点组）与 SLS 侧（项目、日志库、地域），三类 ID 与名称取自真实查询或用户确认。
3. 会话暴露元数据接口时用 `GetResourceType` 核对当前 Schema；未暴露或临时失败按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)处理，复用本页静态约束并标注未确认项。
4. 按调用方要求绑定参数与输出；不可更新差异先完成替换评估与回退计划。

## 六项必填输入与对象归属

六项均必填、均不允许更新，分属 GA 与 SLS 两侧；ID 与名称逐项取自真实查询或用户确认，不用占位值、示例值或另一资源的输入补齐；同栈新建的依赖直接引用其 `Ref`/`Fn::GetAtt` 输出（如 `EndpointGroups` 的 `EndpointGroupIds`），不再要求用户重复提供 ID：

- **GA 侧**：`AcceleratorId`（String）是目标实例 ID；`ListenerId`（String）是该实例下的监听 ID；`EndpointGroupIds`（List）是该监听下的终端节点组 ID 列表，1–10 组。三类 ID 对象与来源不同，不能互相代用，也不把实例 ID 填进监听或组列表。一次关联只绑定一个实例下的一个监听，跨实例或跨监听的组须分别建立关联资源。
- **SLS 侧**：`SlsProjectName`、`SlsLogStoreName`（String）是已存在的 SLS 项目名称与日志库名称，日志库须属于该项目；`SlsRegionId`（String）填该项目实际所在地域，取自用户确认或真实查询。官方把访问日志投递到终端节点组所在地域的日志库，控制台“日志服务地域”默认即终端节点组所在地域，因此常规方案中它与 `EndpointGroupRegion` 一致；但它不是 GA 加速地域（`IpSets` 的 `AccelerateRegionId`），也不是 GA 控制面地域 `cn-hangzhou`。先按[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)核对项目实际地域，再确认与终端节点组地域是否一致；用户已明确给出取值时不擅自改写。
- 一次调用只有一个 `SlsRegionId`，却可带最多 10 个组：组跨地域时按地域分别确认项目与日志库归属并分开规划关联，不假定一个项目覆盖全部地域。

## 输入绑定与参数纪律

- `EndpointGroupIds` 按官方 List 类型整体接入：外部输入用一个 `Json` 参数整体承载并整体引用，不拆成逐项字符串参数，也不平铺为 `Properties` 顶层属性。即使只关联一个终端节点组也按列表承载，不改写成单数 `EndpointGroupId`，也不把单个 ID 字符串当作列表。调用方或上游以专用参数交付该列表时，保持该参数到 `EndpointGroupIds` 的直接绑定，不再为该属性另设重复参数。
- 其余参数按调用方逐项命名约定命名，类型遵循资源定义；保留调用方指定的既有绑定与引用目标，不因参数名或列表形状相似改接另一资源的输入。
- 逐项核对是否误用另一资源的输入：本资源的 `EndpointGroupIds` 是输入列表，不同于 `EndpointGroups` 的 `EndpointGroupConfigurations`、`Domain` 的 `AcceleratorIds` 或 `IpSets` 的 `AccelerateRegion`，这些字段不能互相套用。
- 列表最多 10 组；超过上限先与用户确认拆分或调整方案，不静默截断，也不假定拆分多次提交即可全部关联。
- 参数字段通用纪律（类型映射与列表整体承载、无默认值即必填与不添加未点名的 `Required`、`Json` 参数按点名开启 `NoEcho` 并写布尔值 `true`、参数层 `AllowedValues` 仅落实调用方逐项点名项）见[IaC 资源定位与校验的参数字段纪律](knowledge://clouds/aliyun/products/ga/resource-schema.md)，本页不重复。官方示例中的参数层字段按调用方逐项点名落实，不整段照抄。
- API 侧可选的 `AccessLogRecordCustomizedHeaderList`、`AccessLogRecordCustomizedHeadersEnabled` 不在本 ROS 类型的六项属性内：自定义 Header 需申请开放，默认最大 1 KB、可申请到 4 KB，并增加 SLS 费用。不因 API 有该字段就往 ROS 属性或参数里添加。

## 无 Fn::GetAtt 返回与下游引用

- 官方定义本资源 `Fn::GetAtt` 返回为**无**：不虚构 `LogStoreId`、`AttachmentId` 等输出属性，也不把只读查询响应字段当作 ROS 输出。
- 需要引用资源自身时用 `Ref` 指向其逻辑 ID，不读取不存在的属性，也不用输入参数替代资源返回值。官方资源页未给出 `Ref` 的具体返回值语义，不臆造关联记录 ID；下游需要组或日志库标识时取自真实查询或调用方输入。
- 不要与 `ALIYUN::GA::EndpointGroups` 混淆：后者创建终端节点组并经 `Fn::GetAtt` 返回 `EndpointGroupIds`；本资源的同名 `EndpointGroupIds` 是输入，且无任何返回。创建资源与只读查询各自支持的返回属性分别按对应文档核对。
- 资源按调用方条件启用时，引用它的输出使用一致的有效条件，避免资源未启用时求值。

## 按不可更新约束设计变更

六项属性均不允许更新。更换关联的实例、监听、终端节点组、SLS 项目/地域/日志库，或增删终端节点组，都不是原地更新：

1. 比较现有关联与目标配置，把差异视为可能的替换操作；重复提交同一模板不能让不可更新字段生效。
2. 通过当前 ROS 支持的变更预览确认替换或重建的实际行为，评估新旧关联并存、下游引用、业务影响与回退；旧关联的停用与删除是显式计划。
3. 区分新建关联与变更既有配置：调整前先查当前关联的组与日志库，确认差异落在不可更新字段上即按替换处理；仅授权新建时不顺带改写既有监听、终端节点组或其他资源，确需调整另列授权范围并评估影响与回退。
4. 解绑或只改日志配置不是本资源能表达的动作：解除关联用 `DetachLogStoreFromEndpointGroup`（按组列表），修改访问日志配置用 `UpdateLogStoreConfig`（按项目/日志库与单个组定位既有关联）。它们属于显式运维计划，不能靠重复提交本资源实现，接口输入见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

## 生效条件与并发限制

- [`AttachLogStoreToEndpointGroup`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-attachlogstoretoendpointgroup) 是异步接口，返回请求 ID 后配置仍在后台继续；[`DetachLogStoreFromEndpointGroup`](https://www.alibabacloud.com/help/zh/ga/developer-reference/api-ga-2019-11-20-detachlogstorefromendpointgroup) 同样异步。
- 用 `DescribeEndpointGroup` 查该组状态：`updating` 表示正在配置，此时只允许查询类操作；`active` 表示配置完成。接口返回成功或模板校验通过都不等于关联已生效。
- 同一 GA 实例内不能并发执行日志库关联，解绑同样有此限制：多组、多监听的变更串行安排，等状态回到 `active` 再提交下一批，不用并发重试抢跑。

## 排查与生效边界

1. 核对六项输入是否齐全、对象归属是否正确，尤其三类 GA ID 是否混淆、`SlsRegionId` 是否为 SLS 项目实际地域且与终端节点组地域核对。
2. 按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对当前 Schema 的必填、类型、可更新性与返回；临时故障不等于资源不存在，按该页的通道与重试边界处理并如实报告。
3. 核对 `EndpointGroupIds` 不超过 10 组、绑定目标正确，未误接另一资源输入；核对输出用 `Ref` 引逻辑 ID，未虚构 `Fn::GetAtt` 属性。
4. 关联失败先核对 SLS 项目/日志库是否存在且地域匹配、终端节点组是否属于该监听，再核对 Schema 与查询状态；查询为空、资源不存在与接口临时失败是不同结论。
5. 本地 JSON 解析或结构校验通过不等于关联已生效；日志是否投递、投递内容不在本页推断，实际以变更预览和云端状态查询确认。
6. 按接口错误码定位而不是改字段试探：`NotSupportAccessLog.Accelerator` 指向实例不支持访问日志（类型、版本或地域），`NotExist.Accelerator`/`NotExist.EndPointGroup` 指向 ID 不存在或不属于该实例与监听，`StateError.Accelerator`/`StateError.EndPointGroup` 指向状态不允许操作（如仍在 `updating`）；等状态就绪后重试并如实报告，不改写字段绕开。

完整属性、约束与可运行示例见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-logstoretoendpointgroupattachment)。
