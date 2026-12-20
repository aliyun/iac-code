# HTTPS 监听扩展证书配置与排查

返回[GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。Schema 与临时故障见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)；现状查询见[运行时可用性](knowledge://clouds/aliyun/products/ga/availability.md)。ACL 见[访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)，转发规则见[转发规则专题](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)。

本页补主入口未覆盖的输入形态、启用条件、云端核验与失败排查。调用方已给全类型、三项绑定、参数名/类型/条件与输出时，栈内新建/配置、补类型和模板修正均按[GA 入口](knowledge://clouds/aliyun/products/ga/ga.md)静态契约完成，不读本页；迁移或调整已有关联先按[HTTPS 监听扩展证书迁移决策](knowledge://clouds/aliyun/products/ga/https-listener-certificate-migration.md)“先分支后补查”。静态约束、完整属性与可运行示例见[ROS `ALIYUN::GA::CertificatesListenerAssociation` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-certificateslistenerassociation)。Schema 未确认按第 6 步标注。

## 何时采用，何时不是它

- 该关联只面向 HTTPS 监听；HTTP、TCP、UDP 监听不适用。协议不符时先纠正监听选型，而不是重试关联。
- 它只建立“监听 ↔ 附加证书”的关联：不上传、不签发、不续期、不托管证书，也不创建或修改 GA 实例、监听与加速地域。需要上传证书并新建 HTTPS 加速链路时，按官方资源页场景 3 的完整资源链组织依赖（上传与关联是不同步骤），不在本资源上拼出缺失资源。
- 它不是只读查询。填写现有 ID 只表达期望配置，不证明 ROS 已导入或接管现有关联，也不保证自动去重；现状查询见「现状查询与云端状态」，不能用本资源代替。
- 监听自身的协议、端口、证书引用与 TLS 策略属于 `ALIYUN::GA::Listener`；访问控制、转发规则、加速域名关联分别用 `ALIYUN::GA::AclsListenerAssociation`、`ALIYUN::GA::ForwardingRules`、`ALIYUN::GA::Domain`。证书项的 `Domain` 只描述附加证书生效域名，不能替代 `ALIYUN::GA::Domain` 的加速域名关联。

## 进入本页后的核对顺序

1. **监听协议**：确认目标监听确为 HTTPS，且本次授权范围只包含扩展证书关联。
2. **实例归属**：`ListenerId` 必须是 `AcceleratorId` 所指 GA 实例下的监听。两个 ID 来源不同、不能互相推断，也不能用终端节点组 ID、加速地域实例 ID 或域名代替；复用已有资源取用户确认或真实查询结果，同栈创建取对应资源实际返回值。
3. **真实证书 ID 与域名**：逐项确认 `Id` 是真实证书 ID，`Domain` 是该附加证书生效的域名；取自用户确认或真实 API 结果，不用占位值、示例值、证书名称或监听 ID 补齐。证书是否已上传、是否与域名匹配，以证书服务和云端查询为准。
4. **现有关联**：先查询该监听已关联的附加证书，区分新增关联、调整既有列表与把既有配置纳入模板，避免重复提交或误覆盖；纳入模板不等于已接管，未验证的导入/接管路径按新建关联评估新旧并存、切换与回退。
5. **必填与上限**：按「会改变设计或变更结果的约束」核对三项必填、列表最多 10 项且每项 `Domain`/`Id` 必填，重点确认没有遗漏 `AcceleratorId`、没有把证书列表写成字符串。
6. **当前 Schema**：会话暴露元数据接口时用 `GetResourceType` 核对必填属性、嵌套类型、可更新性和 `Fn::GetAtt` 返回；未暴露接口或查询失败时按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)处理——不改用文档检索抓同一官方页补 Schema，直接复用本页已转录的静态约束并一次性标注当前 Schema 未确认，不凭记忆或相邻资源补齐。

## 现状查询与云端状态

只读入口与返回字段见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)：先用 `DescribeListener` 或 `ListListeners` 核对监听协议、实例归属与状态，再用 `ListListenerCertificates` 取全已绑证书。上述只读与关联接口的 `RegionId` 为控制面地域，当前资料仅列 `cn-hangzhou`，非加速/源站地域；调用前查最新文档。返回项 `CertificateId` 非 ROS 输入项 `Id`；只读响应不等同 `Fn::GetAtt` 输出。

- [`AssociateAdditionalCertificatesWithListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateadditionalcertificateswithlistener) 明确：仅 HTTPS 监听支持扩展证书；`Id` 当前仅支持服务器证书；一个域名只能绑定一个扩展证书；同一 GA 实例内不支持并发绑定。同域名重复绑定、非服务器证书、同实例跨监听并行提交先改方案，不重试。
- 该接口异步：返回请求 ID 不代表完成。`DescribeListener` 的 `State` 为 `updating` 时只可查询，`active` 才表示绑定完成；不据此推断 SNI 命中、导入接管或流量切换。

## 会改变设计或变更结果的约束

- `AcceleratorId`（String，必填，不可更新，目标 GA 实例 ID）、`ListenerId`（String，必填，不可更新，目标 HTTPS 监听 ID）、`Certificates`（List，必填，可更新）三项都要写出，复用已有实例和监听也显式写实例 ID。`Certificates` 是对象列表，每项 `Domain`（String）与 `Id`（String）必填且可更新，一次最多 10 项（当前 Schema 摘要为 1–10 项）；超过 10 项不静默截断，也不假定拆分多次提交即可全部关联；先核对现有扩展证书与配额，再与用户确认方案。这是单次输入上限，不据此推断监听可关联证书的累计总量。
- **不要从相邻资源推断必填集合**：同为 `*ListenerAssociation`，`ALIYUN::GA::AclsListenerAssociation` 必填 `AclType`、`AclIds`、`ListenerId`，不含 `AcceleratorId`；本资源明确要求 `AcceleratorId`。`ALIYUN::GA::ForwardingRules` 也需要实例 ID，但列表语义不同。必填、可更新性和返回属性只按各自官方资源页与当前 Schema 核对，不因“监听 ID 已能唯一定位”而省略实例 ID。
- **更换实例或监听不能按原地更新设计**：这两个属性不可更新，重复提交同一模板不会让它们生效。先比较现有关联与目标配置，按当前 Schema 和变更预览评估替换、重建或重新关联，并把旧关联的停用、删除与回退列为显式计划。
- 证书列表及其项允许更新，只说明字段可改，不承诺无中断、自动接管、去重或流量切换；先预览，再核对下游引用与回退。
- 只授权扩展证书关联时，不为通过校验或消除冲突而静默修改、删除或重建既有监听、ACL 关联、转发规则、域名关联与 DNS 记录、终端节点组、加速地域或基础型加速 IP，也不顺带更换监听协议、端口或证书。确需调整时另列授权范围并评估业务影响与回退。

## 输入绑定与返回属性

- `Certificates` 是“域名 + 证书 ID”的对象列表，不是纯证书 ID 字符串列表或域名列表；外部输入用一个 `Json` 参数整体承载并整体引用，`Domain`、`Id` 是列表项字段，不平铺为 `Properties` 顶层属性。参数类型映射、`Default` 与 `Required`、`NoEcho` 等参数层通用纪律见[IaC 资源定位与校验的参数字段纪律](knowledge://clouds/aliyun/products/ga/resource-schema.md)。
- 逐个资源核对调用方明确绑定、其余参数的命名用途与下游引用：`AcceleratorId` 只承载实例 ID，`ListenerId` 只承载监听 ID，`Certificates` 只承载证书列表。防止把流程开关、字符串参数或其他资源的输入误接到 `Certificates`，也不因参数名或列表形状相似改接另一资源；保留调用方指定的既有绑定与参数类型。
- 创建型可用返回属性为 `Certificates`（附加证书）与 `ListenerId`（监听 ID），用 `Fn::GetAtt` 读取；返回清单中没有 `AcceleratorId`，需要实例 ID 时按其来源资源或接口核对。不能用输入参数、`Ref` 资源自身或只读查询响应替代，也不套用只读接口的返回清单。
- 资源按条件启用时，引用其输出使用一致的有效条件，避免资源未启用时求值；只调整启用分支时复用调用方指定的既有条件，保留未授权变更的参数与字段。

## 创建或更新失败的排查顺序

1. **先查现状与依赖**：复核监听协议、实例归属、真实证书 ID 与现有关联（本页第 1–4 步，只读 API 见「现状查询与云端状态」），不要先重试模板。
2. **输入参数或类型错误**：逐个资源核对调用方明确绑定、其余参数命名用途与下游引用，检查是否误用另一资源的输入；确认三项必填、`Certificates` 整体绑定对象列表，列表 1–10 项、每项 `Domain`/`Id` 必填。
3. **更新失败或替换提示**：定位是否改动 `AcceleratorId` 或 `ListenerId`；仅调整证书列表时确认没有顺带改动这两个不可更新属性，并复核项内字段与单次上限。更换实例/监听按「会改变设计或变更结果的约束」评估，不重复提交同一模板。
4. **类型或输出错误**：核对创建与只读查询各自支持的返回属性。创建型 `Fn::GetAtt` 只用 `Certificates`、`ListenerId`；只读响应中的 `CertificateId` 等不是 ROS 输出。需要实例 ID 时回到来源资源或接口，并核对下游引用与启用条件一致。
5. **工具、权限与状态**：分清工具未暴露、临时故障、查询为空、无权限与资源不存在。未暴露不是故障，不重试也不改抓文档页；临时故障短等待后重试同一调用一次，仍失败则如实报告，复用本页静态约束并标注未确认项。不据此删减必填属性、推断资源不受支持或改用另一套 IaC，也不反复重试同一检索或重复提交模板代替排查。
6. **部署结果**：以变更预览和云端状态查询确认；`DescribeListener` 的 `State` 为 `active` 后，再用 `ListListenerCertificates` 复核扩展证书列表。本地 JSON 解析、ROS 结构校验或 Schema 检查不证明证书已上传、关联已生效或 HTTPS 握手成功。

### 官方错误码对照

按[关联接口](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-associateadditionalcertificateswithlistener)与 [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener) 的错误码表先定位再决定是否重试；拼写按官方原文；未列错误查官方错误中心，不猜含义。

| 错误码 | 先核对 |
|--------|------------|
| `ProtocalIllegal.Listener` | 监听协议：目标须为 HTTPS |
| `NotExist.Accelerator` / `StateError.Accelerator` | 实例 ID 与当前状态 |
| `Resource.QuotaFull` | 现有扩展证书与配额；不靠拆分提交绕过 |
| `NotExist.Listener`（`DescribeListener`） | `ListenerId` 与实例归属 |
| HTTP 403 `Forbbiden.SubUser` / `Forbidden` | RAM 授权，非模板字段问题 |

## 易错边界与不推断的结论

- 常见误用：当成上传证书或创建监听、以为可原地换实例/监听、单次超过 10 项、证书列表写成字符串或开关、`Domain`/`Id` 平铺为顶层属性、用输入参数或只读返回冒充创建型输出、把 `CertificateId` 当成 ROS 输入字段名。
- 证书与域名是否匹配、SNI 实际命中哪张证书、是否覆盖全部业务域名、导入接管是否成功、流量何时切换，都不在本页推断；须以真实证书信息、变更预览和云端状态核对。
- 监听可关联扩展证书的累计上限本页未核实，现状与配额查询从[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)进入；摘录只作常见示例，不当完整枚举或校验白名单。
