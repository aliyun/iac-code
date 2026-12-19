# 查询 GA 运行时可用性

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

IaC 调用与临时故障边界见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)。

## 查询入口

GA OpenAPI 使用具体接口文档指定的控制面地域。例如 [`CreateDomain`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-createdomain) 的 `RegionId` 当前资料仅列 `cn-hangzhou`；调用其他接口前仍查其最新文档，不把该取值当作所有接口的统一默认值。

| 用途 | API | 关键输入与判断 |
|------|-----|----------------|
| 标准型加速地域 | `ListAvailableAccelerateAreas` | 可选 `AcceleratorId`；查询 Anycast 时按当前 API 传 `AccessMode` |
| 基础型实例信息 | `GetBasicAccelerator` | 查询基础型实例信息并核对所属加速地域实例 ID；官方指引见[ROS `BasicAccelerateIp` 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)，完整输入与返回以当前 API 文档为准 |
| 终端节点可用地域 | `ListAvailableBusiRegions` | 已有实例时传 `AcceleratorId` |
| 公网线路类型 | `ListIspTypes` | `BusinessRegionId`、实例类型和可选实例 ID |
| CNAME 域名现状 | 从当前 GA API 文档选择域名查询 API | 核对已有域名及其实例关联；接入判断见[主入口的 Domain 说明](knowledge://clouds/aliyun/products/ga/ga.md) |
| 源站验证 | ECS、VPC、SLB、OSS 等对应产品 API | 资源 ID、地域、VPC/VSwitch、地址 |
| 监听与 ACL 现状 | 从当前 GA API 文档选择监听与 ACL 查询 API | 核对监听、策略组、IP 条目及现有关联；迁移判断见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md) |
| HTTPS 监听扩展证书现状 | [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener)、[`ListListeners`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlisteners)、[`ListListenerCertificates`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listlistenercertificates) | `DescribeListener` 必填 `RegionId`、`ListenerId`，返回 `Protocol`/`AcceleratorId`/`State`/证书引用 `Certificates`（`Type`/`Id`）；`ListListeners` 必填 `RegionId`、`AcceleratorId`，按 `PageNumber`/`PageSize` 分页；`ListListenerCertificates` 必填 `RegionId`、`AcceleratorId`、`ListenerId`，不传 `Role` 时默认与扩展证书都返回，沿 `NextToken` 取全，返回项含 `CertificateId`/`IsDefault`/`Domain`/`State`。配置与排查见[HTTPS 监听扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md) |

`ALIYUN::GA::IpSets` 的数量、带宽和不可更新字段排查见[加速地域配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)。

## 筛选顺序

1. 用户指定的实例类型、付费模式、地域、协议、端口、IP 版本、接入方式和源站类型均为硬约束。
2. 查询所选 IaC 的当前资源 Schema，确认完整资源链、必填属性、可更新性和枚举。
3. 查询加速地域、终端节点地域和线路的当前可用性，并验证源站资源与地域一致。
4. CNAME 接入还要查询域名现有关联；已有 GA 实例和权威 DNS 记录分别核验，不能用其中一项代替另一项。
5. 能力需要额外资格或 Schema 缺失时，报告限制并给出可选实现；不得静默换 IaC、地域、协议或产品类型。
6. 没有满足全部硬约束的组合时，说明冲突并请用户调整约束。

查询失败与查询为空不是同一结论：临时 API 故障不能解释成地域、资源或域名不可用。无法确认时如实报告，并以当前 API 文档和接口状态复核，不推断能力不存在。
