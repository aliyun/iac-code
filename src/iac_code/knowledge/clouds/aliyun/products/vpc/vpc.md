# 专有网络 VPC

专有网络 VPC（Virtual Private Cloud）是用户基于阿里云创建的自定义私有网络，不同 VPC 之间二层逻辑隔离。用户可在其中规划 IP 地址范围、交换机和路由表，并部署 ECS、SLB、RDS 等云资源。先确定网络边界与互联对象，再选择新建或复用网络，最后按访问方向配置公网或私网连接能力。[什么是专有网络 VPC](https://help.aliyun.com/zh/vpc/what-is-vpc)

## 核心选型

- **需要独立网络边界和生命周期**：新建 VPC 与 VSwitch，先规划 CIDR、地域、可用区和路由。已有网络满足这些条件时优先复用，避免同时创建和复用同一目标网络。详见[网络规划与已有 VPC 查询](knowledge://clouds/aliyun/products/vpc/network-planning.md)。
- **需要地址转换**：用 NAT 网关区分公网 NAT 与 VPC NAT。私网资源主动访问公网通常需要 EIP 绑定和 SNAT，公网入站端口映射使用 DNAT；VPC NAT 不直接套用这套公网资源组合。详见[NAT 网关选型与配置](knowledge://clouds/aliyun/products/vpc/nat-gateway.md)。
- **需要跨 VPC 或连接线下网络**：先检查网段冲突并选择私网互联与路由方案，不以开放公网代替网络规划。安全组仍按最小权限开放，具体边界见[网络规划专题](knowledge://clouds/aliyun/products/vpc/network-planning.md)。
- **方案涉及 EIP**：部署前分别核算公网网络费、IP 保有费及实际结算规则，ECS/ECI 的免收条件不能推广到 NAT 网关。详见[EIP 费用估算](knowledge://clouds/aliyun/products/vpc/public-network-billing.md)。

## ROS 资源入口

### 创建 NAT 网关

`ALIYUN::VPC::NatGateway` 用于创建 NAT 网关，`VpcId`、`VSwitchId` 是必填网络依赖。复用已有网络时传入已确认的 ID；同栈新建时用资源引用表达依赖。创建后可读取 `NatGatewayId` 标识网关；网关创建成功不代表转发规则、路由或安全组已经放通。其他输出用途、操作顺序和删除边界见[NAT 专题](knowledge://clouds/aliyun/products/vpc/nat-gateway.md)及[NatGateway 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)。

### 读取已有 VPC

`DATASOURCE::VPC::Vpc` 按必填的 `VpcId` 读取一个已有 VPC，可用于核对 CIDR、VSwitch 列表等信息；它不创建或修改 VPC，也不是按名称或网段搜索候选的列表接口。候选查询、输出核对、条件依赖及 `RefreshOptions` 的选择见[网络规划专题](knowledge://clouds/aliyun/products/vpc/network-planning.md)及[DATASOURCE::VPC::Vpc 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)。

## 关键约束与操作判断

1. **先验证归属关系**：VPC、VSwitch 和 NAT 网关应位于目标地域，VSwitch 必须属于目标 VPC；可用区、CIDR 和路由也要满足工作负载要求。
2. **候选不唯一时先确认**：用名称、CIDR、地域和可用区区分已有网络，不凭名称猜测。读取结果不能代替兼容性检查。
3. **按访问方向补齐依赖**：只创建 NAT 网关或只绑定 EIP，不会自动建立所需的 SNAT/DNAT 条目；不需要公网访问时不要额外创建公网资源。
4. **失败后再改变前提重试**：新建因配额、容量或账号限制失败时，当前方案不能继续视为可创建；应改用兼容的已有网络、解除限制或调整地域。查询失败也不等于资源不存在。
5. **变更前检查影响**：确认资源是否由当前栈管理，并核对属性的更新能力及关联规则、EIP 解绑等删除影响，不混淆原地更新、资源替换和解除关联。

产品能力与完整资源约束以[专有网络 VPC 产品文档](https://help.aliyun.com/zh/vpc/)及对应 ROS 资源定义为准。
