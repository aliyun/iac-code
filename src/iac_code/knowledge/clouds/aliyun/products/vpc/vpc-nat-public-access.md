# 配置公网 NAT 出入站

返回[VPC 网络规划指南](knowledge://clouds/aliyun/products/vpc/vpc.md)。本页承接主入口「NAT 网关」的选型结论，说明资源依赖顺序、复用与新建的选择、条件必填与排查边界；网关与条目的属性组合、端口/协议取值及更新能力见主入口「增强型公网 NAT 网关的 ROS 资源组合」。

## 何时采用

- 私网 ECS 等资源需要主动访问公网：公网 NAT 网关 + SNAT，集中管理出口地址，避免逐台绑定 EIP。
- 需要把固定公网端口映射到指定私网实例：DNAT；一般公网入站优先用 SLB。
- VPC 之间或 VPC 与线下网段重叠互访：私网 NAT（`NetworkType: intranet`），不适用本页 EIP 绑定与公网地址规则；相关字段按官方 [NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway) 核对，不与公网 NAT 约束混用。

## 依赖顺序与创建顺序

依赖链：VPC/交换机（已有或新建）→ NAT 网关 → EIP（新建或复用存量分配）→ EIP 绑定 → SNAT/DNAT 条目。

1. 网关：`VpcId`、`VSwitchId` 引用同一 VPC 的参数或新建资源；增强型公网场景显式 `NatType: Enhanced`、`NetworkType: internet`。
2. EIP：新建公网地址分配，或以参数引用存量 EIP 的分配 ID。
3. 绑定：`ALIYUN::VPC::EIPAssociation` 的 `AllocationId` 指向既有或新建 EIP，`InstanceId` 指向 NAT 网关（`Ref` 网关资源或其 `NatGatewayId` 属性），`InstanceType: Nat` 显式写入。
4. 条目须在绑定完成后创建：对绑定资源显式 `DependsOn`（字符串或列表）。只有引用绑定资源自身的返回值（如取关联返回的 `EipAddress`）才建立对绑定的隐式依赖；仅引用网关返回属性（如表 ID）只建立对网关的依赖，不能替代对绑定的依赖。条目公网地址取自独立 EIP 资源时，仍须显式依赖绑定资源。SNAT 与 DNAT 相互独立，可并行创建。
5. 需要网关 ID、公网地址、条目 ID 列表等输出时，用 `Fn::GetAtt` 取对应资源的返回属性。

最短局部片段（占位符，说明属性大小写与引用形式）：

```json
{
  "Type": "ALIYUN::VPC::ForwardEntry",
  "DependsOn": "<EIP关联逻辑ID>",
  "Properties": {
    "ForwardTableId": { "Fn::GetAtt": ["<网关逻辑ID>", "ForwardTableId"] },
    "ExternalIp": { "Fn::GetAtt": ["<EIP关联逻辑ID>", "EipAddress"] },
    "ExternalPort": "<公网端口字符串>",
    "InternalIp": "<后端私网地址>",
    "InternalPort": "<私网端口字符串>",
    "IpProtocol": "<协议>"
  }
}
```

## 复用已有资源与同栈创建

- 存量 VPC、交换机、EIP：用无默认值的 `String` 参数承接，不在模板中重复声明资源；参数上设置官方控制台选择器 `AssociationProperty`，取值分别为 `ALIYUN::ECS::VPC::VPCId`、`ALIYUN::VPC::VSwitch::VSwitchId`、`ALIYUN::VPC::EIP::AllocationId`；交换机选择器可用参数级 `AssociationPropertyMetadata` 按所属 VPC 参数过滤（[参数选择器文档](https://help.aliyun.com/zh/ros/vpc-resources)）。
- 仅新建时才声明对应资源：复用已有 EIP 时只创建 `ALIYUN::VPC::EIPAssociation`，不新建 EIP；复用已有网关时只补充缺失的绑定与条目，SNAT/DNAT 表 ID 通过参数传入，不能对未声明资源使用 `Fn::GetAtt`。
- 需要读取存量 VPC 的网段、交换机列表等属性时，用 `DATASOURCE::VPC::Vpc` 查询：`VpcId` 必填，返回 `CidrBlock`、`VSwitchIds`、`VpcName`、`SecondaryCidrBlocks` 等属性，可据此核对网段与交换机归属；`RefreshOptions`（`Always`/`Never`）控制栈更新时是否刷新查询结果（[DATASOURCE::VPC::Vpc schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)）。
- EIP 可选能力：`Bandwidth`（整数，Mbps）、`InternetChargeType`（常见示例 `PayByTraffic` 按流量 / `PayByBandwidth` 按带宽），仅在用户要求或条件必填时填写，完整取值以 [EIP schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip) 为准。

## 条件必填与易错边界

- 大小写易错点：网关返回属性 `SNatTableId` 与 SnatEntry 配置项 `SnatTableId` 拼写不同，`Fn::GetAtt` 取网关输出与填写条目属性时不可混写。
- `SnatIp` 填实际公网 IP 字符串：用 `Fn::GetAtt` 取 EIP 或 EIPAssociation 的 `EipAddress`；不得填分配 ID，也不得用对 EIP 资源的 `Ref` 代替地址。多个 EIP 用半角逗号分隔为一个字符串。
- SNAT 源二选一：`SourceCIDR`（源网段字符串）按指定网段生效；`SourceVSwitchIds`（交换机 ID 列表）按交换机整体生效，列表项写交换机 ID 的 `Ref`；二者不可同时设置（[SnatEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry)）。
- DNAT：`InternalIp` 须是 VPC 内可达的私网 IP，不能填公网地址或分配 ID；`ExternalIp` 必须是已绑定到该网关的地址，网关绑定多个 EIP 时各规则的公网地址须与实际绑定一致，不同 EIP 或网关的规则不得串用。外部/内部端口都是字符串；公网端口段用斜杠分隔起止端口且两端端口数量一致。`IpProtocol` 常见取值 `TCP`、`UDP`、`Any`，使用 `Any` 时外部与内部端口都填 `Any`；大小写与完整取值以官方 [ForwardEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry) 为准。
- `PortBreak`：同一公网地址同时承载 SNAT 与 DNAT 且 DNAT 端口大于 1024 时，须显式设置 `true`。按该地址的实际 SNAT/DNAT 使用判断，不限于本模板声明的条目：复用存量 EIP 或网关时，模板外已有 SNAT 条目同样构成「同时承载 SNAT」；存量使用无法离线确认时，按条件必填处理并说明该假设。
- 计费与可用性选型：`InternetChargeType` 常见取值 `PayByLcu`、`PayBySpec`（按规格计费），含义与完整定义见官方 schema；`InstanceChargeType` 默认 `PostPaid`（按量付费）；`AvailabilityMode` 支持 `CrossAZ`、`SingleAZ`，影响跨可用区容灾部署（[NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)）。
- 网关 `EipBindMode` 默认 `MULTI_BINDED`（多 EIP 绑定到 ENI 模式）；`NAT` 模式的语义与适用场景以官方 NatGateway schema 为准。
- 删除行为：`DeletionProtection` 默认关闭；`DeletionForce` 默认 `false`，设为 `true` 时删除网关会连带删除 SNAT/DNAT 条目并解绑 EIP。复用存量网关或模板外仍有条目、绑定时，删除前先评估这两个开关（[NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)）。
- 本页未覆盖的必需字段、枚举或版本差异，写入前先查询对应官方资源 schema 确认。

## 路由与部署前提

- 需要流量经 NAT 出入时，核对 VPC 路由表中指向 NAT 网关的路由条目（公网出口通常为默认路由 `0.0.0.0/0`），并核对路由表与交换机的关联及与已有路由的冲突。
- 路由是否自动配置及路由资源的具体字段离线知识未覆盖，写入前查询对应 `ALIYUN::VPC` 路由资源的官方 schema（[ROS VPC 资源目录](https://help.aliyun.com/zh/ros/vpc-resources)），不凭字段名或 API/SDK 参数推断 ROS 层级。
- 模板结构正确不代表库存、权限或运行时可用；实际部署前还需核对可用区库存、交换机地址余量、已有路由冲突、安全组和连通性。
