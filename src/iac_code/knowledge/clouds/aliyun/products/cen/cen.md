# 云企业网 CEN

云企业网 CEN（Cloud Enterprise Network）是运行在阿里云私有全球网络上的一张高可用网络，通过转发路由器 TR（Transit Router）在跨地域 VPC 之间、VPC 与本地数据中心之间搭建私网通信通道，并支持在地域内定义互通、隔离与引流策略（[什么是云企业网](https://help.aliyun.com/zh/cen/product-overview/what-is-cen)、[云企业网产品文档](https://help.aliyun.com/zh/cen/)）。本页是 CEN 的产品与 ROS 模板编写入口：先说明产品用途与核心选型，再汇总关键约束；具体字段与条件在对应专题和官方资源 schema 中核对。本页知识面向 ROS 模板设计与离线核对；企业版转发路由器组网以同账号、单地域常见场景为主，不表示真实库存、权限、配额、费用或流量可达性已验证。

## 核心选型与导航

- 网络互通：需要多个 VPC 或 VPC 与本地数据中心经一张高可用私网统一转发时，先确定 CEN 实例，再由地域内企业版转发路由器接入 VPC，而不是在 VPC 之间复制点对点连接；是否采用还需结合网络规模、地域分布、路由隔离要求与运维成本评估。见[接入 VPC 到企业版转发路由器](knowledge://clouds/aliyun/products/cen/transit-router-vpc-attachment.md)。
- 路由控制：需要业务隔离、精确控制路由学习范围或指定下一跳与黑洞路由时，在系统路由表之外编排自定义路由表、关联转发、路由传播与静态路由。见[编排转发路由器路由](knowledge://clouds/aliyun/products/cen/transit-router-routing.md)。
- 流量观测：需要采集转发路由器流量用于审计、取证或排障并投递到日志服务 SLS 时，使用 `ALIYUN::CEN::Flowlog`；流日志只记录流量，不建立互通，也不替代路由配置。见[采集 CEN 流量日志并投递日志服务](knowledge://clouds/aliyun/products/cen/flowlog.md)。
- 查询已有实例：需要在 ROS 栈内查询 CEN 实例清单时用 `DATASOURCE::CEN::CenInstances`；让调用方选择单个已有实例时用无默认值参数配合选择器。数据源只查询资源，不创建或修改 CEN。见[查找并复用已有云企业网实例](knowledge://clouds/aliyun/products/cen/lookup-cen-instances.md)。
- 复用与新建：已有 CEN、转发路由器、VPC、交换机或连接优先复用，只有需要把生命周期纳入本栈时才新建；`Ref` 引用已声明资源的主 ID，`Fn::GetAtt` 取官方声明的其他输出属性。见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。

## 关键约束速览

- `CenId`、`TransitRouterId`、`VpcId`、网络实例连接（attachment）ID、转发路由器路由表 ID 标识不同对象，不可互相替代。
- 企业版转发路由器在普通单地域场景随 ROS 栈所在地域创建，不需要显式设置地域属性；跨账号、跨地域、VBR、VPN、ECR 与带宽场景需按对应官方文档单独确认，不能从单地域 VPC 互通结论类推。
- VPC 接入企业版转发路由器必须配置 `ZoneMappings`，每个映射的交换机须属于目标 VPC 且位于对应可用区；显式使用 `TransitRouterId` 选择转发路由器时，VPC 连接不需要再无条件添加 `CenId`。
- 关联转发（入流量在哪张表查下一跳）与路由传播（哪张表学习该连接的路由）语义不同，可分别配置到不同路由表。
- `ALIYUN::CEN::Flowlog`：`CenId` 必填；`Interval` 官方取值为 60 与 600 秒，默认 600；`ProjectName` 与 `LogStoreName` 长度 3–63，按名称指向所选地域内已创建的 SLS Project 与 Logstore；`TransitRouterAttachmentId` 接受 VPC、VPN、VBR、ECR 或跨地域连接 ID。条件组合以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog)为准。
- `DATASOURCE::CEN::CenInstances`：`Filter` 为可选列表，输出 `CenIds` 与 `Cens`；`RefreshOptions` 摘录可见取值为 `Always`、`Never`。过滤项结构与详情字段以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)为准。
- 官方摘录只给出部分取值时按常见示例处理并链接完整定义，不写成完整枚举或校验白名单；未确认的必填性、类型、枚举与嵌套层级不凭字段名推断。

## 查询顺序与临时失败处理

- 先用本地已核对的官方产品知识与资源 schema；未覆盖字段查询对应官方 ROS 资源页或 GetResourceType。
- 官方 schema、元数据或文档访问临时失败（如域名解析失败、元数据暂不可用）时，短暂等待后重试同一调用一次；仍失败则回退本地资料并明确标注未确认项，不得据此判定 API 或资源类型不受支持。
- 本地资料与官方 schema 冲突时以官方 schema 为准，并记录差异。

## 官方入口

- [云企业网产品文档](https://help.aliyun.com/zh/cen/)
- [什么是云企业网](https://help.aliyun.com/zh/cen/product-overview/what-is-cen)
- `ALIYUN::CEN::Flowlog`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog)
- `DATASOURCE::CEN::CenInstances`：[官方 ROS 数据源说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)
- 转发路由器、VPC 连接、路由表与路由条目的官方 schema 见对应专题。
- 跨产品参考（本目录外）：参数与选择器通用规范 `knowledge://clouds/aliyun/products/ros/template-parameters.md`；VPC 与交换机对象 `knowledge://clouds/aliyun/products/vpc/vpc.md`。
