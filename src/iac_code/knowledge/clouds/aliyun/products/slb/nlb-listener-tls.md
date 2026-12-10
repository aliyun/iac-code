# 配置 NLB 监听与 TLS 终止

返回[负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 监听的关键约束

来源：[ALIYUN::NLB::Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener)。

- 监听必须指向实例与后端组：`LoadBalancerId`、`ServerGroupId`，并指定 `ListenerProtocol`（`TCP`/`UDP`/`TCPSSL`）；单端口监听显式写 `ListenerPort`。NLB 没有 ALB 的 `DefaultActions`，转发目标由 `LoadBalancerId` 与 `ServerGroupId` 直接表达。
- 同栈引用用 `Ref` 或 `Fn::GetAtt` 指向已声明的实例与服务器组；复用已有实例或服务器组时经参数传入 ID，不要硬编码生成后的云资源 ID。监听 `Ref` 返回 `ListenerId`，`Fn::GetAtt` 可读 `ListenerPort`；实例域名从实例资源取 `DNSName`。
- 单端口范围 1–65535。全端口监听在 NLB API 与回读的 ROS schema 中允许 `ListenerPort: 0` 并配 `StartPort`/`EndPort`；公开 ROS 属性表的 `ListenerPort` 从 1 开始，使用前核对目标部署环境，不要把 `0` 当作永久非法值，也不要未加核对地混用单端口与范围字段。
- 多组转发用 `ServerGroupTuples`（各项 `ServerGroupId` 与 `Weight`）；该能力与目标 schema 版本相关，未确认前不要与单目标 `ServerGroupId` 结构混用。
- `Enable` 与 `ProxyProtocolEnabled` 是布尔属性，不要加引号。

## TCPSSL 终止 TLS 与源 IP 保留

- `TCPSSL` 在监听侧终止 TLS。接明文 TCP 后端时，服务器组选 `Protocol: TCP`，并将 `PreserveClientIpEnabled` 设为 `false`；`UDP` 监听通常与 `UDP` 组配对，需求明确要求其他后端协议或 TLS 穿透时按需求与目标 schema 配置。来源：[获取客户端真实 IP](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses) · [ROS ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)。
- 证书通过 `CertificateIds` 字符串 ID 列表提供（一个服务器证书），列表项引用证书 ID 参数；不要写成 ALB 的 `Certificates` 对象列表。
- 需要在 TLS 终止后向后端传递客户端源地址时，可开启 `ProxyProtocolEnabled`，后端须支持 Proxy Protocol。

## IdleTimeout 的范围差异

| 来源 | 范围 |
| --- | --- |
| 公开 ROS 属性表 | 1–60 秒 |
| ROS `GetResourceType` 回读（2026-12-06 核实） | 1–900 秒 |
| NLB CreateListener API | TCP/TCPSSL 10–900 秒，UDP 10–90 秒 |

两个 ROS 来源不一致，任一范围都不是通用部署保证。需要同时覆盖三处文档时取 10–60 秒；否则按目标 ROS 环境与协议核对后取值，可经 `GetResourceType` 查询目标环境 schema 确认。来源：[ROS Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener) · [CreateListener API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createlistener)。
