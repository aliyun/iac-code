# 云企业网 CEN

云企业网 CEN（Cloud Enterprise Network）是运行在阿里云私有全球网络上的高可用网络，通过转发路由器 TR（Transit Router）在跨地域专有网络 VPC 之间、VPC 与本地数据中心之间搭建私网通信通道，并支持在地域内定义互通、隔离与引流策略（[什么是云企业网](https://help.aliyun.com/zh/cen/product-overview/what-is-cen)、[云企业网产品文档](https://help.aliyun.com/zh/cen/)）。在 ROS 中，`ALIYUN::CEN::*` 资源用于搭建网络与转发策略，`DATASOURCE::CEN::*` 资源用于查询已有对象。

## 核心选型

- **组网骨架**：一个 CEN 实例承载整张网络；每个地域由一个企业版转发路由器接入网络实例并转发查表，VPC 通过 VPC 连接（attachment）接入。配置判断见[打通地域内 VPC 互通](knowledge://clouds/aliyun/products/cen/transit-router-networking.md)。
- **互通还是隔离**：默认的关联转发与路由传播决定开箱互通；需要分域隔离或定向引流时，另建自定义路由表并显式配置关联与传播。见[规划互通、隔离与引流](knowledge://clouds/aliyun/products/cen/route-control.md)。
- **复用、新建还是只查询**：已有 CEN、转发路由器、VPC、交换机由调用方通过无默认值参数传入并配置选择器；同栈新建则声明资源后用 `Ref` 连线；只需要账号内 CEN 实例清单时用 `DATASOURCE::CEN::CenInstances`，不要为此新建实例。见[复用已有网络资源与查询 CEN 实例](knowledge://clouds/aliyun/products/cen/reuse-and-query.md)。
- **流量可观测**：需要留存流量记录时，用 `ALIYUN::CEN::Flowlog` 把转发路由器或某个连接的流量投递到日志服务 SLS 的 project 与 Logstore。见[采集转发路由器流量日志](knowledge://clouds/aliyun/products/cen/flow-log.md)。

## 关键约束

- 五类 ID 不可互换：`CenId`、`TransitRouterId`、`VpcId`、`TransitRouterAttachmentId`、`TransitRouterRouteTableId`。路由关联与传播必须使用连接 ID 加路由表 ID，不能用 VPC ID 或转发路由器 ID 代替。
- `Ref` 指向已声明资源时返回其主资源 ID；其他属性用 `Fn::GetAtt`，且只能取该资源类型官方输出列表中的属性（如 `DATASOURCE::CEN::CenInstances` 的 `CenIds`、`Cens`）。参数与伪参数不能作为 `Fn::GetAtt` 的目标，两类运算符的合法目标分别核对。
- VPC 连接中的交换机必须属于目标 VPC 且位于对应可用区，可用区须支持企业版转发路由器。
- 场景选择（可用区数量、开关取值、路由表拓扑、映射顺序）不能推广为产品全局限制；修改既有模板时不得据本页约束删除非目标资源或既有转发关系。

## 字段核对与离线回退

必填性、类型、枚举、取值范围、嵌套层级与输出属性未确认时，核对官方 ROS 资源页或 `GetResourceType`，不得凭字段名或 API/SDK 参数推断 ROS 层级；嵌套字段要写明所属资源与完整属性路径。文档或元数据出现临时失败（如域名解析失败、元数据暂不可用）时，短暂等待后重试同一调用一次；仍失败则报告临时失败并回退到随包离线资料，不得据此判定 API 或资源类型不受支持，仍无法确认的字段在交付说明中标注。

## 相关导航

- 模板参数、选择器与展示元数据写法：[模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- VPC 与交换机对象：[专有网络 VPC](knowledge://clouds/aliyun/products/vpc/vpc.md)

## 适用边界

组网与路由专题限定同账号、单地域企业版转发路由器拓扑；跨账号、跨地域、VBR 与 VPN 接入需要各自的官方文档与检查，不能从单地域 VPC 连接场景类推。以上均为设计与离线判断，不代表真实库存、可用区能力、网段冲突、权限、配额、费用、回程路由或流量可达性已验证，也不构成部署通过的证明。
