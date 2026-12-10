# NAT 公网出入站配置决策

本页整理 `ALIYUN::VPC::NatGateway`、`ALIYUN::VPC::EIPAssociation`、`ALIYUN::VPC::SnatEntry`、`ALIYUN::VPC::ForwardEntry` 组合实现公网出网与入站时的操作判断。产品入口、核心选型与资源属性引用表见 [阿里云 VPC 网络规划指南](knowledge://clouds/aliyun/products/vpc/vpc.md)。

## 何时采用

- 集中出网：多台私网资源需要主动访问公网、又不想逐台绑定 EIP 时，用增强型公网 NAT 网关加 SNAT，共享少量 EIP 并统一出口。
- 端口映射入站：指定私网目标需要按固定 EIP 端口对外服务时用 DNAT；对外服务入口仍优先 SLB。
- 同时出网和入站：复用同一网关和同一 EIP 绑定，分别创建 SNAT 与 DNAT 条目，不为此新增网关或绑定。
- 只创建网关时不自动补配未请求的绑定、条目或输出；需要出网或入站再加对应资源。

## 复用已有资源与同栈创建

- 复用已有 VPC、交换机和 EIP 时，这些 ID 由参数传入；本组合只创建网关、绑定和条目，不创建 VPC、交换机或 EIP 本身。先用 `DATASOURCE::VPC::Vpc`（必填 `VpcId`）读取 `CidrBlock`、`VSwitchIds`、`VpcName` 等属性，确认网关交换机属于该 VPC 并核对网段规划（[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)）。
- 与业务资源同栈创建时，网关 `VpcId`、`VSwitchId` 直接引用同栈资源或参数，不硬编码 ID，后续依赖链不变。
- `ALIYUN::VPC::EIPAssociation` 的 `InstanceId` 除 NAT 网关外还支持 VPC 类型 ECS、SLB、HaVip 和弹性网卡；换绑目标前按类型核对适用性（[EIPAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation)）。

## 资源依赖与组合顺序

- 依赖链：网关 → EIP 绑定 → SNAT / DNAT 条目。条目的表 ID 来自网关返回属性，公网 IP 来自绑定结果的 `EipAddress`；用 `Ref` / `Fn::GetAtt` 引用表达隐式依赖即可，仅在引用无法表达且确有顺序要求时才用 `DependsOn`。
- `AllocationId` 是 EIP 实例 ID，不是公网 IP 地址，不要填进 `SnatIp` 或 `ExternalIp`。
- 返回属性名大小写与单复数敏感：SNAT 表是 `SNatTableId`，SNAT 条目返回复数 `SnatEntryIds`；引用报错先按官方返回值核对拼写。

## SNAT 源粒度与公网 IP

- 网关 `VSwitchId` 只决定网关自身在哪个交换机内占用私网 IP，不是 SNAT 生效范围；出网源范围由 `SnatEntry` 的源属性决定。
- 整交换机出网用 `SourceVSwitchIds`（List，完整数组写在父属性上），自定义网段（更细粒度或跨交换机）用 `SourceCIDR`，二者互斥、按源粒度二选一。官方标记两个源属性均不允许更新，调整源范围需重建条目。
- `SnatIp` 是字符串标量：多个 EIP 用半角逗号分隔、不含空格，不是数组；它允许更新，增减 EIP 可原地修改。`SnatEntryName` 也可更新。
- `EipAffinity`（EIP 亲和性）开启后，SNAT 绑定多个 EIP 时同一客户端固定使用同一个 EIP 出网，关闭则随机选取；该属性不允许更新（[SnatEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-snatentry)）。

## EIP 绑定模式

- 网关 `EipBindMode` 默认 `MULTI_BINDED`（多 EIP 绑定 ENI 模式），完整取值见官方定义；绑定资源 `EIPAssociation.Mode` 默认 `NAT`，另支持 `MULTI_BINDED`（多 EIP 网卡可见模式）与 `BINDED`（EIP 网卡可见模式）。两个属性分属不同资源、默认值不同，需要 EIP 在弹性网卡上直接可见等场景时按绑定目标核对适用取值，不要混用（[EIPAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eipassociation) · [NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)）。

## DNAT 边界

- `InternalIp` 必须是 VPC 内真实存在的私网 IP，配置前核对归属。端口与协议配对、`Any` 全映射和 `PortBreak` 的适用条件见主入口资源组合表，完整定义见 [ForwardEntry schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-forwardentry)。
- `ForwardEntry` 全部属性官方均标记不允许更新；调整 DNAT 规则通过删除重建条目完成，不要尝试原地更新。

## 变更与删除

- 网关 `VpcId`、`VSwitchId` 不允许更新，迁移 VPC 或交换机需重建网关；网关官方标记可更新的属性只有 `DeletionProtection` 与 `Tags`（[NatGateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-natgateway)）。
- `EIPAssociation` 的 `AllocationId`、`InstanceId`、`PrivateIpAddress`、`Mode` 均允许更新，可换绑 EIP 或绑定目标。
- `DeletionProtection` 默认关闭，生产网关建议开启防误删；`DeletionForce` 默认 `false`，删栈时需连带删除其 SNAT / DNAT 条目并解绑 EIP 的场景才显式设为 `true`。

## 部署前置条件与查询入口

EIP 归属与状态、配额、交换机可用区对增强型 NAT 网关的支持、VPC 路由、私网目标 IP 归属和真实出入向连通性都是部署前置条件；模板结构正确不代表这些已验证。字段约束不确定时，先查本页与主入口资源组合表，再按完整 ROS 类型名加字段名查官方资源文档，不要从 API / SDK 参数名推断 `Properties` 字段；官方无法确认时明确说明未确认，不推断取值。
