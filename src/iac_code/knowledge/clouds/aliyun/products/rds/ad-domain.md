# 为 RDS SQL Server 配置自建 AD 域

域信息已配置时，先查[AD 域变更判定与故障排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。

## 何时采用

用 `ALIYUN::RDS::ADInfo` 为 RDS SQL Server 实例配置自建 Active Directory 域信息。先准备域控、域账号、DNS 和网络。实例须为通用型或独享型，采用包年包月或按量付费，由阿里云主账号执行。[ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 域控、DNS 与权限前提

- 域控制器基于 Windows Server，官方最低版本为 Windows Server 2012 R2，并推荐 Windows Server 2016 及以上。
- 域控同时作为 DNS 服务器，二者 IP 地址一致；`ADDNS` 是 AD 域名，不是 DNS 服务器 IP。
- 用于加域的域账号须属于 `Domain Admins` 组。阿里云操作身份与域账号是两类权限，不能相互替代。
- 产品指南允许域控位于 ECS、其他云或本地 IDC，但要求 RDS 与域控双向网络可达。使用 `ADInfo` 时，ROS 另要求 `ADServerIpAddress` 与 RDS 实例位于同一 VPC；路由连通不能放宽这一字段约束。

以上产品前提见[RDS SQL Server 接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)，同一 VPC 要求见[ADInfo 属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo#concept-1987249)。

## ROS 配置与资源依赖

五项必填属性均为 `String`，均不支持原地更新。`DBInstanceId` 引用[既有实例](knowledge://clouds/aliyun/products/rds/existing-instance.md)或同栈实例的创建结果。`ADAccountName` 和 `ADPassword` 填域账号凭据，`ADDNS` 填域名，`ADServerIpAddress` 填域控 IP。[ADInfo 属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo#concept-1987249)

## 网络与凭据操作

域控位于 ECS 且使用安全组时，入方向放通 TCP `88`、`135`、`445`、`3268`、`49152~65535` 以及 TCP/UDP `53`、`389`。出站规则按实际通信需求核对。[官方网络配置](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

域密码用无默认值的 `String` 参数传入，参数设 `NoEcho: true`。限制凭据访问，避免在输出、示例或日志中泄露密码。

## 输出与易错边界

加入或退出 AD 域需要重启 Windows 操作系统，在业务低峰期预留中断窗口。`Fn::GetAtt` 可读取 `ADDNS` 和 `DBInstanceId`，另须验证入域状态、DNS 解析、登录和业务连接。失败时先核对实例资格、两类账号权限、DNS、双向网络和同 VPC 要求。
