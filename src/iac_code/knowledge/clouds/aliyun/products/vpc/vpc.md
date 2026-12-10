# 阿里云 VPC 网络规划指南

## 相关知识

- [EIP 费用估算](knowledge://clouds/aliyun/products/vpc/public-network-billing.md)

## CIDR 规划原则

- 避免与线下网络或其他 VPC 重叠
- 预留足够地址空间（按 3-5 年规划）
- 推荐网段：`10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16`

### 推荐规划

| 环境 | VPC CIDR | 说明 |
|------|----------|------|
| 生产 | 10.0.0.0/16 | 65,534 个地址 |
| 预发布 | 10.1.0.0/16 | 独立隔离 |
| 开发/测试 | 10.2.0.0/16 | |
| 个人/小项目 | 192.168.0.0/24 | 254 个地址，够用即可 |

## VSwitch 规划

每个可用区建议创建独立 VSwitch，按用途分层：

```
VPC: 10.0.0.0/16
├── 可用区 A
│   ├── 公网层 VSwitch:  10.0.1.0/24  (SLB、NAT、跳板机)
│   ├── 应用层 VSwitch:  10.0.2.0/24  (ECS、容器)
│   └── 数据层 VSwitch:  10.0.3.0/24  (RDS、Redis、OSS VPC Endpoint)
└── 可用区 B
    ├── 公网层 VSwitch:  10.0.11.0/24
    ├── 应用层 VSwitch:  10.0.12.0/24
    └── 数据层 VSwitch:  10.0.13.0/24
```

## 安全组设计

### 分层安全组策略

生产环境推荐按层级划分安全组：公网层、应用层、数据层。通过 `SourceGroupId` 实现层间引用，仅允许上层流量流入下层：

- **公网层 SG**：仅允许 80/443，`SourceCidrIp: 0.0.0.0/0`
- **应用层 SG**：仅允许来自公网层 SG 的流量，`SourceGroupId: !Ref PublicSG`
- **数据层 SG**：仅允许来自应用层 SG 的流量，`SourceGroupId: !Ref AppSG`

## NAT 网关

NAT 网关为 VPC 内资源提供集中式地址转换：公网 NAT 网关绑定 EIP，SNAT 让无公网 IP 的实例共享 EIP 主动出网、收敛出口 IP，DNAT 把公网端口映射到私网目标；VPC NAT 网关只做私网地址转换，不提供公网能力。流量是否经过 NAT 网关由 VPC 路由表决定（[什么是 NAT 网关](https://help.aliyun.com/zh/nat-gateway/product-overview/what-is-nat-gateway)）。

- 出网选型：多台无公网 IP 的实例统一出网，用 `ALIYUN::VPC::NatGateway` 加 `ALIYUN::VPC::SnatEntry`；单实例也可自行绑定 EIP。入站对外服务优先 SLB，仅明确需要把端口映射到指定私网目标时用 `ALIYUN::VPC::ForwardEntry`；EIP 与网关的绑定由 `ALIYUN::VPC::EIPAssociation` 完成，只绑定已有 EIP，不创建 EIP。
- 形态与前提：`NetworkType` 取 `internet`（公网 NAT）或 `intranet`（VPC NAT，用于重叠网段互访等私网转换）；当前 ROS 定义中 `NatType` 仅接受 `Enhanced`。`VpcId`、`VSwitchId` 必填且创建后不可更新，增强型网关会在该交换机内占用一个空闲私网 IP；创建前用 `ListEnhanhcedNatGatewayAvailableZones` 查询支持的可用区、`DescribeVSwitches` 确认交换机有可用 IP（[NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)）。
- 计费与容灾：`InternetChargeType` 取 `PayByLcu`（按使用量）或 `PayBySpec`（按规格）；`InstanceChargeType` 默认 `PostPaid`，包年包月常见写法为 `PrePaid`，完整取值与别名以官方定义为准；`AvailabilityMode` 按容灾要求取 `CrossAZ` 或 `SingleAZ`。
- 复用已有 VPC：先用 `DATASOURCE::VPC::Vpc`（必填 `VpcId`）只读查询 `CidrBlock`、`VSwitchIds`、`SecondaryCidrBlocks` 等属性，核对网关交换机归属与网段关系；`RefreshOptions`（`Always` / `Never`）控制栈更新时是否重新查询（[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)）。

四类资源的属性与引用关系见下一节资源组合表；配置顺序、SNAT 源粒度、变更边界与易错点见 [NAT 公网出入站配置决策](knowledge://clouds/aliyun/products/vpc/vpc-nat-public-access.md)。

## 增强型公网 NAT 网关的 ROS 资源组合

复用已有 VPC、交换机和弹性公网 IP 时，按网关、EIP 绑定、SNAT 或 DNAT 的关系配置资源。目标输入可由参数提供。以下名称均为资源 `Properties` 下的字段或 `Fn::GetAtt` 返回属性。

| 资源 | 关键属性和引用 |
| --- | --- |
| `ALIYUN::VPC::NatGateway` | `VpcId` 和 `VSwitchId` 必填。增强型公网按量网关可设置 `NatType: Enhanced`、`NetworkType: internet`、`InstanceChargeType: PostPaid`、`InternetChargeType: PayByLcu`。返回 `NatGatewayId`、`SNatTableId` 和 `ForwardTableId`。 |
| `ALIYUN::VPC::EIPAssociation` | `AllocationId` 填已有 EIP 的 ID，`InstanceId` 可通过 `Fn::GetAtt` 取待绑定网关的 `NatGatewayId`。返回 `EipAddress` 和 `AllocationId`。 |
| `ALIYUN::VPC::SnatEntry` | `SnatTableId` 读取网关返回的 `SNatTableId`，`SnatIp` 读取绑定结果的 `EipAddress`。多个 EIP 用半角逗号分隔为一个字符串。`SourceVSwitchIds` 与 `SourceCIDR` 二选一。返回 `SnatEntryIds`。 |
| `ALIYUN::VPC::ForwardEntry` | `ForwardTableId` 读取网关对应返回值，`ExternalIp` 读取绑定结果的 `EipAddress`，`InternalIp` 指向实际私网目标。`IpProtocol` 支持 `TCP`、`UDP`、`Any`；外部和内部端口都是字符串，使用 `Any` 协议时两个端口都使用 `Any`。DNAT 与 SNAT 共用一个公网 IP，且 DNAT 需要使用大于 1024 的端口时，设置 `PortBreak: true`。返回 `ForwardEntryId`。 |

`NatGateway.EipBindMode` 配置网关的 EIP 绑定模式，支持 `MULTI_BINDED` 和 `NAT`。`EIPAssociation.Mode` 是绑定资源自己的配置属性，按绑定目标和场景核对适用值。变更现有栈前，应查证目标 ROS 属性的更新能力，例如 `SnatIp` 可更新，`SnatTableId` 不可更新。

[NatGateway](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway) · [EIPAssociation](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation) · [SnatEntry](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry) · [ForwardEntry](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry)

## 网络访问控制建议

- **最小权限原则**：安全组只开放必要端口和来源
- **禁止 0.0.0.0/0 用于管理端口**：SSH(22)、RDP(3389) 严格限制来源
- **数据层不出公网**：RDS、Redis 等仅内网访问
- **VPC 对等连接**：跨 VPC 访问使用 VPC Peering，不通过公网

## 配额受限与复用已有网络

- 新建 VPC 因配额、容量或账号限制失败时，当前包含新建 VPC 的方案不可直接创建。先让用户选择改用已有 VPC、处理限制后重试或取消/调整地域；不要只显示告警后继续把方案描述为已就绪。
- 用户选择复用后，将 VPC 生命周期从 `create` 改为 `use_existing`，移除新建 VPC 资源，并通过参数约束或 `DescribeVpcs`、`DescribeVSwitches` 等只读查询匹配地域、可用区和网段关系。
- 只有一个明确兼容的网络候选时可以采用；多个候选时用 VPC/VSwitch 名称、CIDR、地域和可用区作为选项让用户选择，不要求用户手工查找或输入 `vpc-...`、`vsw-...`。
