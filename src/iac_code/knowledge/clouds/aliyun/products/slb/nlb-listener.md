# 配置 NLB 监听与协议配对

返回 [NLB 配置要点](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 实例与服务器组的 VPC、协议边界确定后，使用 `ALIYUN::NLB::Listener` 暴露四层流量入口。
- 需要在 NLB 侧终止 TLS 时选择 `TCPSSL`；后端自行处理 TLS 或只需明文转发时，按业务选择 `TCP` 或 `UDP`。
- 端口范围、多服务器组转发或 Proxy Protocol 属于条件能力；目标 schema、地域或后端支持未确认时，不要默认开启。

## 依赖与引用

- 单服务器组形态必填 `LoadBalancerId`、`ListenerProtocol` 与 `ListenerPort`，并填写 `ServerGroupId`。监听直接引用实例和服务器组，不使用 ALB Listener 的 `DefaultActions` / `ForwardGroup` 转发结构。
- 同栈创建时，用 `Fn::GetAtt` 取实例的 `LoadBalancerId` 与服务器组的 `ServerGroupId`；复用已有资源时，通过参数或 `DATASOURCE::NLB::LoadBalancer` 输出提供 ID。
- `Enable` 为布尔属性，用于控制监听启用状态；有明确启停要求时显式配置。`Ref` 返回监听 ID，`Fn::GetAtt` 可取 `ListenerId` 与 `ListenerPort`。
- 多服务器组能力使用 `ServerGroupTuples`，列表项包含 `ServerGroupId` 与 `Weight`；使用前核对目标 ROS schema。

## 协议配对与证书

| 监听协议 | 服务器组 `Protocol` | 适用判断 |
| --- | --- | --- |
| `TCP` | `TCP` | 普通 TCP 四层转发 |
| `UDP` | `UDP` | UDP 业务 |
| `TCPSSL` | `TCP` | 监听终止 TLS，后端接收明文 TCP |

- 协议配对要同时落在监听 `ListenerProtocol` 与服务器组 `Protocol` 上，只配置一侧容易造成前后端协议不一致。
- `TCPSSL` 监听在 NLB 侧终止 TLS 且后端接收明文 TCP 时，服务器组选择 `Protocol: TCP`，并将 `PreserveClientIpEnabled` 设为 `false`。该规则仅适用于这一组合，不泛化为后端自行处理 TLS 的场景。[获取客户端 IP](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
- `TCPSSL` 通过 `CertificateIds` 字符串列表引用一个服务器证书 ID。列表项可引用必填证书参数或已声明证书资源，不写死真实证书 ID，也不使用 ALB Listener 的 `Certificates` 对象列表结构。证书须来自阿里云数字证书管理服务（SSL Certificates Service），其有效性与配额需在真实环境确认。
- 若借助 `ProxyProtocolEnabled` 向后端传递源地址，后端必须支持 Proxy Protocol 并能正确解析来源信息；否则不要开启。

## 端口与空闲超时

- 普通单端口监听 `ListenerPort` 为 1–65535 的整数。全端口或端口范围形态可在较新 schema 中用 `ListenerPort: 0` 配合 `StartPort` 与 `EndPort`，但公开 ROS 属性表的单端口范围从 1 开始；使用前核对目标部署环境。
- `IdleTimeout` 的范围分来源标注：公开 ROS 资源文档记录 1–60 秒；2026-12-06 ROS `GetResourceType` 元数据回读为 1–900 秒。若需兼容两处记录，1–60 秒是保守候选；仍按目标 schema 核对，不把任一范围当作通用部署保证。长连接业务应显式设置空闲超时，不依赖隐含默认值。

## 易错边界

- 混用 NLB 与 ALB 的监听转发、证书列表和删除保护结构。
- 未核对目标 schema 就使用端口范围、全端口或多服务器组能力。
- 开启 Proxy Protocol 但后端不支持，导致连接或解析异常。
- 证书字段、健康检查位置和协议配对分属不同资源；只改 Listener 不能替代 ServerGroup 的必要配置。

## 官方入口

- [ROS ALIYUN::NLB::Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener)
- [ROS ALIYUN::NLB::ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)
- [NLB 获取客户端 IP](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
