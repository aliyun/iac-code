# 阿里云 ECS 选型指南

## 计费方式

新建 ECS 默认使用按量付费（`InstanceChargeType: PostPaid`），只有用户明确要求包年包月时才使用 `PrePaid`；按月预算或月度费用展示不代表预付费。

符合条件的普通按量付费实例与包年包月实例可互转。抢占式实例与这两类实例不能原地互转，即使 GPU 服务器规格相同也一样。改用抢占式需评估中断风险，另购实例并迁移验证后再考虑释放原实例。[计费方式转换](https://help.aliyun.com/zh/ecs/instance-types/)

普通停机仍收算力费。ECS 按量付费实例和抢占式实例（含 GPU 服务器）均可主动节省停机。保留实例时仅成功进入节省停机模式才暂停算力计费，保留的云盘仍收费。
[节省停机](https://help.aliyun.com/zh/ecs/user-guide/economical-mode)要求专有网络、无本地盘且无持久内存，系统内关机不生效。比较间歇使用方案时，优点和费用假设要写清适用条件。主动节省停机无需释放实例，也无需等待抢占式中断回收。

ECS 文件备份基础版激活并生成备份版本后，按实例挂载的块存储总容量抵扣。主账号与 RAM 用户跨地域共享 100 GiB 免费存储额度（“100GB 免费存储”），仅抵扣文件备份费，不抵扣系统盘租费或自动快照策略产生的快照费。
超出额度的容量按量计费。购机页的“激活备份”入口不能证明已开通或还有剩余额度，可在云备份控制台的全部地域视图核实。[免费额度说明](https://help.aliyun.com/zh/cloud-backup/product-overview/free-quota-description-for-ecs-file-backup-essential-edition)

ECS 自带的固定公网 IP 不另收地址保有费。公网带宽按使用流量计费时，Mbps 只是峰值，计费出网流量为零时公网费用为零。按固定带宽计费时看购买带宽和计费时长，闲置也可能收费。独立 EIP 另按其计费规则核算。[固定公网 IP 计费说明](https://help.aliyun.com/zh/ecs/user-guide/public-ip-address)

## 相关知识

- [实例规格推荐策略](knowledge://clouds/aliyun/products/ecs/sizing.md)
- [存储配置推荐](knowledge://clouds/aliyun/products/ecs/sizing.md)
- [费用估算](knowledge://clouds/aliyun/products/ecs/describe-price.md)
- [可用性查询](knowledge://clouds/aliyun/products/ecs/availability.md)
- [Linux 软件包安装与源码编译](knowledge://clouds/aliyun/products/ecs/linux-package-installation.md)：软件源、排除策略与扩展依赖检查。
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

涉及 Windows 数据盘时参阅[初始化与盘符冲突](knowledge://clouds/aliyun/products/ecs/windows-data-disks.md)，区分 RAW 空盘与已有 NTFS 卷。

调用 DescribeImages 可指定 ImageName 进行模糊搜索。默认优先搜索 Ubuntu 24.04，
例如 `ImageName="ubuntu_24_04_x64_*"`；不要直接复用过期的固定日期镜像 ID，
应使用查询结果中当前地域和实例规格可用的镜像。

有初始化脚本时，先按脚本依赖确定支持的发行版和版本。把条件写入 `ImageId` 参数说明，筛选候选和推荐值时应用相同条件，部署前核对所选镜像。只写 Linux 或只筛地域、规格不能保证脚本可用。

例如脚本依赖 Ubuntu 软件源和 `apt-get` 时，限定相应的 Ubuntu 镜像。需要兼容多个系统时，按实际发行版选择[包管理工具](https://help.aliyun.com/zh/oos/getting-started/how-a-patch-manager-works)和包名，例如 Rocky Linux 9 用 `dnf`。未适配的镜像应在部署前说明原因并排除。

## 网络带宽

- 默认按流量计费：适合流量不稳定的业务
- 按带宽计费：适合流量持续稳定、高带宽场景
- 公网 IP 可选按量购买 EIP，支持弹性绑定/解绑
- ECS 公网能力按场景最小化：普通 ECS 无明确公网需求时不创建 EIP，并显式设置 `AllocatePublicIP: false`；网站、公开 API 等场景配置一种必要的公网入口；通过 EIP 或公网负载均衡提供入口时，后端 ECS 同样设置 `AllocatePublicIP: false`，避免重复公网入口。EIP 绑定约束由模板校验硬门禁强制执行。
- `ALIYUN::ECS::Instance` 和 `ALIYUN::ECS::InstanceGroup` 必须在 `Properties` 中显式设置 `VSwitchId`（引用新建或已有交换机），不得省略后回退到经典网络，此约束由模板校验硬门禁强制执行。

## 实例组与交换机

`ALIYUN::ECS::InstanceGroup` 的 `VSwitchId` 只能指定一个交换机。跨交换机部署时按交换机分别建组，将实例总数分配到各组。示例中的单组写法不限制组数。挂载负载均衡后端时，逐组从 `InstanceIds` 取值，每组索引从 0 开始。输出汇总各组的 `InstanceIds` 和 `PrivateIps`。

## 按量 ECS 调整公网带宽

调高按量付费 ECS 已有的固定公网带宽（`PayByBandwidth`）支持运行中操作，无需停机。当前购买值是带宽上限，调高仍受带宽配额限制。

使用 [ModifyInstanceSpec](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-modifyinstancespec) 时每次只能改一项。单独调整公网带宽大小允许 `Running` 或 `Stopped`，成功后立即生效。更换实例规格要求先处于 `Stopped`，再启动生效。独立 EIP 按其自身变配规则处理。

## 换机保留 IP

更换服务器时先确认 IP 归属。主网卡不能直接解绑，辅助弹性网卡（ENI）和公网 EIP 的迁移条件不同，见[保留 IP 的操作条件](knowledge://clouds/aliyun/products/ecs/network-security.md)。

## 实例重启

ECS 强制重启也要求实例处于运行中（`Running`）。在 `Stopping` 或 `Starting` 时不能用 `RebootInstance` 再次重启，即使用户已确认。`ForceStop=true` 只改变关机方式，可能丢失未落盘数据。确需重启时，先核实当前状态，再按授权优先正常重启。[接口说明](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-rebootinstance)

重启是异步操作。实例处于停止中或启动中时，先核实原操作。重启已受理就用 `DescribeInstanceStatus` 间隔查询，不要建议或发起第二次重启。恢复 `Running` 后核验服务。长时间无进展时查看实例事件和关机进度，必要时联系支持。[停止中排查](https://help.aliyun.com/zh/ecs/support/troubleshooting-and-resolution-to-instance-issues-in-the-stopping-state)

遇到 `403 IncorrectInstanceStatus`，先复查实例状态和接口前提，不能仅凭 HTTP 403 判定缺少权限。

## 安全组最佳实践

**默认不开 22/3389**——用 RunCommand/Invocation 部署即可，业务只开必要端口（Web → 80/443，层间通信 → `SourceGroupId`）。

**开放 SSH/RDP（22/3389）时必须限定来源**。按[实际登录路径](knowledge://clouds/aliyun/products/ecs/network-security.md)配置可信网段（`SourceCidrIp`）或跳板机安全组。不得把 Agent 工作区的出口 IP 当作用户 IP。来源未知时先向用户确认，禁止用 `0.0.0.0/0` 兜底。

## 批量配置安全组出方向规则

`ALIYUN::ECS::SecurityGroupEgresses` 为目标安全组批量声明出方向规则。必填的 `Properties.SecurityGroupId` 既可引用已有安全组 ID 参数，也可引用同栈的安全组资源。必填的 `Properties.Permissions` 是规则对象列表，最多 100 项，可以直接填写或整体引用 `Json` 参数。

- 每项必填 `Permissions[].IpProtocol` 和 `Permissions[].PortRange`。协议可选 `tcp`、`udp`、`icmp`、`gre`、`all` 或 `icmpv6`。TCP/UDP 端口范围使用 `起始端口/结束端口`，例如 `443/443`。
- 按目标类型使用 `Permissions[].DestCidrIp`（IPv4）、`Ipv6DestCidrIp`（IPv6）、`DestGroupId` 或 `DestPrefixListId`。`SourceCidrIp` 与 `SourcePortRange` 用于五元组的源端约束。
- 当前 ROS schema 未声明可通过 `Fn::GetAtt` 读取的返回属性。需要输出目标安全组 ID 时，可复用 `SecurityGroupId` 的输入表达式。 [SecurityGroupEgresses](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-securitygroupegresses)

## 新建 Linux 实例的首次 SSH 登录

用户需自行 SSH 登录新建 Linux 实例时，放通端口只解决网络可达。交付时说明首次认证方式，不索取私钥、明文密码或擅自变更凭证。

- 已选同地域密钥对，用 `KeyPairName` 引用并提示使用本地对应私钥。
- 无可用凭证时，交接说明须写清顺序。先在 ECS 控制台[绑定密钥对或重置登录密码](https://help.aliyun.com/zh/ecs/user-guide/instance-logon-credential-management)，按提示完成必要的重启等操作，确认凭证生效后再 SSH 登录。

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
