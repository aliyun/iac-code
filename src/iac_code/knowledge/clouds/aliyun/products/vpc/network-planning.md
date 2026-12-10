# 网络规划与已有 VPC 查询

[返回专有网络 VPC 入口](knowledge://clouds/aliyun/products/vpc/vpc.md)

## 何时新建或复用

- **新建 VPC**：需要独立的网络边界、地址规划和资源生命周期，且目标地域的配额与容量允许创建。先规划 CIDR、可用区、VSwitch 和路由，再部署云资源。
- **复用已有 VPC**：业务需要接入既有网络，或新建受到配额、容量、账号限制且已确认改用已有网络。复用前确认地域、CIDR、可用区和路由兼容性，并从方案中移除多余的新建 VPC 资源，不能一边声明复用一边再建一套目标网络。
- **需要跨网互联**：连接其他 VPC 或线下网络时，先解决网段冲突并选择明确的私网连接和路由方案，不通过开放公网绕过地址规划。VPC 基础概念见[什么是专有网络 VPC](https://help.aliyun.com/zh/vpc/what-is-vpc)。

## 地址、可用区与安全边界

### CIDR 与 VSwitch

- 列出需要互联的线下网络、其他 VPC 和云上服务地址段，避免重叠；为新增子网、扩容和多可用区部署预留空间，不固定套用某个环境网段表。
- `10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16` 是常见私网地址规划示例，不是 ROS 的完整允许值或校验白名单。实际 VPC、VSwitch CIDR 和掩码限制以[VPC 和交换机](https://help.aliyun.com/zh/vpc/vpc-and-vswitch)为准。
- 每个目标可用区规划独立 VSwitch，再按公网接入、应用、数据等用途划分子网。选择可用区时还要核对目标云资源的支持状态和库存；子网容量应覆盖增长量，而非只按当前实例数分配。[VPC 和交换机](https://help.aliyun.com/zh/vpc/vpc-and-vswitch)
- NAT、负载均衡、应用和数据库的接入位置由访问方向、可用区与路由共同决定；同一 VPC 不等于已经满足所有跨可用区或跨子网访问要求。

### 安全组与互联

生产环境可按公网接入层、应用层、数据层划分安全组。层间访问可用 `SourceGroupId` 引用来源安全组；确需按网段开放时使用 `SourceCidrIp` 并缩小来源范围。不要向 `0.0.0.0/0` 开放 SSH（22）、RDP（3389）等管理端口，数据层优先保持私网访问。

跨 VPC 私网互通可评估 VPC 对等连接等私网连接能力，并配置相应路由；两个 VPC 都能访问公网，不代表它们可以私网互通，也不应因此给数据层实例开放公网。

## 查询并读取已有 VPC

### 尚未确定 VPC ID

先用只读 API 确定候选，再声明数据源：

1. 用 `DescribeVpcs` 在目标地域查询 VPC，结合名称、VPC ID 和 CIDR 筛选。结果可能分页，不能只检查第一页就断言没有匹配。[DescribeVpcs](https://help.aliyun.com/zh/vpc/developer-reference/api-vpc-2016-04-28-describevpcs)
2. 选定 VPC 后，用 `DescribeVSwitches` 按 `VpcId` 等条件查询交换机，核对所属 VPC、可用区和 CIDR，不混选其他网络的 VSwitch。[DescribeVSwitches](https://help.aliyun.com/zh/vpc/developer-reference/api-vpc-2016-04-28-describevswitches)
3. 只有一个明确兼容的候选时才可直接采用；存在多个候选时，展示名称、CIDR、地域和可用区等区分信息并确认选择，不凭名称猜测，也不要求使用者脱离查询结果手工寻找 ID。数据源与下游资源统一使用同一选择结果。

### 已确定 VPC ID

可信 ID 已确定且无需读取详情时，可直接把 ID 传给依赖资源；同栈刚创建的 VPC 直接通过资源引用传递结果，无需再查询一次。需要网段、交换机等详情，或希望下游统一引用同一查询结果时，再声明 `DATASOURCE::VPC::Vpc`。

该数据源的 `VpcId` 必填，用于读取已确定的一个 VPC，不负责列出候选，也不能修改、删除或接管原 VPC。可按用途使用输出：

- 用 `VpcName`、`CidrBlock`、`SecondaryCidrBlocks`、`UserCidrs` 及 IPv6 网段输出核对网络和地址规划。
- 用 `VSwitchIds` 查看已有交换机；可用区和子网 CIDR 仍需继续查询对应 VSwitch，不能从 VPC 数据源推断。
- 用 `VpcId` 向依赖资源传递同一网络 ID；`RouterId`、`ResourceGroupId` 等输出用于路由或资源归属排查。完整输入和输出见[DATASOURCE::VPC::Vpc 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-vpc-vpc)。

`RefreshOptions` 控制堆栈更新时的数据源刷新策略，资源定义列出 `Always`、`Never`。需要最新远端状态或保留既有查询结果时，按官方定义选择并核对刷新时点；省略后的默认行为也应查当前资源定义。它不是修改原 VPC 的开关。

数据源带 `Condition` 时，引用其 `Fn::GetAtt` 结果的资源或输出也要设置相容的条件，或为条件不成立的分支提供不引用该结果的方案，避免跳过查询后仍解析属性；不要为跳过分支伪造 `VpcId`。

## 失败与重试边界

- 新建因配额、容量或账号限制失败时，暂停依赖新 VPC 的后续部署。只有切换到兼容的已有网络、限制已解除或地域等前提已调整后，才继续创建；不能只显示告警后仍称方案已就绪。
- 查询无结果、权限不足或返回与预期不符时，核对地域、VPC ID、RAM 只读权限和筛选条件。保留错误或空结果这一事实，不用它替代兼容性检查，也不自动改成新建网络。
- `DescribeVSwitches` 深分页出现 `Throttling.DeepPageSkip` 时，按[官方错误说明](https://help.aliyun.com/zh/vpc/developer-reference/api-vpc-2016-04-28-describevswitches)降低查询频率或顺序翻页，而非持续并发请求。
