# 阿里云 ECS 选型指南

## 计费方式

新建 ECS 默认使用按量付费（`InstanceChargeType: PostPaid`），只有用户明确要求包年包月时才使用 `PrePaid`；按月预算或月度费用展示不代表预付费。

## 相关知识

- ECS 选型询价前先读[规格族与云盘推荐](knowledge://clouds/aliyun/products/ecs/sizing.md)。用户指定的规格优先。仅给核数和内存时仍需选族、配盘。企业等非个人入门场景优先 u1/u2a/u2i，按负载选盘（轻量后端通常用 ESSD PL0）。个人轻量站点成本优先可选共享型 e，配 ESSD Entry。Entry 不区分 PL 等级，询价和清单都不指定。按实际选型询价。
- [费用估算](knowledge://clouds/aliyun/products/ecs/describe-price.md)
- [可用性查询](knowledge://clouds/aliyun/products/ecs/availability.md)
- Linux ECS 随实例创建数据盘或执行初始化、挂载前，先读[Linux 数据盘识别与初始化](knowledge://clouds/aliyun/products/ecs/linux-data-disks.md)，按云盘 ID 确认实际设备。
- ECS 初始化时，系统级 systemd 服务由系统管理器读取 `EnvironmentFile=`，`User=` 为普通用户也无需改变 root 所有的 `0600` 环境文件。用户级服务或应用直接读取时须检查目录搜索和文件读权限。`0640` 允许组读。
- ECS 免密调用云 API 前，先[查询实例 RAM 角色及绑定状态](knowledge://clouds/aliyun/products/ecs/instance-ram-role.md)。
- [CPU 与实例规格事实](knowledge://clouds/aliyun/products/ecs/hardware.md)
- [Windows 代码完整性与驱动加载诊断](knowledge://common/windows-code-integrity.md)
- [SGX/TDX 阿里云支持范围](knowledge://clouds/aliyun/products/ecs/confidential-computing.md)
- [GPU 识别与可售范围](knowledge://clouds/aliyun/products/ecs/gpu-availability.md)
- [SGX/TDX 通用原理](knowledge://common/hardware/confidential-computing.md)
- [Intel Arc Pro B70](knowledge://common/hardware/intel-arc-pro-b70.md)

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
- `ALIYUN::ECS::Instance` 和 `ALIYUN::ECS::InstanceGroup` 必须在 `Properties` 中显式设置 `VSwitchId`（引用新建或已有交换机），不得省略后回退到经典网络，此约束由模板校验硬门禁强制执行。

## 实例组与交换机

`ALIYUN::ECS::InstanceGroup` 的 `VSwitchId` 只能指定一个交换机。跨交换机部署时按交换机分别建组，将实例总数分配到各组。示例中的单组写法不限制组数。挂载负载均衡后端时，逐组从 `InstanceIds` 取值，每组索引从 0 开始。输出汇总各组的 `InstanceIds` 和 `PrivateIps`。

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

用户要求为已有 Linux ECS [绑定 SSH 密钥对](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-attachkeypair)时，在绑定前的方案或变更说明中简短提示登录影响。

- 生效后将禁用用户名和密码登录。仅当实例已绑定密钥对时，新密钥对才会替换原密钥对。首次绑定没有旧密钥对可替换。原绑定情况未知时用“若已绑定”说明条件。
- 运行中的实例重启后生效，可安排在维护窗口。已停止的实例下次启动后生效。提醒用户在重启或启动前妥善保存新私钥，生效后用新私钥验证登录。不要假设切换后密码还能临时使用。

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
