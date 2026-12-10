# NAT 网关选型与配置

[返回专有网络 VPC 入口](knowledge://clouds/aliyun/products/vpc/vpc.md)

## 何时采用哪种 NAT

`ALIYUN::VPC::NatGateway` 创建 NAT 网关。先按 `NetworkType` 区分公网 NAT（`internet`）与 VPC NAT（`intranet`），再按访问方向选择后续资源。[NatGateway 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)

- **私网资源主动访问公网**：采用公网 NAT，并配置 EIP 绑定与 SNAT。没有公网 IP 的 ECS 可经 SNAT 出向访问，不必逐台绑定公网 IP。
- **公网访问指定私网目标**：采用公网 NAT 的 DNAT 端口映射；需要负载均衡或更复杂入站能力时，先评估 SLB。
- **私网地址转换**：选择 VPC NAT，并按其产品能力和资源定义配置，不直接套用公网 NAT 的 EIP、SNAT、DNAT 组合。

增强型公网按量网关的常见 ROS 配置示例为 `NatType: Enhanced`、`NetworkType: internet`、`InstanceChargeType: PostPaid`、`InternetChargeType: PayByLcu`。它不是所有场景都必须照抄的组合；其他计费方式、地域支持和条件必选项应查[完整资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)。公网成本按[EIP 费用估算](knowledge://clouds/aliyun/products/vpc/public-network-billing.md)单独核算。

## 创建网关前的依赖检查

### 复用已有网络与同栈创建

- **复用已有 VPC/VSwitch**：`VpcId`、`VSwitchId` 可由调用方参数或已确认的查询结果提供。核对 VSwitch 属于目标 VPC，且二者与网关位于目标地域。已有 VPC 可按[网络规划与已有 VPC 查询](knowledge://clouds/aliyun/products/vpc/network-planning.md)确认。
- **同栈创建网络**：用资源引用传递 VPC 和 VSwitch 的 ID，让依赖关系由引用表达；不要再传入指向其他 VPC 的 VSwitch。

`VpcId`、`VSwitchId` 为必填属性，`NatGatewayName` 是可选名称，不能替代网络 ID；名称长度和字符规则以[NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)为准。可用性需求涉及 `AvailabilityMode` 时，资源定义列出 `CrossAZ`、`SingleAZ`，实际地域和部署条件仍需核对。

网关返回 `NatGatewayId`、`SNatTableId`、`ForwardTableId`，分别用于标识网关、配置 SNAT 和配置 DNAT。后续资源应读取对应输出，不能把表 ID 当作网关 ID。

## 配置公网 NAT 的资源关系

先创建网关，再按需绑定已有或同栈 EIP、创建 SNAT 或 DNAT 条目，最后检查业务网段、协议、端口、路由和安全组。只创建网关或只绑定 EIP，不会自动生成所需转发条目。

### 绑定 EIP

`ALIYUN::VPC::EIPAssociation` 的 `AllocationId` 接收已有 EIP 的分配 ID，`InstanceId` 可通过 `Fn::GetAtt` 读取网关的 `NatGatewayId`。绑定结果返回 `EipAddress` 和 `AllocationId`；转发条目需要公网 IP 时使用 `EipAddress`，不要误传分配 ID。[EIPAssociation 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation)

`NatGateway.EipBindMode` 是网关的 EIP 绑定模式，`EIPAssociation.Mode` 是绑定资源自身的属性；两者作用对象不同，适用值和组合条件须分别查对应 schema。

### 配置 SNAT 出向条目

`ALIYUN::VPC::SnatEntry` 的 `SnatTableId` 读取网关的 `SNatTableId`，`SnatIp` 使用已绑定 EIP 的公网地址，多个 IP 用半角逗号分隔为一个字符串。按交换机授权时使用 `SourceVSwitchIds`，按网段授权时使用 `SourceCIDR`，二者不能同时指定。返回 `SnatEntryIds` 用于定位条目。[SnatEntry 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry)

变更前核对更新能力：`SnatIp` 可更新，`SnatTableId` 不可更新；更换表关联不能按原地修改 IP 处理。

### 配置 DNAT 入向条目

`ALIYUN::VPC::ForwardEntry` 的 `ForwardTableId` 读取网关的 `ForwardTableId`，`ExternalIp` 使用已绑定 EIP 的公网地址，`InternalIp` 指向实际私网目标，同时配置协议及内外部端口。`ExternalPort`、`InternalPort` 为字符串，返回 `ForwardEntryId`。

`IpProtocol` 的常见示例为 `TCP`、`UDP`、`Any`，完整协议和端口段组合见[ForwardEntry 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry)。使用 `Any` 协议进行 DNAT IP 映射时，`ExternalPort` 和 `InternalPort` 也必须使用 `Any`。当 DNAT 与 SNAT 共用一个公网 IP，且 DNAT 需要配置大于 1024 的端口时，设置 `PortBreak: true`。不要把这里的常见示例当成完整枚举或端口白名单。

## 删除与排错边界

- `DeletionProtection` 用于防止误删，`DeletionForce` 用于强制清理关联配置，二者默认均为 `false`。开启 `DeletionForce` 会删除关联 SNAT、DNAT 条目并解绑 EIP；未核实业务依赖时，不要为绕过删除失败而开启。[NatGateway 删除相关属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)
- 修改或删除前确认资源是否由当前栈管理，并逐项核对属性更新能力；EIP 解绑、规则删除和网关替换是不同操作。
- 网关创建成功、EIP 绑定成功、转发条目生效是不同状态。公网连接失败时按“网络归属与类型 → EIP 绑定 → SNAT/DNAT → 路由与安全组 → 私网目标及端口”定位，不以重复创建网关代替排障。
