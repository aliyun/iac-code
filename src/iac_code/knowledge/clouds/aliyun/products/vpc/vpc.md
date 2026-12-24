# 阿里云 VPC 网络规划指南

## 相关知识

- [EIP 费用估算](knowledge://clouds/aliyun/products/vpc/public-network-billing.md)
- [VPN 与私网访问](knowledge://clouds/aliyun/products/vpc/vpn.md)：安全组按已确认的实际访问来源放行，已有来源不明时先查证或询问，不能用目标 VPC 网段或推荐私网范围代替。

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

交换机的 IPv4 网段必须落在所属 VPC 的主网段或已关联的附加网段内，且不能与该 VPC 中其他交换机的网段重叠。先确定父网段再划分子网，候选清单与模板中的网络关系应保持一致，不能混用不同示例的网段。复用已有网络时，以查询到的 VPC 归属和实际主/附加网段为准。

约束参考：[交换机网段](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-vswitch)、[VPC 附加网段](https://help.aliyun.com/zh/vpc/frequently-asked-questions)。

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

## VPC 安全组入站规则的网卡类型

VPC 安全组入站规则优先省略 `NicType`，显式设置只能用 `intranet`，公网 ALB 也一样。

判断依据是安全组所属网络。ROS `ALIYUN::ECS::SecurityGroup` 指定 `VpcId` 时，内联 `SecurityGroupIngress` 适用上述约束。经典网络按实际网卡类型选择。公网 ALB 保持 `AddressType: Internet`，保留监听和后端转发，按所需来源及端口放行流量。详见 [ECS 入站规则的 NicType 约束](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-authorizesecuritygroup)。

## 安全组设计

### 分层安全组策略

生产环境推荐按层级划分安全组：公网层、应用层、数据层。通过 `SourceGroupId` 实现层间引用，仅允许上层流量流入下层：

- **公网层 SG**：仅允许 80/443，`SourceCidrIp: 0.0.0.0/0`
- **应用层 SG**：仅允许来自公网层 SG 的流量，`SourceGroupId: !Ref PublicSG`
- **数据层 SG**：仅允许来自应用层 SG 的流量，`SourceGroupId: !Ref AppSG`

## 弹性公网 IP 的地址与分配 ID

独立 EIP（含精品线路 BGP_PRO）用 `EipAddress` 取公网地址，`Ref` 返回分配 ID（`AllocationId`）。

对 `ALIYUN::VPC::EIP`，展示或连接公网 IP 时用 `!GetAtt MyEip.EipAddress`。绑定资源的 `AllocationId` 可用 `!Ref MyEip` 或 `!GetAtt MyEip.AllocationId`。输出键名不会改变返回值。参见 [ROS 绑定与地址输出示例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation/)。

## NAT 网关

- 公网访问：ECS 无公网 IP 时，通过 NAT 网关（`ALIYUN::VPC::NatGateway`）SNAT 访问公网
- 公网入站：通过 DNAT 规则映射端口到内网（不推荐，优先用 SLB）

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
