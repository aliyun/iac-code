# 网络与安全访问

本页给出带宽计费、安全组规则与命令执行的操作细节；`VSwitchId` 显式必填与公网入口最小化等硬约束见主入口。

## 公网带宽计费

- 默认按流量计费：适合流量不稳定的业务。
- 按带宽计费：适合流量持续稳定、高带宽场景。
- 公网 IP 可选按量购买 EIP，支持弹性绑定/解绑。

## 安全组入方向规则

业务只开必要端口：Web 放行 80/443；层间通信用 `SourceGroupId` 按安全组放行，而不是放开网段。应用部署用 RunCommand/Invocation，不必为部署开放 SSH/RDP。

SSH/RDP 管理端口只放行目标实例实际看到的登录来源。

- [公网直连](https://help.aliyun.com/zh/ecs/troubleshooting-guidelines-when-you-cannot-remotely-log-on-to-a-linux-instance-through-ssh)时，复用用户指定的可信 IP 或网段。单个 IPv4 地址写成 `<ip>/32`，已指定的 CIDR 不扩大范围。仅在确认命令运行于登录客户端且出口相同时，才可在该客户端探测公网 IP。
- 经跳板机、VPN 或私网访问时，按实际路径使用跳板机安全组、客户端地址池或转换后的源地址。不能从目标 VPC 网段推断登录来源。
- 来源未知时，白名单属于用户必填的外部输入。用 `ask_user_question` 询问登录端的出口 IP 或允许的网段，再将确认值用于安全组和部署参数。不要用远程工作区的出口 IP 或 `0.0.0.0/0` 代填。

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
