# 定位并校验 GA 的 IaC 资源

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

地域、线路和已有资源查询见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

查询资源链前先在[GA 产品入口](knowledge://clouds/aliyun/products/ga/ga.md)确定实例、付费和路由类型，并查阅终端节点组与访问安全说明。

## 工具选择与查询顺序

1. 先按交付要求选定 ROS 或 Terraform，再查询该实现的当前 Schema；不要用另一实现的属性名、类型或枚举补全缺失字段。
2. 核对完整资源链及每个资源的必填属性、嵌套类型、可更新性和 `Fn::GetAtt` 等输出。资源名只是定位锚点，不代表当前版本支持全部能力。
3. 再查询运行时地域、线路、账号资格和已有资源；静态 Schema 与实时可用性不能互相替代。
4. Schema 缺失完整资源链或准确属性时，报告限制并询问是否切换实现；不得编造属性、用其他资源冒充或静默改用另一套 IaC。

ROS 查询：

`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<ROS 类型>"})`

例如 `<ROS 类型>` 为 `ALIYUN::GA::Domain`。Terraform 查询：

`aliyun_api(product="IaCService", version="2021-08-06", action="GetResourceType", params={"resourceType": "<Terraform 类型>"})`

Terraform 路径参数通过 `params.resourceType` 传入，由 API 元数据决定请求方式并编码路径，不显式设置 `style`、`method` 或 `pathname`。

只有元数据接口明确返回暂时不可用时，才在短暂等待后重试**同一调用一次**；仍失败应报告临时故障，不得据此判定资源不受支持，也不得猜测字段或静默切换 IaC。已核对的官方资源页可用于说明静态约束，但未确认的当前 Schema 项仍须明确标注。[ROS `Domain` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)

## 资源关系定位

| 能力 | ROS 查询锚点 | Terraform 查询锚点 |
|------|--------------|--------------------|
| 标准型实例 | `ALIYUN::GA::Accelerator` | `alicloud_ga_accelerator` |
| 监听 | `ALIYUN::GA::Listener` | `alicloud_ga_listener` |
| EIP 加速地域 | `ALIYUN::GA::IpSets`（[配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)） | `alicloud_ga_ip_set` |
| 智能路由终端节点组 | `ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups` | `alicloud_ga_endpoint_group` |
| CNAME 加速域名 | [`ALIYUN::GA::Domain`](knowledge://clouds/aliyun/products/ga/ga.md) | 查询当前 `alicloud_ga_*` 对应资源，不从 ROS 名称推导 |
| 转发规则与 ACL | `ALIYUN::GA::ForwardingRules`、`ALIYUN::GA::Acl`、`ALIYUN::GA::AclsListenerAssociation` | 查询 `alicloud_ga_*` 当前对应资源 |
| 基础带宽包及绑定 | `ALIYUN::GA::BandwidthPackage`、`ALIYUN::GA::BandwidthPackageAcceleratorAddition` | `alicloud_ga_bandwidth_package`、`alicloud_ga_bandwidth_package_attachment` |
| 基础型 | 查询当前 `ALIYUN::GA::Basic*` | 查询当前 `alicloud_ga_basic_*` |
| 自定义路由 | 查询当前 `ALIYUN::GA::*CustomRouting*` 及关联 Schema | 查询当前 `alicloud_ga_custom_routing_*` 完整资源链 |

选定 IaC 后，只生成该 Schema 当前返回的资源、属性、枚举和必填字段。不存在直接映射时报告差异。官方产品指南用于判断能力前提，资源 Schema 用于判断模板字段。
