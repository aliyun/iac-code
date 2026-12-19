# 定位并校验 GA 的 IaC 资源

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

地域、线路和已有资源查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

查询资源链前先在[GA 产品入口](knowledge://clouds/aliyun/products/ga/ga.md)确定实例、付费和路由类型，并查阅终端节点组与访问安全说明。

## 工具选择与查询顺序

1. 先按交付要求选定 ROS 或 Terraform，再查询该实现的当前 Schema；不要用另一实现的属性名、类型或枚举补全缺失字段。
2. 核对完整资源链及每个资源的必填属性、嵌套类型、可更新性和 `Fn::GetAtt` 等输出。资源名只是定位锚点，不代表当前版本支持全部能力。
3. 再查询运行时地域、线路、账号资格和已有资源；静态 Schema 与实时可用性不能互相替代。
4. Schema 缺失完整资源链或准确属性时，报告限制并询问是否切换实现；不得编造属性、用其他资源冒充或静默改用另一套 IaC。

ROS 用 `GetResourceType` 查询目标 ROS 类型，例如 `ALIYUN::GA::Domain`；Terraform 用 IaCService 的 `GetResourceType` 查询目标 Terraform 类型。请求参数、路径和返回结构以当前 API 文档为准。

查询暂时失败时报告临时故障，并区分其与资源不受支持；不得猜测字段或静默切换 IaC。已核对的官方资源页可用于说明静态约束，但未确认的当前 Schema 项仍须明确标注。[ROS `Domain` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)

官方文档检索或网络查询失败（如域名解析临时故障）时，同样按临时故障处理：不反复重试同一检索，也不据此推断 GA 资源、属性或能力不存在；先复用产品入口、本页与相关专题中已核对的静态约束。查找 GA 字段、枚举或返回属性时，检索范围先限定在 GA 产品入口、其链接的专题和官方资源页；其他产品页面的参数示例只能作通用语法线索，不能当作 GA Schema 依据，也不用跨产品全库检索补齐 GA 缺口。通用模板规范与本产品页、调用方逐项要求或当前 Schema 冲突时，以产品 Schema 与调用方逐项要求为准，缺失项如实报告。

## 资源关系定位

| 能力 | ROS 查询锚点 | Terraform 查询锚点 |
|------|--------------|--------------------|
| 标准型实例 | `ALIYUN::GA::Accelerator` | `alicloud_ga_accelerator` |
| 监听 | `ALIYUN::GA::Listener` | `alicloud_ga_listener` |
| EIP 加速地域 | `ALIYUN::GA::IpSets`（[配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)） | `alicloud_ga_ip_set` |
| 智能路由终端节点组 | `ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups` | `alicloud_ga_endpoint_group` |
| CNAME 加速域名 | [`ALIYUN::GA::Domain`](knowledge://clouds/aliyun/products/ga/ga.md) | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 转发规则 | `ALIYUN::GA::ForwardingRules`（[迁移与保护](knowledge://clouds/aliyun/products/ga/forwarding-rules-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| 监听 ACL 关联 | `ALIYUN::GA::Acl`、`ALIYUN::GA::AclsListenerAssociation`（[迁移与保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)） | 查询 `alicloud_ga_*` 当前对应资源 |
| 基础带宽包及绑定 | `ALIYUN::GA::BandwidthPackage`、`ALIYUN::GA::BandwidthPackageAcceleratorAddition` | `alicloud_ga_bandwidth_package`、`alicloud_ga_bandwidth_package_attachment` |
| 基础型（含加速 IP） | 查询当前 `ALIYUN::GA::Basic*`；加速 IP 用 `ALIYUN::GA::BasicAccelerateIp`（[创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)） | 查询当前 `alicloud_ga_basic_*` 对应资源 |
| 自定义路由 | 查询当前 `ALIYUN::GA::*CustomRouting*` 及关联 Schema | 查询当前 `alicloud_ga_custom_routing_*` 完整资源链 |

选定 IaC 后，只生成该 Schema 当前返回的资源、属性、枚举和必填字段。Schema 返回的 `AllowedValues` 约束资源属性取值；只有调用方逐项点名参数取值限制时才写入参数的 `AllowedValues`，不要把资源枚举或范围约束自动复制到参数（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不存在直接映射时报告差异。官方产品指南用于判断能力前提，资源 Schema 用于判断模板字段。
