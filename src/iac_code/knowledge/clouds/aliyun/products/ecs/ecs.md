# 阿里云 ECS 产品指南

云服务器 ECS（Elastic Compute Service）是阿里云提供的 IaaS 级云计算服务，用于承载操作系统、应用进程、块存储与网络访问。选型时先确定实例形态、镜像、磁盘、网络与安全边界，再核对地域可用性和费用；产品能力参见[什么是云服务器ECS](https://help.aliyun.com/zh/ecs/user-guide/what-is-ecs)。

## 相关知识

- [实例规格推荐策略](knowledge://clouds/aliyun/products/ecs/sizing.md)
- [存储配置推荐](knowledge://clouds/aliyun/products/ecs/sizing.md)
- [费用估算](knowledge://clouds/aliyun/products/ecs/describe-price.md)
- [可用性查询](knowledge://clouds/aliyun/products/ecs/availability.md)
- [CPU 与实例规格事实](knowledge://clouds/aliyun/products/ecs/hardware.md)
- [SGX/TDX 阿里云支持范围](knowledge://clouds/aliyun/products/ecs/confidential-computing.md)
- [GPU 识别与可售范围](knowledge://clouds/aliyun/products/ecs/gpu-availability.md)
- [弹性网卡授权迁移](knowledge://clouds/aliyun/products/ecs/network-interface-permission-migration.md)
- [SGX/TDX 通用原理](knowledge://common/hardware/confidential-computing.md)
- [Intel Arc Pro B70](knowledge://common/hardware/intel-arc-pro-b70.md)

## 实例与实例组

- `ALIYUN::ECS::Instance`：创建单台 ECS 实例，适合单机部署或需要逐台差异化配置的场景；`InstanceType` 为必填属性。官方资源文档已标注该类型停止迭代更新，新模板优先评估 `ALIYUN::ECS::InstanceGroup`，保留旧类型时变更前须对照当前[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instance)。
- `ALIYUN::ECS::InstanceGroup`：创建一组相同配置的 ECS 实例，适合同质节点批量部署、多实例高可用与后续按数量扩缩。`InstanceType` 与 `MaxAmount` 必填，`MaxAmount` 取值 1～1000，更新时数量增减会相应新增或删除实例，存量实例是否参与配置更新还受 `UpdatePolicy` 影响；`Fn::GetAtt` 可返回 `InstanceIds`，完整约束见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instancegroup)。
- `ALIYUN::ECS::NetworkInterfacePermission`：把既有弹性网卡授权给目标账号，用于跨账号共享网卡；三项必填属性均不允许更新，迁移前先核对存量授权、避免对同一网卡重复授权，授权结果可输出授权 ID。声明方式、变更路径与受保护边界见[弹性网卡授权迁移](knowledge://clouds/aliyun/products/ecs/network-interface-permission-migration.md)。
- `ALIYUN::ECS::SecurityGroupEgresses`：为目标安全组批量声明出方向规则，依赖 `SecurityGroupId` 与规则列表；详细约束见下文“批量配置安全组出方向规则”。

`ALIYUN::ECS::Instance` 和 `ALIYUN::ECS::InstanceGroup` 必须在 `Properties` 中显式设置 `VSwitchId`（引用新建或已有交换机），不得省略后回退到经典网络，此约束由模板校验硬门禁强制执行。

## 计费方式

新建 ECS 默认使用按量付费（`InstanceChargeType: PostPaid`），只有用户明确要求包年包月时才使用 `PrePaid`；按月预算或月度费用展示不代表预付费。

## 镜像选择

- **Ubuntu 24.04**：默认首选，社区支持好，生态丰富，优先使用 x86_64 镜像
- **Alibaba Cloud Linux 4**：仅在用户明确要求或存在兼容性约束时使用
- **CentOS Stream 9**：兼容 RHEL，适合企业场景
- **Windows Server 2025**：Windows 工作负载

调用 DescribeImages 可指定 ImageName 进行模糊搜索。默认优先搜索 Ubuntu 24.04，
例如 `ImageName="ubuntu_24_04_x64_*"`；不要直接复用过期的固定日期镜像 ID，
应使用查询结果中当前地域和实例规格可用的镜像。

## 网络带宽

- 默认按流量计费：适合流量不稳定的业务
- 按带宽计费：适合流量持续稳定、高带宽场景
- 公网 IP 可选按量购买 EIP，支持弹性绑定/解绑
- ECS 公网能力按场景最小化：普通 ECS 无明确公网需求时不创建 EIP，并显式设置 `AllocatePublicIP: false`；网站、公开 API 等场景配置一种必要的公网入口；通过 EIP 或公网负载均衡提供入口时，后端 ECS 同样设置 `AllocatePublicIP: false`，避免重复公网入口。EIP 绑定约束由模板校验硬门禁强制执行。

## 安全组最佳实践

**默认不开 22/3389**——用 RunCommand/Invocation 部署即可，业务只开必要端口（Web → 80/443，层间通信 → `SourceGroupId`）。

**须开 22/3389 时**（用户明确要求 SSH 或含跳板机）：`SourceCidrIp` 必须限定来源，严禁 `0.0.0.0/0`：
- 执行 `curl -s https://api.ipify.org` 取当前公网 IP，写成 `<ip>/32`
- 获取失败 → 请用户提供白名单 IP，不得回退到 `0.0.0.0/0`

## 批量配置安全组出方向规则

`ALIYUN::ECS::SecurityGroupEgresses` 为目标安全组批量声明出方向规则。必填的 `Properties.SecurityGroupId` 既可引用已有安全组 ID 参数，也可引用同栈的安全组资源。必填的 `Properties.Permissions` 是规则对象列表，最多 100 项，可以直接填写或整体引用 `Json` 参数。

- 每项必填 `Permissions[].IpProtocol` 和 `Permissions[].PortRange`。协议可选 `tcp`、`udp`、`icmp`、`gre`、`all` 或 `icmpv6`。TCP/UDP 端口范围使用 `起始端口/结束端口`，例如 `443/443`。
- 按目标类型使用 `Permissions[].DestCidrIp`（IPv4）、`Ipv6DestCidrIp`（IPv6）、`DestGroupId` 或 `DestPrefixListId`。`SourceCidrIp` 与 `SourcePortRange` 用于五元组的源端约束。
- 当前 ROS schema 未声明可通过 `Fn::GetAtt` 读取的返回属性。需要输出目标安全组 ID 时，可复用 `SecurityGroupId` 的输入表达式。 [SecurityGroupEgresses](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-securitygroupegresses)

## 登录凭证

**默认不写入 Password 和 KeyPairName**——模板中保持二者均不设置，应用部署通过 RunCommand/Invocation 执行命令，无需登录凭证。

## 在实例中执行 Shell 命令

- ROS 模板：参见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「在实例中执行命令」章节
- Terraform：参见 [terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)「在实例中执行命令」章节

## 高可用架构建议

- 生产环境：至少 2 台 ECS，分布在不同可用区
- 结合 SLB 做负载均衡
- 使用弹性伸缩（ESS）应对流量波动
- 重要数据存 RDS/OSS，避免依赖本地磁盘

## 库存相关属性（模板中须参数化为 Parameters）

| 属性 | 说明 |
|------|------|
| ZoneId | 可用区 |
| InstanceType | 实例规格 |
| ImageId | 镜像 ID（可用镜像受 InstanceType 影响） |
| SystemDiskCategory | 系统盘类型 |
| DataDiskCategory | 数据盘类型（如有数据盘） |
