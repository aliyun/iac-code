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

NAT 网关为 VPC 内无公网 IP 的资源提供地址转换：SNAT 供私网资源主动访问公网，DNAT 把公网端口映射到私网实例。公网 NAT（`NetworkType: internet`）须先绑定 EIP 才能生效；私网 NAT（`NetworkType: intranet`）面向 VPC 之间或 VPC 与线下网络之间的私网地址转换（如网段重叠互访），不绑定 EIP，也不能提供公网访问。两类网关的字段约束不可混用，取值见 [NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)。

选型：出站优先用 NAT 网关 SNAT 集中出公网，避免逐台给 ECS 绑定 EIP；入站优先用 SLB，仅在需要把固定公网端口映射到指定私网实例时用 DNAT。

公网 NAT 场景的 ROS 资源分工如下；属性组合、端口/协议取值与更新能力见下文「增强型公网 NAT 网关的 ROS 资源组合」，依赖顺序、复用与新建的选择、条件必填与易错边界见[配置公网 NAT 出入站](knowledge://clouds/aliyun/products/vpc/vpc-nat-public-access.md)。

- `ALIYUN::VPC::NatGateway`：创建网关。`VpcId`、`VSwitchId` 必填，且交换机必须属于该 VPC；增强型取 `NatType: Enhanced`（当前 schema 仅收录此取值），部署在指定交换机中。返回 `NatGatewayId`、`SNatTableId`、`ForwardTableId` 供后续资源引用。
- `ALIYUN::VPC::EIP`：分配可独立持有的公网地址，仅新建地址时声明本资源。返回属性 `AllocationId`（分配 ID）与 `EipAddress`（公网地址）用途不同，不能互相替代；复用存量 EIP 时不创建本资源，只创建绑定（[EIP schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip)）。
- `ALIYUN::VPC::EIPAssociation`：把 EIP 绑定到网关，是 SNAT/DNAT 条目生效的前提。`AllocationId` 指向 EIP 分配 ID，`InstanceId` 指向网关；绑定 NAT 网关时 `InstanceType: Nat` 条件必填，须显式写入，不能省略后依赖默认值（[EIPAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation)）。
- `ALIYUN::VPC::SnatEntry`：出站规则，依赖网关的 SNAT 表与已绑定的公网地址，按交换机或网段放通出网（[SnatEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry)）。
- `ALIYUN::VPC::ForwardEntry`：入站端口映射，依赖网关的 DNAT 表与已绑定地址，把公网端口映射到 VPC 内私网后端（[ForwardEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry)）。

复用已有网络时可用 `DATASOURCE::VPC::Vpc` 按 `VpcId` 查询存量 VPC 的网段、交换机等属性做兼容核对，`VpcId` 必填（[schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)）。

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
