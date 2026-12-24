# 定位并校验 GA 的 IaC 资源

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

地域、线路和已有资源查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

先按[实例、付费模式与路由选择](knowledge://clouds/aliyun/products/ga/instance-routing.md)确定资源链，再核对[终端节点和源站依赖](knowledge://clouds/aliyun/products/ga/endpoint-operations.md)。

## 工具选择与查询顺序

1. 先按交付要求选定 ROS 或 Terraform，再查询该实现的当前 Schema；不要用另一实现的属性名、类型或枚举补全缺失字段。
2. 核对完整资源链及每个资源的必填属性、嵌套类型、可更新性和 `Fn::GetAtt` 等输出。资源名只是定位锚点，不代表当前版本支持全部能力；名称相近的资源（如同为 `*ListenerAssociation`）必填属性与返回属性也可能不同，逐个按各自资源页与当前 Schema 核对，不互相套用，也不因监听 ID 已能唯一定位而省略实例 ID。
3. 再查询运行时地域、线路、账号资格和已有资源；静态 Schema 与实时可用性不能互相替代。
4. Schema 缺失完整资源链或准确属性时，报告限制并询问是否切换实现；不得编造属性、用其他资源冒充或静默改用另一套 IaC。

ROS 模板的 `ROSTemplateFormatVersion` 必填，当前官方支持版本为 `2015-09-01`；不要套用其他 IaC 或相邻示例的版本号。模板结构见[ROS 模板语法](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)。

## 查询当前 Schema

会话提供 `aliyun_api` 时，分别按以下形式调用元数据接口。使用其他工具时按其接口定义传参。

- ROS 使用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`，类型填完整的 ROS 资源名，例如 `ALIYUN::GA::Domain`。
- Terraform 使用 `aliyun_api(product="IaCService", version="2021-08-06", action="GetResourceType", params={"resourceType": "<类型>"})`，类型填 Terraform 资源名，例如 `alicloud_ga_accelerator`。路径参数通过 `params.resourceType` 传入，由 API 元数据决定请求方式并编码路径，不显式设置 `style`、`method` 或 `pathname`。

生成可部署模板前，必须查询当前 Schema 和可用性 API。只有所选实现返回完整资源链、准确属性且运行时约束已核实，才能据此生成。Anycast、自定义路由、WAF、跨境线路、高防、大规格和特定 ISP 等能力要先核对地域、账号资格与产品限制，未确认不得默认启用。证书、已有资源 ID、外部源站 IP 或域名由用户提供或从真实 API 结果选择，禁止编造。

### 查询受阻时

- 没有可用的元数据接口时，可查阅目标资源的官方文档，例如 [ROS Domain 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)，核对静态字段、约束和返回值。文档无法确认当前 Schema、账号资格或部署结果。
- 确认临时故障后，稍候并重试同一调用一次。仍失败或无权限时，报告受阻的查询和未确认项。工具不可用或查询失败不代表资源不受支持。
- 查询成功但结果为空或缺少资源、属性时，先检查类型、版本和请求参数。确认缺失后说明限制，不用文档示例或相邻资源补齐，也不擅自切换实现。

无法完成实时校验时，说明还需核对的属性和运行条件。如需离线草稿，仅按官方文档和调用方要求列出有依据的配置，明确标注当前 Schema 或可用性未确认，不能作为已验证的可部署模板。调用方要求与当前 Schema 冲突时指出冲突，请用户确认调整方案。

## 资源关系定位

| 能力 | ROS 查询锚点 | Terraform 查询锚点 |
|------|--------------|--------------------|
| 标准型实例 | `ALIYUN::GA::Accelerator` | `alicloud_ga_accelerator` |
| 监听 | `ALIYUN::GA::Listener` | `alicloud_ga_listener` |
| EIP 加速地域 | `ALIYUN::GA::IpSets`（[配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)） | `alicloud_ga_ip_set` |
| 智能路由终端节点组 | `ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups` | `alicloud_ga_endpoint_group` |
| 终端节点组日志库关联 | `ALIYUN::GA::LogStoreToEndpointGroupAttachment`（[关联条件与变更](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)） | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| CNAME 加速域名 | [`ALIYUN::GA::Domain`](knowledge://clouds/aliyun/products/ga/domain-access.md) | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 转发规则 | `ALIYUN::GA::ForwardingRules`（[迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| 监听 ACL 关联 | `ALIYUN::GA::Acl`、`ALIYUN::GA::AclsListenerAssociation`（[迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| HTTPS 监听扩展证书 | `ALIYUN::GA::CertificatesListenerAssociation`（[配置与排查](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)） | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 基础带宽包及绑定 | `ALIYUN::GA::BandwidthPackage`、`ALIYUN::GA::BandwidthPackageAcceleratorAddition` | `alicloud_ga_bandwidth_package`、`alicloud_ga_bandwidth_package_attachment` |
| 基础型（含加速 IP） | 查询当前 `ALIYUN::GA::Basic*`；加速 IP 用 `ALIYUN::GA::BasicAccelerateIp`（[创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)） | 查询当前 `alicloud_ga_basic_*` 对应资源 |
| 自定义路由 | 查询当前 `ALIYUN::GA::*CustomRouting*` 及关联 Schema | 查询当前 `alicloud_ga_custom_routing_*` 完整资源链 |

选定 IaC 后，只生成该 Schema 当前返回的资源、属性、枚举和必填字段。没有直接映射时说明差异。参数层的类型映射与字段约束见下文。

## 参数字段与取值限制纪律

本节适用于本产品各 ROS 资源的参数层，依据[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，按调用方逐项点名的字段落实，不整段照抄官方示例。各资源专题只补充该资源特有的绑定、上限与易错点，不重复本节。

- 参数类型按所承载属性的 Schema 类型选择：字符串用 `String`，对象或列表用 `Json`，整数用 `Number`。列表与对象用一个 `Json` 参数整体承载并整体引用，不拆成逐项字符串参数，也不平铺为 `Properties` 顶层属性。
- 调用方要求“无默认值的必填参数”时逐项绑定且不写 `Default`：创建资源栈时未传入值且无默认值，ROS 会报错，参数因此已经必填。不要把“必填”改写成 `Required: true`；`Required` 仅在控制台前端体现效果，不影响参数校验，未被点名时不添加。反向同样成立：资源属性必填不推出参数必须无 `Default`，是否给默认值按调用方要求。
- 资源 Schema 的 `AllowedValues` 约束资源属性取值，不自动复制到参数层。参数层 `AllowedValues` 只落实调用方逐项点名的取值限制，值与顺序原样沿用；仅要求类型遵循资源定义或限定不额外加字段时不补写枚举，也不把范围约束展开成枚举。
- 参数定义内的字段逐项清点：`Json` 参数按调用方要求开启 `NoEcho` 时写布尔值 `true`；未点名不补 `Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`、`MinLength`、`MaxLength` 等字段，也不添加 `Metadata` 参数分组。
- 保留调用方给出的参数名与 `Ref`、`Fn::GetAtt` 绑定和引用目标，逐项核对是否误用相邻资源的同名或近名属性，不因参数名或列表形状相似改接另一资源的输入；输出不用输入参数替代资源返回值。各资源专属的绑定与易混字段见对应专题。

## 实例付费字段映射

标准型按量付费、包年包月及基础型的 ROS 与 Terraform 字段对照见[实例付费与带宽依赖](knowledge://clouds/aliyun/products/ga/instance-routing.md)。
