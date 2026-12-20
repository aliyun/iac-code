# HTTPS 监听扩展证书迁移与既有资源保护

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。静态契约、输入绑定、返回属性与错误排查见[HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)；现状查询入口见[查询 GA 运行时可用性](knowledge://clouds/aliyun/products/ga/availability.md)；访问控制迁移互斥边界见[监听访问控制配置迁移](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。

本页处理把已有 HTTPS 监听的多域名 SNI 扩展（附加）证书关联迁入 ROS 模板，尤其是目标监听或 GA 实例与云端现状不一致、既有栈或控制台/API 管理方式不清的情况。`ALIYUN::GA::CertificatesListenerAssociation` 的静态契约以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-certificateslistenerassociation)为准：`AcceleratorId`、`ListenerId` 必填且不允许更新；`Certificates` 及其项内 `Domain`、`Id` 允许更新，一次最多 10 项。字段事实是分支依据，不等于 ROS 会自动接管、去重或保证无中断；单次 10 项不等同监听累计扩展证书上限，累计数量用现状查询核对。

## 先区分迁移分支

- **仅纳管现状**：目标实例、监听和扩展证书清单与云端现状一致。模板只表达现状，不隐含接管、去重或行为变更；仍先盘点现状、授权、栈归属和管理来源，并确认没有把同名或相似监听当成目标。只有当前 ROS 支持且已验证导入路径时才按导入处理；路径未验证时按新建关联评估新旧并存、切换与回退。
- **同监听证书清单调整**：`AcceleratorId` 与 `ListenerId` 不变，仅新增、替换或移除 `Certificates` 中的域名与证书 ID。模板表达完整目标清单，逐项比对现状与目标；单次输入为 1–10 项，同域名只能绑定一个扩展证书；解绑等其他操作的并发限制按当前 API 文档核对。未验证资源已由本栈管理或可导入时，不把“保存模板”当作原地更新。
- **跨监听或跨实例迁移**：任一标识变化都不能按原地更新设计。目标监听必须属于目标实例且为 HTTPS；目标监听尚不存在时先经授权用监听资源创建，本资源不创建监听，也不能为通过校验重建既有监听。先规划新关联，再显式决定旧关联保留、停用或删除。
- **只查询现状**：本资源不是查询接口。先用只读 API 盘点，再决定模板分支；创建型返回属性与只读响应字段不能互相冒充。

无论哪个分支，都用当前资源元数据（如 `GetResourceType`）与变更预览确认实际动作。Schema 或预览无法确认时如实报告未知项，不推断导入、替换、去重或无中断。

## 迁移前盘点与授权

1. 用 [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener) 或 [`ListListeners`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlisteners) 确认目标与来源监听所属实例、协议为 HTTPS，并记录 `State`。实例 ID 与监听 ID 来自用户确认、上游返回或真实查询，不互相推断；`State` 为 `updating` 时只读复查，不并发提交关联变更。
2. 用 [`ListListenerCertificates`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlistenercertificates) 沿 `NextToken` 取全当前关联，区分默认证书与扩展证书，记录 `CertificateId`、`Domain`、`IsDefault`、`State`。只读响应字段 `CertificateId` 不是 ROS 列表项字段 `Id`；确认值后才映射到模板项的 `Id`。证书项 `Domain` 也不能替代 `ALIYUN::GA::Domain` 的加速域名关联。
3. 逐项确认证书 ID 与生效域名真实有效；证书是否已上传、是否归属当前账号、是否匹配域名，以证书服务与云端查询为准，不用占位值、示例值、证书名称或监听 ID补齐。
4. 明确授权范围：仅迁移扩展证书关联，还是允许改目标实例或监听、删除旧关联、调整监听默认证书与 TLS 策略、访问控制、转发、域名关联或 DNS。未授权对象保持原值；跨栈、导入、删除或切换管理方单独确认。
5. 核对当前 ROS Schema 与变更预览。查询为空、无权限与资源不存在分别报告，不用重复提交模板替代排查。

[关联扩展证书 API](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateadditionalcertificateswithlistener) 明确：仅 HTTPS 监听支持；`Id` 当前仅支持服务器证书；一个域名只能绑定一个扩展证书；同一 GA 实例内不支持并发绑定。冲突或并发边界先改方案，不重试。

## 标识变化、清单变化与回退

- `AcceleratorId` 或 `ListenerId` 变化时，先比较现有关联与目标配置；预览确认是替换、重建还是重新关联后，才进入受控切换。预览若显示标识原地更新，先停下复核模板是否误改不可更新字段。新旧关联并存期间评估同域名重复绑定、下游引用和业务影响。
- 旧关联的停用、解除或删除是显式计划：记录原实例、监听和证书清单，写明顺序、触发条件与复核方式；不假定资源更新、栈删除或证书清单变化会自动完成，也不靠顺带改动其他资源规避冲突。新关联云端核验通过前保留可回退旧配置。具体停用、解除或删除接口的参数、批量、异步与并发限制未在本文依据中给出，执行前查当前官方文档，并确认操作作用于关联还是证书本体。
- 同监听清单调整只提交证书列表变更，不改两个标识；预览显示标识替换时先停止并复核。超过 10 项不静默截断，也不假定分批必然全部生效；先核对现有扩展证书与配额，再确认拆分或精简方案。
- 证书列表及项内字段可更新只说明字段支持变更，不承诺自动去重、接管、流量切换或无中断。资源按条件启用时，输出引用使用一致的有效条件；只调整证书分支时保留调用方指定的既有参数名、绑定、条件与未授权字段，不把流程开关或其他资源输入误接到 `Certificates`。

## 既有对象保护

迁移范围只有扩展证书关联时，不得为消除冲突或通过校验而顺带改动：

- `ALIYUN::GA::Listener` 的协议、端口、默认证书与 TLS 策略；
- `ALIYUN::GA::Acl` 的策略组与 IP 条目，以及 `ALIYUN::GA::AclsListenerAssociation` 的监听关联；
- `ALIYUN::GA::ForwardingRules` 与转发规则；
- `ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups`、`ALIYUN::GA::LogStoreToEndpointGroupAttachment`；
- `ALIYUN::GA::Domain`、权威 DNS 解析与 CNAME；
- `ALIYUN::GA::IpSets`、`ALIYUN::GA::BasicAccelerateIp`、`ALIYUN::GA::BasicAcceleratorIpEndpointRelation`、`ALIYUN::GA::BandwidthPackageAcceleratorAddition` 等与本次证书迁移无关的对象。

确需调整上述对象时另列授权、影响与回退。默认证书与扩展证书是两类配置：扩展证书迁移不得改写监听默认证书，也不得把默认证书当成待迁移的扩展证书项。

## 云端核验与方案记录

1. 变更前保存现状清单和目标清单，确认变更预览与迁移分支一致；本地 JSON 解析、ROS 结构校验或 Schema 检查不证明现有关联已导入或接管。
2. 提交后用 `DescribeListener` 复核 `State`：`updating` 表示仍在配置，只做查询；`active` 后再用 `ListListenerCertificates` 取全扩展证书，逐项比对域名、证书 ID、默认/扩展角色和状态。
3. 核对 `Fn::GetAtt` 只使用创建型可用输出 `Certificates` 与 `ListenerId`；需要实例 ID 时回到来源资源或输入来源。下游引用与启用条件仍应有效。
4. 云端清单达到目标且旧关联按计划处置后，才记录迁移完成；SNI 实际命中、证书覆盖与业务流量仍按真实证书信息和授权另行验证。失败时按记录的旧清单与旧标识回退，不盲目重复提交或重建监听。
5. 方案记录至少包含分支依据、现状与目标标识及证书清单差异、预览结论、新旧并存与旧关联处置、回退路径、未顺带改动的既有对象、云端核验结果和未确认项。未完成核验前不宣称接管成功、已完成去重或无中断。
