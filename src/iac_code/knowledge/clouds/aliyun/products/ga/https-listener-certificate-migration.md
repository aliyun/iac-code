# HTTPS 监听扩展证书迁移与既有资源保护

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。静态契约、输入绑定、返回属性与错误排查见[HTTPS 监听扩展证书配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)；现状查询入口见[查询 GA 运行时可用性](knowledge://clouds/aliyun/products/ga/availability.md)；访问控制迁移互斥边界见[监听访问控制配置迁移](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。

入口规则（按决策先后，命中即止）：

1. 栈内新建/配置、补类型或仅模板表达修正且输入、HTTPS 归属与授权已确认，未要求接管或变更云端对象：不读本页或配置与排查页，不查现状，不访问官方页，也不联网复验已转录契约；提交前仍按第 5 步核对当前 Schema 与变更预览。
2. 需迁移或调整已有关联：先复用主入口静态契约，再按“栈内新建/配置或仅模板表达修正 → 仅纳管 → 同监听清单调整 → 跨监听/实例”分支表判定，命中即停。
3. 查阅路径固定为主入口静态契约 → 本页分支表 → 仅缺口项用页内只读 API；不遍历其他专题、不跨库检索同义条款、不重复同一查询；已确认且未变化的信息复用，切换页面不重置复用基准。
4. 文档检索或网络失败不换关键词反复重试；复用已确认信息与静态契约并标注缺口，再决定是否换只读入口。云端 API 临时故障按[配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)的重试边界处理。

本页处理把已有 HTTPS 监听的多域名 SNI 扩展（附加）证书关联迁入 ROS 模板，尤其是目标监听或 GA 实例与云端现状不一致、既有栈或控制台/API 管理方式不清的情况。`ALIYUN::GA::CertificatesListenerAssociation` 的静态契约以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-certificateslistenerassociation)为准：`AcceleratorId`、`ListenerId`、`Certificates` 及项内 `Domain`、`Id` 均必填；前两项不允许更新，`Certificates` 及项内字段允许更新，一次最多 10 项。字段事实是分支依据，不等于 ROS 会自动接管、去重或保证无中断；单次 10 项不等同监听累计扩展证书上限，累计数量用现状查询核对。

## 分支判定、直达检查与补查顺序

先建“已确认/待查”清单：调用方明确给出的 `AcceleratorId`、`ListenerId`、目标证书清单、授权与栈归属，上游返回值，以及本请求已查询且未被本次变更作废的结果，都记为已确认。未知不是零。命中分支后只列该分支必需项：先判定分支，再复用已确认且未变化的信息，仅对缺失、冲突或待确认项发起一次查询，并把新增结果回填为本请求的复用基准；不要先平铺全部前置条件、遍历专题或重复同一查询。切换页面不重置该基准。

| 分支 | 判定与直达检查 | 已确认时不重复 |
|------|----------------|----------------|
| 栈内新建/配置或仅模板表达修正 | 调用方已给全类型、三项绑定、启用条件与授权，且未要求接管或变更云端对象；按静态契约生成或修改模板并做本地结构校验 | 不查实例、监听、证书与全库专题 |
| 仅纳管现状 | 目标实例、监听与扩展证书清单与云端现状一致；确认不是同名或相似监听，核对栈归属、管理来源与授权；模板只表达现状，不隐含接管、去重或行为变更 | 已确认的现状清单、栈归属与授权；不再扩展查询监听协议、证书详情或全量实例 |
| 同监听清单调整 | `AcceleratorId` 与 `ListenerId` 不变，仅新增、替换或移除证书项；取全当前扩展证书清单并逐项比对目标，核对 1–10 项、每项 `Domain`/`Id` 与同域名唯一绑定 | 已确认的实例归属、HTTPS 协议与授权；不重复实例或监听查询 |
| 跨监听或跨实例 | 任一标识变化都不得按原地修改；补查目标监听归属与 HTTPS 协议，按需取新旧关联清单，规划新关联、旧关联处置、切换与回退 | 与新目标无关的来源监听查询 |
| 只查询现状 | 本资源不是查询接口；先用只读 API 盘点，再决定模板分支；创建型返回属性与只读响应字段不能互相冒充 | 无 |

- 目标监听尚不存在时，先经授权用监听资源创建；本资源不创建监听，也不能为通过校验重建既有监听。
- 只有当前 ROS 支持且已验证导入路径时才按导入处理；路径未验证时按新建关联评估新旧并存、切换与回退。同监听调整也先确认资源已由本栈管理或可导入，不把“保存模板”当作原地更新。
- 标识变化不得按原地修改；既有监听与关联不得为通过校验或消除冲突而静默重建或删除。
- 分支判定不替代执行确认：无论哪个分支，都用当前资源元数据（如 `GetResourceType`）与变更预览确认实际动作。Schema 或预览无法确认时如实报告未知项，不推断导入、替换、去重或无中断。

## 按缺口补查与授权

按缺口发起，不把所有前置条件平铺到每个分支：

1. 仅纳管排除同名或相似监听、跨监听/跨实例或归属未知需要核对监听时，用 [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener) 或 [`ListListeners`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlisteners) 确认所属实例、协议为 HTTPS，并记录 `State`。实例 ID 与监听 ID 来自用户确认、上游返回或真实查询，不互相推断；`State` 为 `updating` 时只读复查，不并发提交关联变更。
2. 仅纳管比对现状或同监听清单调整需要当前清单时，用 [`ListListenerCertificates`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlistenercertificates) 沿 `NextToken` 取全当前关联，区分默认证书与扩展证书，记录 `CertificateId`、`Domain`、`IsDefault`、`State`。只读响应字段 `CertificateId` 不是 ROS 列表项字段 `Id`；确认值后才映射到模板项的 `Id`。证书项 `Domain` 也不能替代 `ALIYUN::GA::Domain` 的加速域名关联。
3. 目标证书项待确认时，逐项确认证书 ID 与生效域名真实有效；证书是否已上传、是否归属当前账号、是否匹配域名，以证书服务与云端查询为准，不用占位值、示例值、证书名称或监听 ID 补齐。
4. 授权有缺口时，明确范围：仅迁移扩展证书关联，还是允许改目标实例或监听、删除旧关联、调整监听默认证书与 TLS 策略、访问控制、转发、域名关联或 DNS。未授权对象保持原值；跨栈、导入、删除或切换管理方单独确认。
5. 所有分支提交前核对当前 ROS Schema 与变更预览。查询为空、无权限与资源不存在分别报告，不用重复提交模板替代排查；重试与工具边界见[配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。

[`AssociateAdditionalCertificatesWithListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateadditionalcertificateswithlistener) 明确：仅 HTTPS 监听支持扩展证书；`Id` 当前仅支持服务器证书；一个域名只能绑定一个扩展证书；同一 GA 实例内不支持并发绑定。冲突或并发边界先改方案，不重试。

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
