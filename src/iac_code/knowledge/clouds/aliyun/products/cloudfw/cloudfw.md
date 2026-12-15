# 云防火墙（Cloud Firewall）

云防火墙统一管控云上边界的访问控制与入侵防御：互联网边界防护公网资产进出流量，NAT 边界防护 VPC 内资源经 NAT 网关访问公网的流量，VPC 边界防护跨 VPC 以及 VPC 与本地数据中心之间的东西向流量，主机边界通过托管 ECS 安全组管控 ECS 出入流量；同时提供日志分析与企业多账号统一管理能力（见[什么是云防火墙](https://help.aliyun.com/zh/cloud-firewall/product-overview/what-is-cloud-firewall)）。在 ROS 中，`ALIYUN::CLOUDFW::Instance` 用于开通实例并购买防护规格，`DATASOURCE::CLOUDFW::AddressBook` 用于按 UUID 只读查询一个已存在的地址簿，供访问控制策略等下游配置引用。

## 核心选型

- 开通防护还是读取已有配置：新购或调整防护规格用 `ALIYUN::CLOUDFW::Instance`；只需读取已有地址簿内容用 `DATASOURCE::CLOUDFW::AddressBook`（只读，不创建地址簿）。两者无创建依赖，可独立声明。
- 计费方式：实例唯一必填属性是 `PayType`，按量付费取 `PayAsYouGo`，包年包月取 `Subscription` 并搭配合法的 `Period`/`PeriodUnit` 组合；官方枚举还接受多种预付费/后付费别名。别名清单、时长组合与参数枚举取舍见[开通实例：计费、版本与容量决策](knowledge://clouds/aliyun/products/cloudfw/instance-purchase.md)。
- 版本与容量：`Spec` 取 `PremiumVersion`（高级版）、`EnterpriseVersion`（企业版）、`UltimateVersion`（旗舰版）。高级版防护公网资产，企业版与旗舰版覆盖公网、VPC 与主机资产；版本还会改变公网 IP 防护数上限、`VpcFirewallNum` 是否生效与 NAT 带宽默认包含情况。先定版本再配容量，具体数值见同一专题。
- 复用已有实例还是同栈新建：`IgnoreExisting` 决定 ROS 是否执行唯一性检查，也决定既有实例是否被 ROS 接管，取舍与完整语义见实例专题。
- 复用已有地址簿：数据源只查询云端已存在的地址簿，UUID 由调用方提供；来源、刷新策略与可引用输出见[查询并复用已有地址簿](knowledge://clouds/aliyun/products/cloudfw/addressbook-lookup.md)。

## 关键约束

- `GroupUuid` 必须指向云端已存在的地址簿，它不是 `ALIYUN::CLOUDFW::Instance` 的输出属性，不得虚构从实例取 UUID 的 `Fn::GetAtt` 引用。
- 实例经官方资源文档确认的输出属性只有 `InstanceId`；数据源的可用输出清单与含义见地址簿专题。

## 覆盖边界与字段查证

本页与专题只覆盖上述两个资源类型。地址簿创建、访问控制策略等其他 CLOUDFW 资源的类型与字段未核实，使用前查官方 ROS 资源目录或 ROS `GetResourceType` schema 确认，不臆造类型名或取值，也不据此删改模板中其他既有资源。ROS 资源类型为全局资源，任意地域查询结果相同，无需遍历地域。官方摘录标注截断的描述以对应官方资源文档为准，无法确认时如实说明。

本页知识用于模板编写与离线核对，不代表已验证云端库存、购买权限、部署或运行时健康。

官方资源文档：

- `ALIYUN::CLOUDFW::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance
- `DATASOURCE::CLOUDFW::AddressBook`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook
