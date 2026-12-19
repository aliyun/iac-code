# 防火墙与网络互通

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

开放业务端口、排查访问不通、确认公网 IP 归属，或判断内网与 VPC 连通性时使用本页。SWAS 使用自己的防火墙与网络模型，不套用 ECS 安全组 ID 或规则。

## SWAS 防火墙

- 实例使用 SWAS 防火墙控制入方向流量，出方向默认允许。
- 默认放行端口随操作系统不同：Linux 为 TCP 22、80、443；Windows 为 TCP 3389、80、443；ICMP 默认放行。除默认端口外，其他端口默认禁用，需添加防火墙规则放行。
- 每台实例最多可创建 50 条防火墙规则。
- 25 端口默认受限；有邮件发送需求时优先使用 465 端口，不把 25 端口当作默认可用的发信端口。
- 按最小授权原则只放行业务必需的端口与来源地址；网站或 API 仅开放入口，管理端口限制来源，数据库等内部服务避免直接向公网开放。

## 公网 IP 生命周期

- 套餐已包含公网带宽和流量能力，不要为同一能力额外配置 EIP。
- 实例创建后默认配置一个固定公网 IP，不能更改；服务器到期释放后公网 IP 不保留。规划 DNS、外部白名单或依赖固定 IP 的集成时，不要假设 IP 可长期复用。
- 套餐升配会重启服务器，但公网/私网 IP 保持不变；升配边界见[数据盘与套餐升配](knowledge://clouds/aliyun/products/swas/disk-and-upgrades.md)。
- 「固定公网 IP」与升配 IP 不变都只适用于同一台实例；新建实例有自己的公网/内网地址，不继承源实例地址。新建目标迁移时按源/目标回读地址对照下游引用，见[新建实例迁移的地址对照与切流](knowledge://clouds/aliyun/products/swas/migration-address-cutover.md)。

## 内网互通与 VPC 连接

- 同账号、同地域的多台 SWAS 实例默认处于同一个内网环境，可通过内网互通；同地域内网通信免费。
- SWAS 与 ECS、云数据库等其他处于 VPC 中的阿里云产品默认内网不互通；需要访问 VPC 内资源时，先设置内网互通。
- 设置内网互通仅支持同账号、同地域，且该地域下必须已存在 SWAS 实例；首次在某地域设置时，该地域下的 SWAS 实例会停机约 1 分钟，建议在业务低峰期执行。
- 该地域未开通过内网互通时默认使用新版（VPC 对等连接），SWAS 发起端 VPC 对等连接数量最多 10 个；已开通的地域默认使用旧版（云企业网 CEN）。
- 删除 VPC 对等连接或移除网络实例后，SWAS 与对应 VPC 内云产品停止内网互通，操作前确认业务影响。

防火墙规则操作见[管理防火墙](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-the-firewall-of-a-server)，内网互通见[管理内网互通](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-service-interconnection)，带宽与连通性说明见[地域与网络连通性](https://help.aliyun.com/zh/simple-application-server/product-overview/regions-and-network-connectivity)，配额类限制见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)。
