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

- 公网访问：ECS 无公网 IP 时，通过 NAT 网关（`ALIYUN::VPC::NatGateway`）SNAT 访问公网
- 公网入站：通过 DNAT 规则映射端口到内网（不推荐，优先用 SLB）
- 公网 NAT（`NetworkType: internet`）提供公网 SNAT/DNAT，需要绑定 EIP；私网 NAT 面向 VPC 之间或 VPC 与线下网络之间的私网地址转换（如地址重叠互访），不走下文 EIP 绑定与公网地址规则，不能提供公网访问；其 `NetworkType` 取值与相关字段须按官方 NatGateway schema 确认，不得与公网 NAT 的约束混用。

### 关键属性与返回属性

- `ALIYUN::VPC::NatGateway`：增强型公网 NAT 使用本类型；需求未写明资源命名空间时按本页选型，不要自行改用其他命名空间的同名类型。增强型公网网关 `Properties.NatType` 取 `Enhanced`、`Properties.NetworkType` 取 `internet`；`Properties.VpcId` 与 `Properties.VSwitchId` 必须属于同一 VPC，增强型网关部署在指定交换机中，复用已有交换机时先确认其归属 VPC；`Properties.NatGatewayName` 为可选名称。`Fn::GetAtt` 返回属性包括 `NatGatewayId`、`SNatTableId`、`ForwardTableId`。
- `ALIYUN::VPC::EIP`：分配 ID（`AllocationId`）与公网地址（`EipAddress`）是不同属性，不能互相替代，两者均为返回属性。常用可选 `Properties.Bandwidth`（整数，Mbps）、`Properties.InternetChargeType`（`PayByTraffic` 按流量 / `PayByBandwidth` 按带宽），仅在用户要求或条件必填时填写，取值以官方 schema 为准。
- `ALIYUN::VPC::EIPAssociation`：`Properties.AllocationId` 指向已有或新建 EIP 的分配 ID，`Properties.InstanceId` 指向 NAT 网关，绑定 NAT 网关时 `Properties.InstanceType` 须显式填写 `Nat`（条件必填，不能省略后依赖默认取值）；返回属性为 `EipAddress` 与 `AllocationId`。
- `ALIYUN::VPC::SnatEntry`：`Properties.SnatTableId` 取网关返回的 `SNatTableId`；源在 `Properties.SourceCIDR` 与 `Properties.SourceVSwitchIds` 中二选一，`Properties.SnatIp` 填实际公网 IP（填写规则见条件约束）；输出锚点为 `SnatEntryIds`（条目 ID 列表）。
- `ALIYUN::VPC::ForwardEntry`：`Properties.ForwardTableId` 取网关返回的 `ForwardTableId`；`Properties.ExternalIp` 为入口公网地址，`Properties.InternalIp` 为回源的后端私网地址；`Properties.ExternalPort`、`Properties.InternalPort` 用字符串；`Properties.IpProtocol` 取 `tcp`/`udp`/`any`（以官方 ForwardEntry schema 为准）；`Properties.PortBreak` 为条件必填布尔（触发条件见条件约束）；输出锚点为 `ForwardEntryId`。
- 大小写易错点：网关返回属性 `SNatTableId` 与 SnatEntry 配置项 `Properties.SnatTableId` 拼写不同，`Fn::GetAtt` 取网关输出与填写条目属性时不可混写。

### 存量与新建资源

- 存量 VPC、交换机、EIP：使用无默认值的 `String` 参数承接，不在模板中重复声明资源；参数上设置官方控制台选择器 `AssociationProperty`，取值分别为 `ALIYUN::ECS::VPC::VPCId`、`ALIYUN::VPC::VSwitch::VSwitchId`、`ALIYUN::VPC::EIP::AllocationId`；交换机选择器可用参数级配置对象 `AssociationPropertyMetadata` 按所属 VPC 参数过滤（用法见官方参数选择器文档）。
- 仅新建时才声明对应资源；复用已有 EIP 时只创建 `ALIYUN::VPC::EIPAssociation`，不新建 EIP；复用已有网关时只补充缺失的绑定与条目，SNAT/DNAT 表 ID 通过参数传入，不能对未声明资源使用 `Fn::GetAtt`。

### 顺序与依赖

依赖链：VPC/交换机（已有或新建）→ NAT 网关 → EIP（新建或复用存量分配）→ EIP 绑定 → SNAT/DNAT 条目。

1. 网关：`VpcId`、`VSwitchId` 引用同一 VPC 的参数或新建资源；增强型公网场景显式 `NatType=Enhanced`、`NetworkType=internet`。
2. EIP：新建公网地址分配，或以参数引用存量 EIP。
3. 绑定：`ALIYUN::VPC::EIPAssociation` 的 `AllocationId` 指向既有或新建 EIP，`InstanceId` 指向 NAT 网关（`Ref` 网关资源或其 `NatGatewayId` 属性）。
4. 条目须在绑定完成后创建：对绑定资源显式 `DependsOn`（字符串或列表）；只有引用绑定资源自身的返回值（如取关联返回的 `EipAddress`）才建立对绑定的隐式依赖，仅引用网关返回属性（如表 ID）只建立对网关的依赖，不能替代对绑定的依赖。SNAT 与 DNAT 相互独立，可并行创建。表 ID 取自网关返回属性，条目公网地址取自独立 EIP 或对应关联返回的 `EipAddress`；地址取自独立 EIP 时仍须显式依赖绑定资源。
5. 输出取值按用户要求选择；需要网关 ID、公网地址、条目 ID 列表等属性值时，用 `Fn::GetAtt` 取对应资源的返回属性。

最短局部示例（占位符，说明属性大小写与引用形式）：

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

### 条件约束与填写边界

- SNAT 源二选一：`SourceCIDR`（源网段字符串）按指定网段生效，`SourceVSwitchIds`（源交换机 ID 列表，复数列表属性）按交换机整体生效，二者不可同时设置；按交换机粒度放通时只填 `SourceVSwitchIds`，列表项写交换机 ID 的 `Ref`。
- `SnatIp` 填实际公网 IP 字符串：用 `Fn::GetAtt` 取 EIP 或 EIPAssociation 的 `EipAddress`；不得填分配 ID，也不得用对 EIP 资源的 `Ref` 代替地址。
- DNAT 的 `InternalIp` 须是 VPC 内可达的私网 IP，不能填公网地址或分配 ID；公网端口段用斜杠分隔起止端口且两端端口数量一致；`ExternalIp` 必须是已绑定到该网关的地址，网关绑定多个 EIP 时各规则的公网地址必须与实际绑定一致，不同 EIP 或网关的规则不得串用绑定地址。
- `PortBreak`：同一公网地址同时承载 SNAT 与 DNAT 且 DNAT 端口大于 1024 时，须显式设置 `true`。按该地址的实际 SNAT/DNAT 使用判断，不限于本模板声明的条目：复用存量 EIP 或网关时，模板外已有 SNAT 条目同样构成「同时承载 SNAT」；存量使用无法离线确认时，按条件必填处理并在交付中说明。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如计费、带宽、名称）可介绍并说明启用条件，取值以官方 schema 为准。
- 本文未覆盖的必需字段或版本差异，写入前先查询对应官方资源 schema；无法离线确认时在交付中说明。

### 路由表与交换机关联（场景需要时）

- 需要流量经 NAT 出入时，核对 VPC 路由表中指向 NAT 网关的路由条目（公网出口通常为默认路由 `0.0.0.0/0`），并核对路由表与交换机的关联及与已有路由的冲突。
- 路由是否自动配置及路由资源的具体字段离线知识未覆盖，写入前查询对应 `ALIYUN::VPC` 路由资源的官方 schema，不凭字段名或 API/SDK 参数推断 ROS 层级。

### 命名与引用通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源；两个运算符的合法目标不同，不得合并为同一组。

### 校验边界与查询建议

- 本文知识与离线校验仅覆盖模板生成及资源结构、条件约束、引用关系的离线校验，不构成对库存、权限、部署或运行时健康的验证；实际部署前还需核对可用性、交换机地址余量、已有路由与冲突、安全组和连通性。
- 任务明确要求不调用云 API（仅交付模板）时，不调用 `ValidateTemplate` 等云端校验，用本地 JSON 解析校验语法与结构；部署与可用性校验交由可信宿主另行执行。
- 离线环境不保证在线文档搜索可用；需要补充或核对知识时优先使用本页内容与下列官方来源，不反复重试网络搜索。
- 本节未覆盖的属性、枚举、取值范围或版本差异以目标官方 schema 为准，无法离线确认时明确说明需查询。

### 官方来源

- NAT 网关：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway
- EIP：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip
- EIP 绑定：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation
- SNAT 条目：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry
- DNAT 条目：https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry
- 参数选择器（AssociationProperty）：https://help.aliyun.com/zh/ros/vpc-resources

## 网络访问控制建议

- **最小权限原则**：安全组只开放必要端口和来源
- **禁止 0.0.0.0/0 用于管理端口**：SSH(22)、RDP(3389) 严格限制来源
- **数据层不出公网**：RDS、Redis 等仅内网访问
- **VPC 对等连接**：跨 VPC 访问使用 VPC Peering，不通过公网

## 配额受限与复用已有网络

- 新建 VPC 因配额、容量或账号限制失败时，当前包含新建 VPC 的方案不可直接创建。先让用户选择改用已有 VPC、处理限制后重试或取消/调整地域；不要只显示告警后继续把方案描述为已就绪。
- 用户选择复用后，将 VPC 生命周期从 `create` 改为 `use_existing`，移除新建 VPC 资源，并通过参数约束或 `DescribeVpcs`、`DescribeVSwitches` 等只读查询匹配地域、可用区和网段关系。
- 只有一个明确兼容的网络候选时可以采用；多个候选时用 VPC/VSwitch 名称、CIDR、地域和可用区作为选项让用户选择，不要求用户手工查找或输入 `vpc-...`、`vsw-...`。
