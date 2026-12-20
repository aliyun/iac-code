# 定位并校验 GA 的 IaC 资源

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

地域、线路和已有资源查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

查询资源链前先在[GA 产品入口](knowledge://clouds/aliyun/products/ga/ga.md)确定实例、付费和路由类型，再只读目标资源依赖链上的专题：绑定/关联类资源只需绑定双方对象的说明，链路涉及监听、终端节点组或访问安全时才读对应专题，未涉及的专题不预读。

## 工具选择与查询顺序

1. 先按交付要求选定 ROS 或 Terraform，再查询该实现的当前 Schema；不要用另一实现的属性名、类型或枚举补全缺失字段。
2. 核对完整资源链及每个资源的必填属性、嵌套类型、可更新性和 `Fn::GetAtt` 等输出。资源名只是定位锚点，不代表当前版本支持全部能力；名称相近的资源（如同为 `*ListenerAssociation`）必填属性与返回属性也可能不同，逐个按各自资源页与当前 Schema 核对，不互相套用，也不因监听 ID 已能唯一定位而省略实例 ID。
3. 再查询运行时条件与已有资源：复用或接管时先取已有资源现状，再核对地域、线路和账号资格；新建时核对所选地域与线路可用性，依赖对象已存在且 ID 经调用方确认时不为新建重复查询其现状。静态 Schema 与实时可用性不能互相替代。
4. Schema 缺失完整资源链或准确属性时，报告限制并询问是否切换实现；不得编造属性、用其他资源冒充或静默改用另一套 IaC。

仅新建且依赖 ID 已由调用方确认时，产品入口的资源条目已给出必填与返回契约，按本页参数纪律配置即可，不预读迁移分支或运行时可用性专题；纳管、换 ID、换绑、地域/线路资格或已有资源现状存疑时再读对应专题。

ROS 模板的 `ROSTemplateFormatVersion` 必填，当前官方支持版本为 `2015-09-01`；不要套用其他 IaC 或相邻示例的版本号。模板结构见[ROS 模板语法](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)。

ROS 用 `GetResourceType` 查询目标 ROS 类型，例如 `ALIYUN::GA::Domain`；Terraform 用 IaCService 的 `GetResourceType` 查询目标 Terraform 类型。请求参数、路径和返回结构以当前 API 文档为准。

**先确认通道，再发起查询**：当前 Schema 只能来自本次会话实际暴露的元数据接口，工具清单以会话为准，不按记忆假设某个元数据工具存在。`aliyun_doc_search`、`aliyun_api_doc`、`web_fetch` 是文档通道，返回文档而不是当前 Schema。会话未暴露元数据接口时，不要为补 Schema 改用这些通道去抓同一官方资源页：直接复用产品入口与专题中已按官方资源页核对的静态约束（必填、可更新、上限、返回属性）和调用方逐项要求完成配置，并一次性标注当前 Schema 未确认。

**区分工具未暴露、临时故障与不支持**：

- 工具未暴露：不是故障，也不代表资源不受支持；不重试、不改抓文档页，按上段复用已核对静态约束并标注未确认项。
- 调用临时失败（含域名解析故障）：短等待后重试同一调用一次；仍失败则如实报告，复用本页与专题中已核对的静态约束并标注未确认项，不据记忆或相邻资源补齐必填属性，也不重复提交模板代替排查。
- 调用成功但资源或属性缺失：属于空结果或不支持，报告限制并给出可选实现；不得猜测字段、删减必填属性或静默切换 IaC。

已核对的官方资源页可用于说明静态约束，但未确认的当前 Schema 项仍须明确标注。[ROS `Domain` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)

文档检索或网络查询失败（如域名解析临时故障）同样按临时故障处理，不反复重试同一检索，也不据此推断 GA 资源、属性或能力不存在。查找 GA 字段、枚举或返回属性时，检索范围先限定在 GA 产品入口、其链接的专题和官方资源页；入口与目标专题已按官方资源页核对的必填、绑定、上限与返回属性直接复用，不再用全库检索重复取证。已读入口与目标专题后，不再对同一 GA 目录做内容级检索重复取证同一类型；确需定位未读页面锚点时用文件名匹配模式，确需内容检索时把路径限定到 GA 产品目录而不是整个 `knowledge://`。参数命名与模板字段等通用约定以调用方逐项要求为准，产品侧落实见下文“参数字段与取值限制纪律”，不为确认这些通用约定去读其他产品专题；其他产品页面的参数示例只能作通用语法线索，不能当作 GA Schema 依据，也不用跨产品全库检索补齐 GA 缺口。通用模板规范与本产品页、调用方逐项要求或当前 Schema 冲突时，以产品 Schema 与调用方逐项要求为准，缺失项如实报告。

## 资源关系定位

| 能力 | ROS 查询锚点 | Terraform 查询锚点 |
|------|--------------|--------------------|
| 标准型实例 | `ALIYUN::GA::Accelerator` | `alicloud_ga_accelerator` |
| 监听 | `ALIYUN::GA::Listener` | `alicloud_ga_listener` |
| EIP 加速地域 | `ALIYUN::GA::IpSets`（[配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)） | `alicloud_ga_ip_set` |
| 智能路由终端节点组 | `ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups`（[批量创建条件与排查](knowledge://clouds/aliyun/products/ga/batch-endpoint-groups-creation.md)） | `alicloud_ga_endpoint_group` |
| 终端节点组日志库关联 | `ALIYUN::GA::LogStoreToEndpointGroupAttachment`（[关联条件与变更](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)） | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| CNAME 加速域名 | [`ALIYUN::GA::Domain`](knowledge://clouds/aliyun/products/ga/ga.md) | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 转发规则 | `ALIYUN::GA::ForwardingRules`（[迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| 监听 ACL 关联 | `ALIYUN::GA::Acl`、`ALIYUN::GA::AclsListenerAssociation`（[迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| HTTPS 监听扩展证书 | `ALIYUN::GA::CertificatesListenerAssociation`（[配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)） | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 基础带宽包及绑定 | `ALIYUN::GA::BandwidthPackage`、[`ALIYUN::GA::BandwidthPackageAcceleratorAddition`](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md) | `alicloud_ga_bandwidth_package`、`alicloud_ga_bandwidth_package_attachment` |
| 基础型（加速 IP 与绑定） | 查询当前 `ALIYUN::GA::Basic*`；加速 IP 用 `ALIYUN::GA::BasicAccelerateIp`（[创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)），加速 IP 与终端节点绑定用 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`（[迁移与保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)） | 查询当前 `alicloud_ga_basic_*` 对应资源 |
| 自定义路由 | 查询当前 `ALIYUN::GA::*CustomRouting*` 及关联 Schema | 查询当前 `alicloud_ga_custom_routing_*` 完整资源链 |

选定 IaC 后，只生成该 Schema 当前返回的资源、属性、枚举和必填字段；参数层的类型映射与字段纪律见下文“参数字段与取值限制纪律”。不存在直接映射时报告差异。官方产品指南用于判断能力前提，资源 Schema 用于判断模板字段。

## 参数字段与取值限制纪律

本节适用于本产品各 ROS 资源的参数层，依据[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，按调用方逐项点名的字段落实，不整段照抄官方示例。各资源专题只补充该资源特有的绑定、上限与易错点，不重复本节。

- 参数类型按所承载属性的 Schema 类型选择：字符串用 `String`，对象或列表用 `Json`，整数用 `Number`。列表与对象用一个 `Json` 参数整体承载并整体引用，不拆成逐项字符串参数，也不平铺为 `Properties` 顶层属性。
- 调用方要求“无默认值的必填参数”时逐项绑定且不写 `Default`：创建资源栈时未传入值且无默认值，ROS 会报错，参数因此已经必填。不要把“必填”改写成 `Required: true`；`Required` 仅在控制台前端体现效果，不影响参数校验，未被点名时不添加。反向同样成立：资源属性必填不推出参数必须无 `Default`，是否给默认值按调用方要求。
- 资源 Schema 的 `AllowedValues` 约束资源属性取值，不自动复制到参数层。参数层 `AllowedValues` 只落实调用方逐项点名的取值限制，值与顺序原样沿用；仅要求类型遵循资源定义或限定不额外加字段时不补写枚举，也不把范围约束展开成枚举。列表或对象由一个 `Json` 参数整体承载时，嵌套项的官方取值（如加速地域项的 `IpVersion`、`IspType`）仍是资源属性约束，不展开为参数层 `AllowedValues`，也不为嵌套项另立参数。
- 参数定义内的字段逐项清点：`Json` 参数按调用方要求开启 `NoEcho` 时写布尔值 `true`；未点名不补 `Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`、`MinLength`、`MaxLength` 等字段，也不添加 `Metadata` 参数分组。
- 保留调用方给出的参数名与 `Ref`、`Fn::GetAtt` 绑定和引用目标，逐项核对是否误用相邻资源的同名或近名属性，不因参数名或列表形状相似改接另一资源的输入；输出不用输入参数替代资源返回值。各资源专属的绑定与易混字段见对应专题。

## 实例付费字段映射

选型判断见[GA 产品入口](knowledge://clouds/aliyun/products/ga/ga.md)。标准型按量付费 + 智能路由：ROS `InstanceChargeType:POSTPAY`、`BandwidthBillingType:CDT`，Terraform `payment_type:PayAsYouGo`、`bandwidth_billing_type:CDT`，无需基础带宽包。标准型包年包月：ROS `PREPAY` + `BandwidthPackage`，Terraform `Subscription` + `BandwidthPackage`，创建并绑定基础带宽包。基础型：ROS `ChargeType`，Terraform `payment_type`。`Spec`、价格与可售带宽以当前 Schema 和售卖能力为准。
