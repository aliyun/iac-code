# 查询 GA 运行时可用性

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

IaC 调用与临时故障边界见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)。

## 查询入口

GA OpenAPI 使用具体接口文档指定的控制面地域。例如 [`CreateDomain`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-createdomain) 的 `RegionId` 当前资料仅列 `cn-hangzhou`，日志库关联相关接口同样如此；该值是 GA 控制面地域，既不是 `SlsRegionId` 也不是加速地域。调用其他接口前仍查其最新文档，不把该取值当作所有接口的统一默认值。

| 用途 | API | 关键输入与判断 |
|------|-----|----------------|
| 标准型加速地域 | `ListAvailableAccelerateAreas` | 可选 `AcceleratorId`；查询 Anycast 时按当前 API 传 `AccessMode` |
| 标准型加速地域现状 | [`ListIpSets`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listipsets)、[`DescribeIpSet`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describeipset) | 均必填 `RegionId`（GA 控制面地域，当前资料仅列 `cn-hangzhou`）；`ListIpSets` 另必填 `AcceleratorId`，按 `PageNumber`/`PageSize`（每页最大 10）翻页取全；`DescribeIpSet` 另必填 `IpSetId`。返回 `AccelerateRegionId`/`Bandwidth`/`IpVersion`/`IspType`/`IpSetId`/`State`/`IpAddressList` 及 `ServiceManaged`/`ServiceId` 托管标记，用于接管前现状清单与变更后复核，`State` 为 `active` 才就绪。接管判断见[加速地域专题](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md) |
| 基础型实例信息 | `GetBasicAccelerator` | 查询基础型实例信息并核对所属加速地域实例 ID；官方指引见[ROS `BasicAccelerateIp` 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)，完整输入与返回以当前 API 文档为准 |
| 基础型加速 IP 现状 | [`ListBasicAccelerateIps`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicaccelerateips) | 必填 `RegionId`、`IpSetId`，按 `MaxResults`/`NextToken` 翻页；返回 `AccelerateIpId`、`AcceleratorId`、`State`。取绑定输入与核对同实例见[基础型绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md) |
| 基础型终端节点现状 | [`ListBasicEndpoints`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicendpoints) | 必填 `RegionId`、`EndpointGroupId`，按 `MaxResults`/`NextToken` 翻页；返回 `EndpointId`、`EndpointGroupId`、`AcceleratorId`，用于核对终端节点与所属实例 |
| 基础型绑定现状 | [`ListBasicAccelerateIpEndpointRelations`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbasicaccelerateipendpointrelations) | 必填 `RegionId`、`AcceleratorId`，可选 `EndpointId`、`AccelerateIpId`；返回绑定双方的 ID 与 `State`。迁移判断见[基础型绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md) |
| 基础带宽包现状 | [`ListBandwidthPackages`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listbandwidthpackages)、[`DescribeBandwidthPackage`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describebandwidthpackage) | `RegionId` 必填（当前资料仅列 `cn-hangzhou`）；`DescribeBandwidthPackage` 另必填 `BandwidthPackageId`，返回 `Accelerators`/`State`/`Bandwidth`/`BandwidthType`/`ChargeType`；`ListBandwidthPackages` 按 `PageNumber`/`PageSize` 翻页取全，返回 `BandwidthPackages` 列表。绑定判断见[基础带宽包与实例绑定专题](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md) |
| GA 实例与基础带宽包 | [`DescribeAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describeaccelerator) | 必填 `RegionId`（当前资料仅列 `cn-hangzhou`）、`AcceleratorId`；返回 `BasicBandwidthPackage`（`InstanceId`/`Bandwidth`/`BandwidthType`）、`State`、`InstanceChargeType`、`BandwidthBillingType`，用于核对实例侧绑定与付费模式 |
| 带宽包绑定、解绑与替换 | [`BandwidthPackageAddAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-bandwidthpackageaddaccelerator)、[`BandwidthPackageRemoveAccelerator`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-bandwidthpackageremoveaccelerator)、[`ReplaceBandwidthPackage`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-replacebandwidthpackage) | 绑定/解绑必填 `RegionId`、`BandwidthPackageId`、`AcceleratorId`；替换必填 `RegionId`、新包 `BandwidthPackageId`、旧包 `TargetBandwidthPackageId`，`AcceleratorId` 可选。均为异步，同一实例不可并发对应操作；解绑前实例下不能有加速地域和终端节点组。条件与排查见[基础带宽包与实例绑定专题](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md) |
| 终端节点可用地域 | `ListAvailableBusiRegions` | 已有实例时传 `AcceleratorId` |
| 公网线路类型 | `ListIspTypes` | `BusinessRegionId`、实例类型和可选实例 ID |
| CNAME 域名现状 | 从当前 GA API 文档选择域名查询 API | 核对已有域名及其实例关联；接入判断见[主入口的 Domain 说明](knowledge://clouds/aliyun/products/ga/ga.md) |
| 源站验证 | ECS、VPC、SLB、OSS 等对应产品 API | 资源 ID、地域、VPC/VSwitch、地址 |
| SLS 项目/日志库与地域 | 从当前 SLS 官方 API 文档选择项目、日志库查询接口 | 核对 `SlsProjectName`、`SlsLogStoreName` 存在且所属地域即 `SlsRegionId`；官方投递目标是终端节点组所在地域，控制台默认与之一致，但不能用 GA 加速地域或控制面 `cn-hangzhou` 代替。关联条件见[终端节点组日志库关联专题](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md) |
| 终端节点组日志关联现状 | [`DescribeLogStoreOfEndpointGroup`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelogstoreofendpointgroup)、[`ListEndpointGroups`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listendpointgroups) | `DescribeLogStoreOfEndpointGroup` 必填 `RegionId`、`AcceleratorId`、`ListenerId` 和**单个** `EndpointGroupId`，返回 `SlsProjectName`/`SlsLogStoreName`/`SlsRegionId` 与绑定状态 `Status`（如 `on`）；`ListEndpointGroups` 必填 `RegionId`、`AcceleratorId`，可用 `ListenerId`、`AccessLogSwitch`（`on`）筛选，按 `PageNumber`/`PageSize`（每页最大 10）翻页。据此区分新建关联与变更既有配置 |
| 终端节点组归属与状态 | [`DescribeEndpointGroup`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describeendpointgroup) | 必填 `RegionId`、`EndpointGroupId`；返回 `AcceleratorId`/`ListenerId`/`EndpointGroupRegion` 及 `SlsProjectName`/`SlsLogStoreName`/`SlsRegion`/`AccessLogSwitch`，一次核对组归属、地域与日志关联；`State` 为 `updating` 表示仍在配置（只允许查询类操作），`active` 表示完成 |
| 解除关联与改日志配置 | [`DetachLogStoreFromEndpointGroup`](https://www.alibabacloud.com/help/zh/ga/developer-reference/api-ga-2019-11-20-detachlogstorefromendpointgroup)、[`UpdateLogStoreConfig`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-updatelogstoreconfig) | 解绑必填 `RegionId`、`AcceleratorId`、`ListenerId` 与 `EndpointGroupIds` **列表**；`UpdateLogStoreConfig` 必填 `RegionId`、`SlsProjectName`、`SlsLogStoreName`、`AcceleratorId`、`ListenerId` 与单个 `EndpointGroupId`，可选自定义 Header 开关，按项目/日志库定位既有关联而非更换关联对象。关联与解绑接口均为异步且同一实例内不可并发。变更判断见[终端节点组日志库关联专题](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md) |
| 监听与 ACL 现状 | [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener)、[`GetAcl`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-getacl) | `DescribeListener` 必填 `RegionId`、`ListenerId`，返回 `AclType`、`RelatedAcls`（`AclId`/`Status`）与 `State`；`GetAcl` 必填 `RegionId`、`AclId`，返回 `AclEntries`（`Entry`/`EntryDescription`）、`AclStatus` 与 `RelatedListeners`（`ListenerId`/`AclType`/`AcceleratorId`）。先查监听现有关联与当前生效类型，再逐组查 IP 条目；监听仍在变更中时只读复查。排查见[放行方向排查专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-troubleshooting.md)，迁移见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md) |
| HTTPS 监听扩展证书现状 | [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener)、[`ListListeners`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlisteners)、[`ListListenerCertificates`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlistenercertificates) | `DescribeListener` 必填 `RegionId`、`ListenerId`，返回 `Protocol`/`AcceleratorId`/`State`/证书引用 `Certificates`（`Type`/`Id`）；`ListListeners` 必填 `RegionId`、`AcceleratorId`，按 `PageNumber`/`PageSize` 分页；`ListListenerCertificates` 必填 `RegionId`、`AcceleratorId`、`ListenerId`，不传 `Role` 时默认与扩展证书都返回，沿 `NextToken` 取全，返回项含 `CertificateId`/`IsDefault`/`Domain`/`State`。配置与排查见[HTTPS 监听扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md) |

`ALIYUN::GA::IpSets` 的数量、带宽、不可更新字段与既有地域接管保护见[加速地域配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。

## 筛选顺序

1. 用户指定的实例类型、付费模式、地域、协议、端口、IP 版本、接入方式和源站类型均为硬约束。
2. 按目标专题的意图分支决定是否需要查询；生成或变更模板前按专题通道判定核对当前资源 Schema，确认完整资源链、必填属性、可更新性和枚举，已有有效结果复用。基础型加速 IP 的分流见[基础型加速 IP 创建与变更](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-operations.md)。
3. 需要新建或核对运行时条件时，查询加速地域、终端节点地域和线路的当前可用性，并验证源站资源与地域一致。
4. CNAME 接入还要查询域名现有关联；已有 GA 实例和权威 DNS 记录分别核验，不能用其中一项代替另一项。
5. 能力需要额外资格或 Schema 缺失时，报告限制并给出可选实现；不得静默换 IaC、地域、协议或产品类型。
6. 没有满足全部硬约束的组合时，说明冲突并请用户调整约束。

查询失败与查询为空不是同一结论：临时 API 故障不能解释成地域、资源或域名不可用。无法确认时如实报告，并以当前 API 文档和接口状态复核，不推断能力不存在。
