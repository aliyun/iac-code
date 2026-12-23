# 为 RDS SQL Server 配置自建 AD 域

返回[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。域信息已配置时，先查[AD 域变更判定与故障排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。

## 何时采用

既有 RDS SQL Server 实例需要接入自建 Active Directory 时，可用 `ALIYUN::RDS::ADInfo` 配置 RDS 侧的域信息。该资源不创建实例、域控、域账号或 DNS 服务，也不代替网络打通。以下规则仅适用于该场景，不能扩展到其他 RDS 引擎。[ADInfo 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

开始编排前应按产品指南核对：实例为通用型或独享型，共享型不支持；计费方式为包年包月或按量付费，Serverless 不支持；配置操作使用阿里云主账号。能够创建 ROS 资源不等于已经满足这些产品前提。

## 域控、DNS 与权限前提

- 域控制器基于 Windows Server，官方最低版本为 Windows Server 2012 R2，并推荐 Windows Server 2016 及以上。
- 域控同时作为 DNS 服务器，二者 IP 地址一致；`ADDNS` 是 AD 域名，不是 DNS 服务器 IP。
- 用于加域的域账号须属于 `Domain Admins` 组。阿里云操作身份与域账号是两类权限，不能相互替代。
- 产品指南允许域控位于 ECS、其他云或本地 IDC，但要求 RDS 与域控双向网络可达。使用 `ADInfo` 时，ROS 另要求 `ADServerIpAddress` 与 RDS 实例位于同一 VPC；路由连通不能放宽这一字段约束。

以上产品前提见[RDS SQL Server 接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)，同一 VPC 要求见[ADInfo 属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo#concept-1987249)。

## ROS 配置与资源依赖

`DBInstanceId` 指定目标实例，`ADAccountName` 与 `ADPassword` 提供域账号凭据，`ADDNS` 提供域名，`ADServerIpAddress` 提供域控 IP；五项均为必填 `String`，且当前 schema 标为不允许更新。变更前应核对最新定义并评估栈变更影响，不假设可以原地修改。[ADInfo 属性定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo#concept-1987249)

复用实例时可先按[查询并复用既有实例](knowledge://clouds/aliyun/products/rds/existing-instance.md)核对实例事实；同栈创建实例时，按实例资源定义引用创建结果并保证先创建实例。模板外部的域控和 DNS 必须先准备就绪。

## 网络与凭据操作

域控位于 ECS 且使用安全组时，入方向应按官方完整列表配置：TCP `88`、`135`、`445`、`3268`、`49152~65535`，以及 TCP/UDP `53`、`389`；不要只放通 DNS、Kerberos 或 SMB 端口。出站规则按实际通信要求核对，不能与 RDS 访问域控的入方向规则混淆。[官方网络配置](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

域密码通过无默认值的 `String` 参数传入并设置 `NoEcho: true`，不要写入输出、公开示例或排查日志。`NoEcho` 是参数显示保护建议，不是 `ADInfo` 的额外属性，也不能替代凭据管理和权限控制。

## 输出与易错边界

`ADInfo` 可通过 `Fn::GetAtt` 读取 `ADDNS` 和 `DBInstanceId`。只输出后续操作需要的信息；返回实例 ID 或域名不等于已验证域加入、DNS 解析、登录或业务连接。

产品指南说明加入或退出 AD 域都需要重启 Windows 操作系统，应安排在业务低峰期并预留中断窗口。排查时分别定位实例资格、阿里云操作权限、域账号凭据与权限、DNS 地址一致性、双向网络和 ROS 同一 VPC 约束；不要通过反复提交密码、放宽访问控制或输出敏感信息代替定位。
