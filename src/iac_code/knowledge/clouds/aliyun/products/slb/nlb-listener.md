# 配置 NLB 监听、协议与证书

本文是[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)的 NLB 监听专题，覆盖 `ALIYUN::NLB::Listener` 的端口、协议、证书与转发决策。

## 何时采用与依赖

- 需要把实例端口接入服务器组时创建监听。监听必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort`；单组转发填 `ServerGroupId`；`ListenerProtocol` 取 `TCP`、`UDP` 或 `TCPSSL`，没有 HTTP/HTTPS 监听，需要七层能力时选择 ALB。
- 同栈创建时用 `Fn::GetAtt` 取实例的 `LoadBalancerId` 和服务器组的 `ServerGroupId`；复用已有资源时通过参数传入 ID，不写真实云资源 ID。实例域名与监听 ID 分别通过 `DNSName` 和 `ListenerId` 获取。
- 一个监听只关联一个服务器组：NLB 没有 ROS `Rule` 资源，不支持路径/域名分流或多服务器组加权转发，也不要把 ALB 的 `ServerGroupTuples` 写法套用到 NLB。

## 端口模式

- 普通单端口监听用 `ListenerPort`，取值为 1–65535 的整数。
- 全端口监听在 NLB API 和 `GetResourceType` 回读的 schema 中允许 `ListenerPort: 0`，并配置 `StartPort` 与 `EndPort`；公开 ROS 文档的 `ListenerPort` 范围从 1 开始，使用全端口前先核对目标部署环境。端口段与单端口语义不要混用。

## 协议与证书决策

- `TCPSSL` 在监听侧终止 TLS，后端接收解密后的明文 TCP 流量：选择 `TCP` 服务器组，并将该组的 `PreserveClientIpEnabled` 设为 `false`。`TCP` 监听连接 `TCP` 服务器组，`UDP` 连接 `UDP` 组。[客户端 IP 获取](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
- `TCPSSL` 需要服务器证书，通过 `CertificateIds` 列表引用证书 ID；`TCP` / `UDP` 监听不需要服务器证书。双向认证按需启用 `CaEnabled` 并提供 `CaCertificateIds`，安全策略用 `SecurityPolicyId`，仅对 `TCPSSL` 生效。
- 借助 `ProxyProtocolEnabled` 向后端传递源地址时，后端必须支持 Proxy Protocol；`ProxyProtocolV2Config` 可在代理协议中携带 VPC 与 PrivateLink 信息。
- `IdleTimeout` 的记录范围因来源而异：公开 ROS 文档为 1–60 秒，`GetResourceType` 回读为 1–900 秒，NLB API 中 TCP/TCPSSL 为 10–900 秒、UDP 为 10–90 秒。任一范围都不是通用部署保证；按目标 ROS 环境与协议选择，需同时满足三处文档时取 10–60 秒。

## 易错边界

- `TCP` / `UDP` 监听误配服务器证书，或 `TCPSSL` 缺少 `CertificateIds`，会导致配置失败。
- 把 ALB 的监听结构、转发规则或多服务器组能力套到 NLB 上，不属于 NLB 的 ROS 能力。
- 引用目标既未同栈声明、也未通过参数传入，或证书 ID 写死在模板中，会造成引用或校验问题。
- 未覆盖的监听开关（如 ALPN、`Cps`、`Mss`、`SecSensorEnabled`）以官方监听 schema 为准，不在本文展开。

官方来源：[ROS ALIYUN::NLB::Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener) · [ROS GetResourceType API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) · [NLB CreateListener API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createlistener) · [NLB 获取客户端 IP](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
