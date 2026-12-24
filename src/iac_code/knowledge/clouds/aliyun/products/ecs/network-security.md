# 网络与安全访问

本页给出带宽计费、安全组规则与命令执行的操作细节；`VSwitchId` 显式必填与公网入口最小化等硬约束见主入口。

## 公网带宽计费

- 默认按流量计费：适合流量不稳定的业务。
- 按带宽计费：适合流量持续稳定、高带宽场景。
- 公网 IP 可选按量购买 EIP，支持弹性绑定/解绑。

ECS 自带的固定公网 IP 不另收地址保有费。公网带宽按使用流量计费时，Mbps 只是峰值，计费出网流量为零时公网费用为零。按固定带宽计费时看购买带宽和计费时长，闲置也可能收费。独立 EIP 另按其计费规则核算。[固定公网 IP 计费说明](https://help.aliyun.com/zh/ecs/user-guide/public-ip-address)

## 按量 ECS 调整公网带宽

调高按量付费 ECS 已有的固定公网带宽（`PayByBandwidth`）支持运行中操作，无需停机。当前购买值是带宽上限，调高仍受带宽配额限制。

使用 [ModifyInstanceSpec](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-modifyinstancespec) 时每次只能改一项。单独调整公网带宽大小允许 `Running` 或 `Stopped`，成功后立即生效。更换实例规格要求先处于 `Stopped`，再启动生效。独立 EIP 按其自身变配规则处理。

## ECS 固定公网 IP 与精品线路

中国香港（`cn-hongkong`）购买 ECS 固定公网 IP 时，在控制台勾选分配公网 IPv4 地址，按固定带宽计费，再选择 BGP（多线）精品线路。仅设置带宽和计费方式不能指定线路。

- `RunInstances` 的 `Isp` 仍在邀测，不能凭参数摘要承诺可选精品线路。将 `InternetMaxBandwidthOut` 设为正值可分配固定公网 IP。[API 说明](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-runinstances)
- ROS `ALIYUN::ECS::Instance` 和 Terraform `alicloud_instance` 当前均未提供 `Isp` 线路参数。中国香港固定公网 IP 精品线路可从[控制台](https://help.aliyun.com/zh/ecs/user-guide/public-ip-address)选购。生成模板前按目标资源和 Provider 版本核对属性。
- 独立 EIP 可用 [`ALIYUN::VPC::EIP`][eip] 的 `Isp: BGP_PRO` 选择精品线路。先核对[地域及付费方式](https://help.aliyun.com/zh/eip/product-overview/what-is-eip/)。改为绑定 EIP 会改变公网接入方式，需先确认用户接受。

[eip]: https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip

## 更换服务器时保留 IP

先确认要保留的是公网 EIP 还是某块弹性网卡（ENI）上的私网 IP，再核对网卡类型和停机窗口。用户只要求保留 IP 时，保留源实例。

- ECS 主网卡不能直接解绑。迁移主私网 IPv4 时，停源机并改用同网段空闲地址，确认原地址可用后停目标机，再将其主私网 IP 改为原地址。
  换址前先确认原地址在目标交换机网段内，源网段有可用地址。换址会中断连接，原地址腾出后有被抢占的风险。[主私网 IP 换址步骤](https://help.aliyun.com/zh/ecs/ip-address-management-faqs)
- ECS 辅助网卡限同一 VPC、同一可用区迁移。私网 IPv4 随网卡解绑重挂，两端主私网 IP 均不变。先核对目标网卡配额和两端的热插拔能力，不支持的一端须先停机。[弹性网卡管理](https://help.aliyun.com/zh/ecs/user-guide/manage-eni)
- 仅保留直接绑定 ECS 的公网 EIP 时，解绑后把同一 EIP 绑定到同地域的目标 VPC 实例，不释放 EIP，也无需迁移网卡。目标须运行中或已停止，且无固定公网 IP 和其他直绑 EIP。[绑定条件](https://help.aliyun.com/zh/eip/bind-an-eip-to-a-cloud-resource/)

仅当用户已计划释放源实例时，才考虑[释放时保留弹性网卡](https://help.aliyun.com/zh/ecs/user-guide/eni-retention-and-reuse)。先核对地域并设置网卡不随实例释放。仅部分地域支持保留主网卡，保留后转为辅助网卡。

## 安全组入方向规则

业务只开必要端口：Web 放行 80/443；层间通信用 `SourceGroupId` 按安全组放行，而不是放开网段。应用部署用 RunCommand/Invocation，不必为部署开放 SSH/RDP。

SSH/RDP 管理端口只放行目标实例实际看到的登录来源。

- [公网直连](https://help.aliyun.com/zh/ecs/troubleshooting-guidelines-when-you-cannot-remotely-log-on-to-a-linux-instance-through-ssh)时，复用用户指定的可信 IP 或网段。单个 IPv4 地址写成 `<ip>/32`，已指定的 CIDR 不扩大范围。仅在确认命令运行于登录客户端且出口相同时，才可在该客户端探测公网 IP。
- 经跳板机、VPN 或私网访问时，按实际路径使用跳板机安全组、客户端地址池或转换后的源地址。不能从目标 VPC 网段推断登录来源。
- 来源未知时，白名单属于用户必填的外部输入。用 `ask_user_question` 询问登录端的出口 IP 或允许的网段，再将确认值用于安全组和部署参数。不要用远程工作区的出口 IP 或 `0.0.0.0/0` 代填。

## 新建 Linux 实例的首次 SSH 登录

用户需自行 SSH 登录新建 Linux 实例时，放通端口只解决网络可达。交付时说明首次认证方式，不索取私钥、明文密码或擅自变更凭证。

- 已选同地域密钥对，用 `KeyPairName` 引用并提示使用本地对应私钥。
- 无可用凭证时，交接说明须写清顺序。先在 ECS 控制台[绑定密钥对或重置登录密码](https://help.aliyun.com/zh/ecs/user-guide/instance-logon-credential-management)，按提示完成必要的重启等操作，确认凭证生效后再 SSH 登录。

## Windows 远程桌面（RDP）连接排障

RDP 连接失败（如 0x204）时，先对齐本次尝试的时间、时区、目标实例和实际来源。历史 4625 只说明当时登录失败，不能证明当前网络正常或凭据错误。服务在运行也不能证明当前请求已经到达。

- 只有旧记录时，先取得本次尝试对应的连接和登录日志。当前窗口没有匹配的新连接时，核对日志覆盖范围、客户端实际出口、目标地址和当时生效的访问规则。缺少记录不能单独证明出口变化或网络被阻断。
- 当前连接与同一来源、同一目标的 [Windows 4625 登录失败事件](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4625) 对应时，再按登录类型、失败原因和状态码分析本次认证。不能只凭事件编号判定密码错误或要求改密。

## 批量配置安全组出方向规则

`ALIYUN::ECS::SecurityGroupEgresses` 为目标安全组批量声明出方向规则。必填的 `Properties.SecurityGroupId` 既可引用已有安全组 ID 参数，也可引用同栈的安全组资源。必填的 `Properties.Permissions` 是规则对象列表，最多 100 项，可以直接填写或整体引用 `Json` 参数。

- 每项必填 `Permissions[].IpProtocol` 和 `Permissions[].PortRange`。协议常见取值有 `tcp`、`udp`、`icmp`、`gre`、`all`、`icmpv6`，完整枚举以资源定义为准。TCP/UDP 端口范围使用 `起始端口/结束端口`，例如 `443/443`。
- 按目标类型使用 `Permissions[].DestCidrIp`（IPv4）、`Ipv6DestCidrIp`（IPv6）、`DestGroupId` 或 `DestPrefixListId`。`SourceCidrIp` 与 `SourcePortRange` 用于五元组的源端约束。
- 当前 ROS schema 未声明可通过 `Fn::GetAtt` 读取的返回属性。需要输出目标安全组 ID 时，可复用 `SecurityGroupId` 的输入表达式。

依据：[SecurityGroupEgresses 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-securitygroupegresses)。

## 在实例中执行命令

应用部署通过云助手 RunCommand/Invocation 执行命令，无需登录凭证（凭证默认策略见主入口）：

- ROS 模板：参见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「在实例中执行命令」章节。
- Terraform：参见 [terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)「在实例中执行命令」章节。
